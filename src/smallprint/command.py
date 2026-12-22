"""Turn a command line into an extractor: HTML on stdin, or a {file} or {url} placeholder in the command."""
from __future__ import annotations

import os
import shlex
import signal
import subprocess
import tempfile
import threading
from collections.abc import Sequence
from contextlib import AbstractContextManager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .check import ExtractorError
from .pages import Page


class Command(AbstractContextManager):
    """Runs the command once per page. Use as a context manager: `{url}` needs a local server, `{file}` a folder."""

    def __init__(self, argv: Sequence[str], timeout: float = 60):
        if not argv:
            raise ValueError("no command")
        # One argument with a space in it is a shell line, so pipes work: smallprint 'mytool - | tidy-up'
        self.shell = len(argv) == 1 and any(c.isspace() for c in argv[0])
        self.argv = list(argv)
        self.timeout = timeout
        self.wants_url = any("{url}" in a for a in argv)
        self.wants_file = any("{file}" in a for a in argv)
        self._server: ThreadingHTTPServer | None = None
        self._folder: tempfile.TemporaryDirectory | None = None

    def __enter__(self) -> Command:
        if self.wants_file:
            self._folder = tempfile.TemporaryDirectory(prefix="smallprint-")
        if self.wants_url:
            self._server = _serve()
        return self

    def __exit__(self, *_: object) -> None:
        if self._server:
            self._server.shutdown()
            self._server.server_close()
        if self._folder:
            self._folder.cleanup()

    def __call__(self, page: Page, plain: bool) -> str:
        html = page.plain_html if plain else page.html
        name = f"{page.id}{'.plain' if plain else ''}.html"
        values = {}
        if self._server:
            self._server.pages[f"/{name}"] = html  # type: ignore[attr-defined]
            values["{url}"] = f"http://127.0.0.1:{self._server.server_port}/{name}"
        if self._folder:
            path = Path(self._folder.name) / name
            path.write_text(html, encoding="utf-8")
            values["{file}"] = str(path)
        argv = [self._fill(a, values) for a in self.argv]
        return self._run(argv, "" if values else html)

    def _fill(self, arg: str, values: dict[str, str]) -> str:
        for name, value in values.items():
            arg = arg.replace(name, shlex.quote(value) if self.shell else value)
        return arg

    def _run(self, argv: list[str], stdin: str) -> str:
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
        posix = os.name == "posix"
        try:
            # Its own process group, so that a timeout also ends what a shell line has started.
            process = subprocess.Popen(argv[0] if self.shell else argv, shell=self.shell, env=env,
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                       start_new_session=posix)
        except OSError as error:
            raise ExtractorError(f"could not start {argv[0]}: {error.strerror or error}") from None
        try:
            out, err = process.communicate(stdin.encode("utf-8"), timeout=self.timeout)
        except subprocess.TimeoutExpired:
            if posix:
                os.killpg(process.pid, signal.SIGKILL)
            else:
                process.kill()
            process.communicate()
            raise ExtractorError(f"no answer after {self.timeout:g} seconds") from None
        if process.returncode:
            lines = err.decode("utf-8", "replace").strip().splitlines()
            raise ExtractorError(f"exit code {process.returncode}" + (f": {lines[-1][:200]}" if lines else ""))
        return out.decode("utf-8", "replace")


def _serve() -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            html = self.server.pages.get(self.path.split("?")[0])  # type: ignore[attr-defined]
            body = (html or "not found").encode("utf-8")
            self.send_response(200 if html else 404)
            self.send_header("Content-Type", "text/html; charset=utf-8" if html else "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        do_HEAD = do_GET

        def log_message(self, *_: object) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.pages = {}  # type: ignore[attr-defined]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
