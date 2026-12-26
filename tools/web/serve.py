"""Xem dist/ ở máy: áp _headers + _redirects + 404.html gần giống Cloudflare Pages (không phải bản giả lập đầy đủ).

    python tools/web/serve.py [--port 8787] [--lan]
"""
from __future__ import annotations

import argparse
import fnmatch
import re
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def rules(dist: Path) -> list[tuple[re.Pattern, list[tuple[str, str]]]]:
    out: list[tuple[re.Pattern, list[tuple[str, str]]]] = []
    for line in (dist / "_headers").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line.startswith(" "):
            pattern = re.escape(line.strip()).replace(r"\*", ".*")
            out.append((re.compile(re.sub(r":[a-z]+", "[^/]+", pattern) + r"\Z"), []))
        else:
            key, value = line.strip().split(":", 1)
            out[-1][1].append((key, value.strip()))
    return out


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".wasm": "application/wasm",
                      ".json": "application/json", ".data": "application/octet-stream", ".unityweb": "application/octet-stream"}

    def __init__(self, *a, header_rules, redirects, **kw):
        self.header_rules = header_rules
        self.redirects = redirects
        super().__init__(*a, **kw)

    def send_head(self):
        path = self.path.split("?")[0].split("#")[0]
        if path in self.redirects:
            to, code = self.redirects[path]
            self.send_response(code)
            self.send_header("Location", to)
            self.end_headers()
            return None
        if path in ("/_headers", "/_redirects"):
            self.send_error(404)
            return None
        return super().send_head()

    def end_headers(self):
        path = self.path.split("?")[0]
        for pattern, headers in self.header_rules:
            if pattern.match(path):
                for key, value in headers:
                    if key.lower() != "content-type":
                        self.send_header(key, value)
        super().end_headers()

    def send_error(self, code, message=None, explain=None):
        page = Path(self.directory) / "404.html"
        if code != 404 or not page.exists():
            return super().send_error(code, message, explain)
        body = page.read_bytes()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)


class Server(ThreadingHTTPServer):
    request_queue_size = 128   # mặc định 5: Windows từ chối kết nối khi trang gọi nhiều file cùng lúc


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=str(ROOT / "dist"))
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--lan", action="store_true", help="cho điện thoại cùng Wi-Fi mở được")
    args = ap.parse_args()
    dist = Path(args.dir).resolve()
    redirects = {}
    for line in (dist / "_redirects").read_text(encoding="utf-8").split("\n"):
        parts = line.split()
        if len(parts) >= 2 and not line.startswith("#"):
            redirects[parts[0]] = (parts[1], int(parts[2]) if len(parts) > 2 else 302)
    handler = partial(Handler, directory=str(dist), header_rules=rules(dist), redirects=redirects)
    server = Server(("0.0.0.0" if args.lan else "127.0.0.1", args.port), handler)
    print(f"http://localhost:{args.port}/  (Ctrl+C để tắt)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
