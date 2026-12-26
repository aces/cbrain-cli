"""A small fake CBRAIN server for running the CLI in a subprocess."""

import contextlib
import json
import secrets
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler
from socketserver import TCPServer


class FakeCbrain(TCPServer):
    """
    Serve login, logout and user details for `users`: {login: user}.

    This is not an HTTPServer because that looks up the host name when it starts,
    which took over 30 seconds on macOS in CI.
    """

    def __init__(self, users):
        super().__init__(("127.0.0.1", 0), _Handler)
        self.url = f"http://127.0.0.1:{self.server_address[1]}"
        self.users = users
        self.tokens = {}  # Tokens the server currently accepts: {token: login}
        self.requests = []  # (method, path, login the token belongs to)


class _Handler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, format, *args):
        """Keep request logs out of the test output."""

    def _reply(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authenticate(self):
        """Record the request and return its token and login, or None for both."""
        token = self.headers.get("Authorization", "").removeprefix("Bearer ")
        login = self.server.tokens.get(token)
        self.server.requests.append((self.command, self.path, login))
        return (token, login) if login else (None, None)

    def do_POST(self):
        self._authenticate()
        body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
        if self.path != "/session":
            return self._reply(404, {"error": "Not found"})
        form = dict(urllib.parse.parse_qsl(body))
        user = self.server.users.get(form.get("login"))
        if not user or form.get("password") != user["password"]:
            return self._reply(401, {"error": "Unauthorized"})
        token = secrets.token_hex(16)
        self.server.tokens[token] = form["login"]
        self._reply(200, {"cbrain_api_token": token, "user_id": user["id"]})

    def do_GET(self):
        _, login = self._authenticate()
        if not login:
            return self._reply(401, {"error": "Unauthorized"})
        user = self.server.users[login]
        if self.path != f"/users/{user['id']}":
            return self._reply(404, {"error": "Not found"})
        self._reply(200, {"id": user["id"], "login": login, "full_name": user["full_name"]})

    def do_DELETE(self):
        token, login = self._authenticate()
        if not login:
            return self._reply(401, {"error": "Unauthorized"})
        if self.path != "/session":
            return self._reply(404, {"error": "Not found"})
        del self.server.tokens[token]
        self._reply(200, {})


@contextlib.contextmanager
def run_fake_cbrain(users):
    """Run the server on a free loopback port, and stop it on exit."""
    with FakeCbrain(users) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join()
