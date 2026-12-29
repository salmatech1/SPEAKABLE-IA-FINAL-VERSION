"""Local HTTP server used by the extension. Standard library only.

It listens on this computer only and refuses requests coming from web pages.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .recognition import LetterRecognizer
from .state import State

PORT = 8770
MAX_BODY = 4_000_000


class App:
    def __init__(self, recognizer):
        self.state = State(recognizer)
        self.lock = threading.Lock()

    def handle(self, path, data):
        if path != "/event":
            raise LookupError(path)
        with self.lock:
            return self.state.handle(data)


def allowed_origin(origin):
    return origin is None or origin.startswith("chrome-extension://")


def make_server(app, port=PORT):
    class Handler(BaseHTTPRequestHandler):
        def reply(self, code, body):
            payload = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_POST(self):
            host = (self.headers.get("Host") or "").split(":")[0]
            if host not in ("127.0.0.1", "localhost") or not allowed_origin(self.headers.get("Origin")):
                return self.reply(403, {"error": "forbidden"})
            try:
                length = int(self.headers.get("Content-Length", 0))
                if not 0 <= length <= MAX_BODY:
                    return self.reply(413, {"error": "too large"})
                data = json.loads(self.rfile.read(length) or b"{}")
                return self.reply(200, app.handle(self.path, data))
            except KeyError as error:
                return self.reply(400, {"error": f"missing {error}"})
            except LookupError:
                return self.reply(404, {"error": "unknown request"})
            except (ValueError, TypeError, OSError, AttributeError) as error:
                return self.reply(400, {"error": str(error)})

        def log_message(self, *args):
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    recognizer = LetterRecognizer()
    server = make_server(App(recognizer))
    print(f"SpeakAble server ready on http://127.0.0.1:{PORT}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        recognizer.close()
