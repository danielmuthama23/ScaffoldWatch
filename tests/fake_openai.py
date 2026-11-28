"""A local stand-in for the two OpenAI endpoints the analyst calls. No network, no real key."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SCRIPT = [("search_knowledge", {"query": "how screening works"}),
          ("get_table", {"name": "findings", "sample": None}),
          ("make_chart", {"table": "library_matches", "sample": None, "x": None,
                          "y_columns": None, "kind": None})]
ANSWER = "### Answer\nThe engine flagged the fentanyl family with a score of 0.909 [K1]."


class Fake:
    def __init__(self, status=200):
        self.status, self.requests = status, []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                fake.requests.append((self.path, body, self.headers.get("Authorization")))
                status, reply = fake.reply(self.path, body)
                data = json.dumps(reply).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("x-should-retry", "false")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/v1"

    def reply(self, path, body):
        if self.status != 200:
            return self.status, {"error": {"message": "Incorrect API key: sk-test-SECRET",
                                           "type": "invalid_request_error", "code": None}}
        if path.endswith("/embeddings"):
            data = [{"object": "embedding", "index": i, "embedding": [1.0, len(t) % 7, 0.5]}
                    for i, t in enumerate(body["input"])]
            return 200, {"object": "list", "data": data, "model": body["model"],
                         "usage": {"prompt_tokens": 1, "total_tokens": 1}}
        done = sum(1 for i in body["input"] if i.get("type") == "function_call_output")
        if done < len(SCRIPT):
            name, args = SCRIPT[done]
            output = [
                {"type": "reasoning", "id": f"rs_{done}", "summary": [],
                 "encrypted_content": "opaque"},
                {"type": "function_call", "id": f"fc_{done}", "call_id": f"call_{done}",
                 "name": name, "arguments": json.dumps(args), "status": "completed"}]
        else:
            output = [{"type": "message", "id": "msg_1", "role": "assistant",
                       "status": "completed",
                       "content": [{"type": "output_text", "text": ANSWER, "annotations": []}]}]
        return 200, {"id": "resp_1", "object": "response", "created_at": 0,
                     "status": "completed", "model": body["model"], "output": output,
                     "parallel_tool_calls": True, "tool_choice": "auto", "tools": []}

    def close(self):
        self.server.shutdown()
        self.server.server_close()
