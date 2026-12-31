"""The LLM only suggests ideas. It never scores them and never decides a verdict."""
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

ENV_FILE = Path(__file__).parent.parent / ".env"
FIELDS = ("title", "reasoning", "reject_if", "code")

SYSTEM = """You are a market researcher. Suggest ONE testable idea about the prices described.
It is fine if ideas turn out false; never claim that an idea works.
- title: short name
- reasoning: why this pattern might exist
- reject_if: the result that would prove the idea wrong
- code: Python defining signal(df). df has columns date and close, oldest first.
  Return one number per row from -1 (bet on a fall) to 1 (bet on a rise), using only
  that row and earlier rows. You may use numpy, pandas and math. No files, no network.
Do not repeat an earlier idea. Learn from the earlier results you are shown."""

IDEA_SCHEMA = {
    "type": "object",
    "properties": {name: {"type": "string"} for name in FIELDS},
    "required": list(FIELDS),
    "additionalProperties": False,
}


class LLMError(Exception):
    """The LLM service failed or its answer was unusable."""


def read_idea(text):
    """Check the answer has exactly the shape we asked for."""
    text = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", text)
    try:
        idea = json.loads(text)
    except json.JSONDecodeError as error:
        raise LLMError(f"answer is not JSON: {error}") from error
    if not isinstance(idea, dict) or set(idea) != set(FIELDS):
        raise LLMError(f"answer must have exactly these fields: {', '.join(FIELDS)}")
    if not all(isinstance(idea[name], str) and idea[name].strip() for name in FIELDS):
        raise LLMError("every field must be non-empty text")
    try:
        "".join(idea.values()).encode()
    except UnicodeEncodeError as error:
        raise LLMError("the answer contains an unreadable character") from error
    return idea


class ScriptedLLM:
    """Gives prepared answers. Used for tests and demos: free and repeatable."""

    def __init__(self, answers):
        self.answers = list(answers)
        self.contexts = []

    def ask(self, context):
        self.contexts.append(context)
        if not self.answers:
            raise LLMError("no more prepared answers")
        answer = self.answers.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        text = answer if isinstance(answer, str) else json.dumps(answer)
        return text, (len(context) + len(text)) // 4   # rough token count


class OpenRouterLLM:
    """Real LLM through OpenRouter. Costs money. The key is never logged or sent to the sandbox."""
    URL = "https://openrouter.ai/api/v1/chat/completions"

    def __init__(self, key, model, system=SYSTEM, schema=IDEA_SCHEMA, max_tokens=16000, url=URL, timeout=120):
        self.key, self.model, self.system, self.schema = key, model, system, schema
        self.max_tokens, self.url, self.timeout = max_tokens, url, timeout

    @classmethod
    def from_env_file(cls, path=ENV_FILE, **options):
        text = path.read_text() if path.exists() else ""
        pairs = [line.split("=", 1) for line in text.splitlines() if "=" in line and line[0] != "#"]
        env = {name.strip(): value.strip(" '\"") for name, value in pairs}
        if not env.get("OPENROUTER_API_KEY"):
            raise SystemExit(f"Paste your OpenRouter key into {path} first.")
        return cls(env["OPENROUTER_API_KEY"], env["OPENROUTER_MODEL"], **options)

    def ask(self, context):
        body = {
            "model": self.model, "max_tokens": self.max_tokens,
            "messages": [{"role": "system", "content": self.system}, {"role": "user", "content": context}],
        }
        if self.schema:   # without a schema the LLM answers in free text
            body["response_format"] = {"type": "json_schema",
                                       "json_schema": {"name": "answer", "strict": True, "schema": self.schema}}
            body["provider"] = {"require_parameters": True}   # only use hosts that support the fixed answer format
        request = urllib.request.Request(self.url, json.dumps(body).encode(), {
            "Authorization": f"Bearer {self.key}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                reply = json.load(response)
        except urllib.error.HTTPError as error:
            detail = error.read(300).decode(errors="replace")
            raise LLMError(f"OpenRouter said {error.code}: {detail}") from error
        except (OSError, ValueError) as error:   # no internet, timeout or unreadable reply
            raise LLMError(f"OpenRouter could not be reached: {error}") from error
        try:
            choice = reply["choices"][0]
            text, why_stopped = choice["message"]["content"], choice["finish_reason"]
            tokens = reply["usage"]["total_tokens"]
        except (KeyError, IndexError, TypeError) as error:
            problem = reply.get("error", "missing fields") if isinstance(reply, dict) else "not an object"
            raise LLMError(f"unusable OpenRouter reply: {str(problem)[:300]}") from error
        if why_stopped != "stop" or not text:
            raise LLMError(f"LLM stopped early: {why_stopped}")
        return text, tokens
