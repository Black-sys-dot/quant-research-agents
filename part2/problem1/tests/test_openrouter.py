"""The OpenRouter connection, against a pretend server on this computer. No key, no cost."""
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from research_agent.llm import LLMError, OpenRouterLLM, read_idea
from tests.helpers import MOMENTUM


def reply(text, reason="stop"):
    return {"choices": [{"message": {"content": text}, "finish_reason": reason}], "usage": {"total_tokens": 42}}


class OpenRouterTest(unittest.TestCase):
    def ask(self, status, body):
        seen = {}

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                seen["key"] = self.headers["Authorization"]
                seen["body"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                self.send_response(status)
                self.end_headers()
                self.wfile.write(body if isinstance(body, bytes) else json.dumps(body).encode())

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.seen = seen
        return OpenRouterLLM("test-key", "some/model", url=f"http://127.0.0.1:{server.server_port}").ask("briefing")

    def test_good_answer(self):
        text, tokens = self.ask(200, reply(json.dumps(MOMENTUM)))
        self.assertEqual(read_idea(text), MOMENTUM)
        self.assertEqual(tokens, 42)
        self.assertEqual(self.seen["key"], "Bearer test-key")
        self.assertEqual(self.seen["body"]["model"], "some/model")

    def test_every_failure_becomes_an_llm_error_without_the_key(self):
        bad = {"wrong key": (401, {"error": "no"}), "too busy": (429, {}), "error inside a 200": (200, {"error": {"code": 502}}),
               "not JSON": (200, b"<html>"), "cut off": (200, reply("{", "length")), "empty": (200, reply(None)),
               "a list": (200, [])}
        for name, (status, body) in bad.items():
            with self.subTest(name), self.assertRaises(LLMError) as caught:
                self.ask(status, body)
            self.assertNotIn("test-key", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
