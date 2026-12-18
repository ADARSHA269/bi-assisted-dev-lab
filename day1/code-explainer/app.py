import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from explainer import ExplanationError, explain_code


HOST = "127.0.0.1"
PORT = 8000
MAX_CODE_BYTES = 100_000
STATIC_DIR = Path(__file__).parent / "static"


class CodeExplainerHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/api/explain":
            self._send_json(404, {"error": "Endpoint not found."})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"error": "Invalid request size."})
            return
        if length <= 0 or length > MAX_CODE_BYTES:
            self._send_json(413 if length > MAX_CODE_BYTES else 400, {
                "error": "Code must be under 100 KB." if length > MAX_CODE_BYTES else "Request body is empty."
            })
            return

        try:
            request = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(400, {"error": "Send a valid JSON request."})
            return
        if not isinstance(request, dict) or not isinstance(request.get("code"), str):
            self._send_json(400, {"error": "Include Python code in a `code` field."})
            return

        try:
            result = explain_code(request["code"])
        except ExplanationError as error:
            self._send_json(400, {"error": str(error)})
            return
        self._send_json(200, result)


if __name__ == "__main__":
    print(f"Python Code Explainer is running at http://{HOST}:{PORT}")
    ThreadingHTTPServer((HOST, PORT), CodeExplainerHandler).serve_forever()
