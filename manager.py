"""Portable Game Account Manager server. Python 3.10+; standard library only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import tempfile
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PAGE = Path(__file__).resolve().parent / "Game-Manager-Multi-Game.html"
TOKEN = secrets.token_hex(32)
LOCK = threading.Lock()
DATA = re.compile(r"""<script\b[^>]*\bid=["']?data["']?(?=\s|>)[^>]*>(.*?)</script>""", re.S | re.I)
INIT = re.compile(r"(?m)^[ \t]*const \[managerToken,initialRevision\]\s*=\s*(?:SERVER_INIT|\[[^\r\n;]*\]);")
MAX_BODY = 16 * 1024 * 1024
CONTROL_TOKEN = secrets.token_hex(32)
STATE = PAGE.parent / ".game-manager-server.json"
LOCKFILE = PAGE.parent / ".game-manager-server.lock"

def acquire_instance():
    """Use an OS-held lock: it is automatically released after a crash."""
    f = LOCKFILE.open("a+b")
    try:
        f.seek(0, os.SEEK_END)
        if f.tell() == 0:
            f.write(b"0")
            f.flush()
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except OSError:
        f.close()
        return None


def revision(raw):
    return hashlib.sha256(raw).hexdigest()

def extract(raw):
    match = DATA.search(raw.decode("utf-8-sig"))
    if match is None:
        raise ValueError("Missing account data")
    obj = json.loads(match[1])
    validate(obj)
    return obj

def validate(obj):
    if not isinstance(obj, dict):
        raise ValueError("Invalid data")
    if not all(isinstance(obj.get(key), list) for key in ("rows", "tabs", "columns")):
        raise ValueError("Invalid lists")
    if not all(isinstance(r, dict) for r in obj["rows"]):
        raise ValueError("Invalid rows")
    if not all(isinstance(t, str) for t in obj["tabs"]):
        raise ValueError("Invalid tabs")
    if not all(isinstance(c, dict) and isinstance(c.get("name"), str) and isinstance(c.get("id"), str)
               and re.fullmatch(r"custom\d+", c["id"]) for c in obj["columns"]):
        raise ValueError("Invalid columns")
    if not all(isinstance(obj.get(k), int) for k in ("next", "seq")):
        raise ValueError("Invalid counters")

def render(raw, obj, rev=""):
    template = raw.decode("utf-8-sig")
    init = json.dumps([TOKEN, rev] if rev else [])
    out, count = INIT.subn(lambda _: "const [managerToken,initialRevision]=" + init + ";", template, count=1)
    if count != 1:
        raise ValueError("Missing server initialization")
    match = DATA.search(out)
    if match is None:
        raise ValueError("Missing account data")
    payload = json.dumps(obj, ensure_ascii=True, allow_nan=False).replace("<", r"\u003c")
    return (out[:match.start(1)] + payload + out[match.end(1):]).encode("utf-8")

def atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)

class ManagerServer(ThreadingHTTPServer):
    daemon_threads = False
    block_on_close = True

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    @property
    def expected_host(self):
        return "127.0.0.1:" + str(self.server.server_port)

    def valid_host(self):
        return self.headers.get_all("Host") == [self.expected_host]

    def respond(self, status, data, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src data:; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(data)

    def valid_control(self):
        return (self.valid_host()
                and not self.headers.get("Origin")
                and secrets.compare_digest(self.headers.get("X-Launcher-Token", ""), CONTROL_TOKEN))

    def do_GET(self):
        if self.path == "/_launcher/status":
            if not self.valid_control():
                return self.send_error(403)
            return self.respond(200, b'{"running":true}', "application/json")
        if not self.valid_host():
            return self.send_error(403)
        if self.path.split("?",1)[0] not in ("/", "/Game-Manager-Multi-Game.html"):
            return self.send_error(404)
        try:
            with LOCK:
                raw = PAGE.read_bytes()
                data = render(raw, extract(raw), revision(raw))
        except (OSError, ValueError):
            return self.send_error(503, "Game Manager HTML unavailable or invalid")
        self.respond(200, data, "text/html; charset=utf-8")

    def do_POST(self):
        if self.path == "/_launcher/stop":
            if not self.valid_control():
                return self.send_error(403)
            self.respond(200, b'{"stopping":true}', "application/json")
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        if (not self.valid_host() or self.headers.get("Origin") != "http://" + self.expected_host
                or not secrets.compare_digest(self.headers.get("X-Manager-Token", ""), TOKEN)
                or self.headers.get("Content-Type") != "application/json"):
            return self.send_error(403)
        if self.path not in ("/save", "/copy"):
            return self.send_error(404)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BODY:
                return self.send_error(413)
            obj = json.loads(self.rfile.read(length))
            validate(obj)
            with LOCK:
                raw = PAGE.read_bytes()
                extract(raw)
                if self.path == "/save" and revision(raw) != self.headers.get("X-Revision"):
                    return self.send_error(409, "File changed on disk")
                output = render(raw, obj)
                if self.path == "/save":
                    if raw != output:
                        atomic(PAGE.with_suffix(".html.bak"), raw)
                        atomic(PAGE, output)
                    path = PAGE
                else:
                    path = PAGE.with_name("Game-Manager-Copy-" + time.strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(3) + ".html")
                    with path.open("xb") as f:
                        f.write(output)
                result = json.dumps({"name": path.name, "revision": revision(output)}).encode()
        except (ValueError, TypeError, UnicodeError):
            return self.send_error(400, "Invalid account data")
        except OSError:
            return self.send_error(503, "Could not read or save the account file")
        self.respond(200, result, "application/json")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    try:
        raw = PAGE.read_bytes()
        render(raw, extract(raw))
    except (OSError, ValueError):
        raise SystemExit("Keep Game-Manager-Multi-Game.html beside manager.py, and make sure it is a valid manager file.")
    instance = acquire_instance()
    if instance is None:
        raise SystemExit("This folder already has a running server. Open the launcher to check its address.")
    server = None
    try:
        try:
            server = ManagerServer(("127.0.0.1", args.port), Handler)
        except OSError:
            server = ManagerServer(("127.0.0.1", 0), Handler)
        url = f"http://127.0.0.1:{server.server_port}/"
        atomic(STATE, json.dumps({"port": server.server_port, "token": CONTROL_TOKEN, "pid": os.getpid()}).encode())
        print("Game Account Manager:", url, flush=True)
        print("Saving to:", PAGE, flush=True)
        if not args.no_browser:
            try:
                webbrowser.open(url)
            except Exception:
                print("Open the address above manually.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    finally:
        if server is not None:
            server.server_close()
        try:
            state = json.loads(STATE.read_text())
            if state.get("token") == CONTROL_TOKEN:
                STATE.unlink(missing_ok=True)
        except (OSError, ValueError):
            pass
        instance.close()

if __name__ == "__main__":
    main()
