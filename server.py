"""
Web Dashboard Server for Simple Shell (OS Course Project)
=========================================================
Built exclusively with Python 3's standard library (`http.server`).
Serves the interactive Execution Flow Visualizer & Dashboard at:
    http://localhost:8080

Usage:
    python server.py                # Starts server on port 8080 and opens browser
    python server.py --port 8090    # Custom port
    python server.py --no-browser   # Do not auto-open browser window
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict
from urllib.parse import parse_qs, urlparse

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.shell_engine import ShellEngine, ShellExecutionError

WEB_DIR = PROJECT_ROOT / "web"
INDEX_HTML_PATH = WEB_DIR / "index.html"


def create_server(
    host: str = "127.0.0.1",
    port: int = 8080,
    engine: ShellEngine | None = None,
) -> ThreadingHTTPServer:
    """Create and configure the Simple Shell HTTP server."""
    shell_engine = engine or ShellEngine()
    engine_lock = threading.Lock()

    class DashboardRequestHandler(BaseHTTPRequestHandler):
        """Handles static UI delivery and JSON REST API requests for the shell."""

        def log_message(self, format: str, *args: Any) -> None:
            # Keep terminal output clean during live demos
            return

        # -----------------------------------------------------------------
        # Response Helpers
        # -----------------------------------------------------------------

        def _send_json(self, payload: Dict[str, Any], status: int = HTTPStatus.OK) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_bytes(
            self,
            data: bytes,
            content_type: str,
            status: int = HTTPStatus.OK,
            download_filename: str | None = None,
        ) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            if download_filename:
                self.send_header(
                    "Content-Disposition",
                    f'attachment; filename="{download_filename}"',
                )
            self.end_headers()
            self.wfile.write(data)

        def _read_json_body(self) -> Dict[str, Any]:
            content_length = int(self.headers.get("Content-Length", "0"))
            if content_length <= 0:
                return {}
            raw = self.rfile.read(content_length)
            try:
                return json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError:
                return {}

        def _build_state_snapshot(self) -> Dict[str, Any]:
            latest = shell_engine.logs[-1].to_dict() if shell_engine.logs else None
            return {
                "cwd": shell_engine.get_virtual_cwd(),
                "prompt": shell_engine.get_prompt(),
                "stats": shell_engine.get_stats(),
                "workspace": shell_engine.get_workspace_tree(),
                "logs": [rec.to_dict() for rec in shell_engine.logs],
                "latest_record": latest,
            }

        # -----------------------------------------------------------------
        # HTTP GET Routes
        # -----------------------------------------------------------------

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            query = parse_qs(parsed.query)

            if path in ("/", "/index.html"):
                if not INDEX_HTML_PATH.exists():
                    self._send_json(
                        {"error": "web/index.html not found"},
                        status=HTTPStatus.NOT_FOUND,
                    )
                    return
                html_bytes = INDEX_HTML_PATH.read_bytes()
                self._send_bytes(html_bytes, "text/html; charset=utf-8")
                return

            if path == "/api/state":
                with engine_lock:
                    payload = self._build_state_snapshot()
                self._send_json(payload)
                return

            if path == "/api/logs":
                with engine_lock:
                    payload = {
                        "logs": [rec.to_dict() for rec in shell_engine.logs],
                        "stats": shell_engine.get_stats(),
                    }
                self._send_json(payload)
                return

            if path == "/api/logs/export":
                fmt = (query.get("format", ["json"])[0]).lower()
                with engine_lock:
                    if fmt == "csv":
                        content = shell_engine.export_logs_csv().encode("utf-8")
                        self._send_bytes(
                            content,
                            "text/csv; charset=utf-8",
                            download_filename="simple_shell_logs.csv",
                        )
                    else:
                        content = shell_engine.export_logs_json().encode("utf-8")
                        self._send_bytes(
                            content,
                            "application/json; charset=utf-8",
                            download_filename="simple_shell_logs.json",
                        )
                return

            if path == "/api/workspace":
                with engine_lock:
                    payload = {
                        "cwd": shell_engine.get_virtual_cwd(),
                        "workspace": shell_engine.get_workspace_tree(),
                    }
                self._send_json(payload)
                return

            if path == "/api/workspace/file":
                rel_path = query.get("path", [""])[0]
                if not rel_path:
                    self._send_json(
                        {"error": "Missing 'path' query parameter"},
                        status=HTTPStatus.BAD_REQUEST,
                    )
                    return
                try:
                    with engine_lock:
                        file_info = shell_engine.read_workspace_file(rel_path)
                    self._send_json(file_info)
                except ShellExecutionError as exc:
                    self._send_json({"error": exc.message}, status=HTTPStatus.BAD_REQUEST)
                return

            self._send_json({"error": f"Route not found: {path}"}, status=HTTPStatus.NOT_FOUND)

        # -----------------------------------------------------------------
        # HTTP POST Routes
        # -----------------------------------------------------------------

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path

            if path == "/api/execute":
                body = self._read_json_body()
                raw_cmd = str(body.get("command", ""))
                with engine_lock:
                    record = shell_engine.run_command(raw_cmd)
                    payload = {
                        "record": record.to_dict(),
                        "cwd": shell_engine.get_virtual_cwd(),
                        "prompt": shell_engine.get_prompt(),
                        "stats": shell_engine.get_stats(),
                        "workspace": shell_engine.get_workspace_tree(),
                    }
                self._send_json(payload)
                return

            if path == "/api/execute-batch":
                body = self._read_json_body()
                commands = body.get("commands", [])
                if not isinstance(commands, list):
                    self._send_json(
                        {"error": "'commands' must be a list of command strings"},
                        status=HTTPStatus.BAD_REQUEST,
                    )
                    return

                records = []
                with engine_lock:
                    for cmd in commands:
                        rec = shell_engine.run_command(str(cmd))
                        records.append(rec.to_dict())
                    payload = {
                        "records": records,
                        "cwd": shell_engine.get_virtual_cwd(),
                        "prompt": shell_engine.get_prompt(),
                        "stats": shell_engine.get_stats(),
                        "workspace": shell_engine.get_workspace_tree(),
                    }
                self._send_json(payload)
                return

            if path == "/api/workspace/reset":
                with engine_lock:
                    shell_engine.reset_workspace()
                    payload = self._build_state_snapshot()
                self._send_json(payload)
                return

            if path == "/api/logs/clear":
                with engine_lock:
                    shell_engine.logs.clear()
                    shell_engine._next_id = 1
                    payload = self._build_state_snapshot()
                self._send_json(payload)
                return

            self._send_json({"error": f"Route not found: {path}"}, status=HTTPStatus.NOT_FOUND)

    return ThreadingHTTPServer((host, port), DashboardRequestHandler)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Simple Shell — Interactive Web Dashboard & Execution Visualizer"
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8080, help="Port number (default: 8080)")
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Start server without automatically opening a browser window",
    )
    args = parser.parse_args()

    server = create_server(host=args.host, port=args.port)
    url = f"http://localhost:{args.port}"

    print("=" * 62)
    print("  Simple Shell — Execution Flow & Command Logs Dashboard")
    print("=" * 62)
    print(f"  Dashboard URL : {url}")
    print(f"  Sandbox Dir   : {PROJECT_ROOT / 'sandbox_workspace'}")
    print("  Press Ctrl+C to stop the server.")
    print("=" * 62)

    if not args.no_browser:
        threading.Timer(0.7, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Simple Shell Dashboard server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
