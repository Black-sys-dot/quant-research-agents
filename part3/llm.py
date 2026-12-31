"""The connection to the AI, through OpenRouter. The key is read from .env in this folder and never logged."""
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

KEY_FILE = Path(__file__).parent / ".env"
URL = "https://openrouter.ai/api/v1/chat/completions"


class LLMError(Exception):
    pass


class LLM:
    def __init__(self, key, model):
        self.key, self.model = key, model

    @classmethod
    def from_settings(cls, model=None):
        settings = os.environ   # in Docker, --env-file puts the lines of .env here
        if KEY_FILE.exists():
            pairs = [line.split("=", 1) for line in KEY_FILE.read_text().splitlines() if "=" in line and line[0] != "#"]
            settings = {name.strip(): value.strip(" '\"") for name, value in pairs}
        if not settings.get("OPENROUTER_API_KEY"):
            raise SystemExit(f"Put OPENROUTER_API_KEY=... into {KEY_FILE} first.")
        return cls(settings["OPENROUTER_API_KEY"], model or settings["OPENROUTER_MODEL"])

    def chat(self, messages, tools=None, schema=None):
        """Returns (the AI's message, {"tokens", "cost"}). Tries three times."""
        body = {"model": self.model, "messages": messages, "max_tokens": 8000, "usage": {"include": True}}
        if tools:
            body |= {"tools": tools, "provider": {"require_parameters": True}}
        if schema:
            body |= {"response_format": {"type": "json_schema", "json_schema": {"name": "answer", "strict": True, "schema": schema}},
                     "provider": {"require_parameters": True}}
        for attempt in range(3):
            try:
                return self._send(body)
            except LLMError as error:
                if attempt == 2 or "402" in str(error) or "401" in str(error):   # no money or a bad key: do not repeat
                    raise
                time.sleep(2 * 2 ** attempt)

    def _send(self, body):
        request = urllib.request.Request(URL, json.dumps(body).encode(),
                                         {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                reply = json.load(response)
            message, usage = reply["choices"][0]["message"], reply["usage"]
        except urllib.error.HTTPError as error:
            raise LLMError(f"OpenRouter said {error.code}: {error.read(300).decode(errors='replace')}") from error
        except (OSError, ValueError) as error:
            raise LLMError(f"OpenRouter could not be reached: {error}") from error
        except (KeyError, IndexError, TypeError) as error:
            raise LLMError(f"unusable reply: {str(reply)[:300]}") from error
        if not message.get("content") and not message.get("tool_calls"):
            raise LLMError("the AI gave an empty answer")
        return message, {"tokens": usage["total_tokens"], "cost": usage.get("cost") or 0}
