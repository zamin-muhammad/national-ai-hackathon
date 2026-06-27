import json
import socket
import subprocess
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
import time
import webbrowser


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.rag_helper import answer_question

UI_DIR = PROJECT_ROOT / "ui"
QUERIES_FILE = PROJECT_ROOT / "queries.txt"
DEFAULT_PORT = 8000


class DashboardHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(UI_DIR), **kwargs)

    def do_GET(self):
        if urlparse(self.path).path == "/api/targets":
            self.send_targets()
            return

        super().do_GET()

    def do_POST(self):
        if urlparse(self.path).path == "/api/targets":
            self.save_targets()
            return

        if urlparse(self.path).path == "/api/rag":
            self.answer_rag_question()
            return

        self.send_error(404, "Not found")

    def send_json(self, status_code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_targets(self):
        if not QUERIES_FILE.exists():
            return []

        return [
            line.strip()
            for line in QUERIES_FILE.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

    def send_targets(self):
        self.send_json(200, {"targets": self.read_targets()})

    def save_targets(self):
        content_length = int(self.headers.get("Content-Length", "0"))
        try:
            payload = json.loads(self.rfile.read(content_length).decode("utf-8"))
        except json.JSONDecodeError:
            self.send_json(400, {"error": "Invalid JSON payload."})
            return

        targets = payload.get("targets", [])
        if not isinstance(targets, list):
            self.send_json(400, {"error": "Targets must be a list."})
            return

        clean_targets = []
        for target in targets:
            if not isinstance(target, str):
                continue
            clean_target = " ".join(target.strip().split())
            if clean_target and clean_target not in clean_targets:
                clean_targets.append(clean_target)

        if not clean_targets:
            self.send_json(400, {"error": "Add at least one target query."})
            return

        QUERIES_FILE.write_text("\n".join(clean_targets) + "\n", encoding="utf-8")
        self.send_json(200, {"targets": clean_targets})

    def answer_rag_question(self):
        content_length = int(self.headers.get("Content-Length", "0"))
        try:
            payload = json.loads(self.rfile.read(content_length).decode("utf-8"))
        except json.JSONDecodeError:
            self.send_json(400, {"error": "Invalid JSON payload."})
            return

        question = payload.get("question", "")
        if not isinstance(question, str):
            self.send_json(400, {"error": "Question must be text."})
            return

        self.send_json(200, answer_question(question))


def start_dashboard() -> None:
    port = find_available_port(DEFAULT_PORT)
    url = f"http://localhost:{port}"
    print(f"[Dashboard] Starting local server at {url}")
    subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()), "--serve", "--port", str(port)],
        cwd=str(PROJECT_ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
    )
    time.sleep(1)
    webbrowser.open(url)


def find_available_port(start_port: int) -> int:
    for port in range(start_port, start_port + 10):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            if sock.connect_ex(("localhost", port)) != 0:
                return port

    raise RuntimeError(f"No local dashboard port available from {start_port} to {start_port + 9}.")


def serve_forever(port: int = DEFAULT_PORT) -> None:
    server = ThreadingHTTPServer(("localhost", port), DashboardHandler)
    print(f"[Dashboard] Local server listening at http://localhost:{port}")
    server.serve_forever()


if __name__ == "__main__":
    if "--serve" in sys.argv:
        port = DEFAULT_PORT
        if "--port" in sys.argv:
            port_index = sys.argv.index("--port") + 1
            port = int(sys.argv[port_index])
        serve_forever(port)
