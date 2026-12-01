"""Subprocess harness for catalog CLI integration tests."""

from __future__ import annotations

import gzip
import os
import shutil
import subprocess
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from django.db import connection

from api.tests.catalog import constants as catalog_constants


def database_url(host: str) -> str:
    cfg = connection.settings_dict
    auth = f"{cfg['USER']}:{cfg['PASSWORD']}"
    location = f"{host}:{cfg['PORT']}"
    return f"postgres://{auth}@{location}/{cfg['NAME']}"


def remote_url() -> str:
    auth = f"juzi:{catalog_constants._PASSWORD}"
    return f"postgres://{auth}@{catalog_constants._REMOTE_HOST}:5432/juzi"


def authority_local_url(*, query: str) -> str:
    auth = f"juzi:{catalog_constants._PASSWORD}"
    return f"postgres://{auth}@{catalog_constants._HOST}:5432/juzi?{query}"


def env_text(url: str, catalog_url: str) -> str:
    database = f"DATABASE_URL='{url}'"
    catalog = f"JUZI_CATALOG_URL='{catalog_url}'"
    return catalog_constants._NL.join([database, catalog, ""])


def gzip_line(text: str) -> bytes:
    payload = bytearray(text.encode())
    payload.append(10)
    return gzip.compress(bytes(payload))


class Harness:
    def __init__(self, tmp_path: Path, url: str) -> None:
        self.root = tmp_path
        self.extra: dict[str, str] = {}
        self.close_stdin = False
        self.catalog_url = ""
        self._httpd: ThreadingHTTPServer | None = None
        self._database_url = url
        (self.root / catalog_constants._BIN).mkdir()
        (self.root / catalog_constants._WORK).mkdir()
        (self.root / catalog_constants._ENV_NAME).write_text(env_text(url, ""))

    def catalog(self) -> Path:
        return self.root / catalog_constants._WORK / catalog_constants._GZIP_NAME

    def invoke(
        self,
        args: list[str],
        stdin: str | None,
    ) -> subprocess.CompletedProcess[str]:
        connection.close()
        command = ["uv", "run", "python", "-m", "api.catalog", *args]
        options: dict[str, object] = {
            "text": True,
            "capture_output": True,
            "env": self._child_env(),
            "cwd": catalog_constants.ROOT,
            "check": False,
        }
        if self.close_stdin:
            options["stdin"] = subprocess.DEVNULL
        else:
            options["input"] = "" if stdin is None else stdin
        return subprocess.run(command, **options)

    def publish_http(self, source: Path) -> str:
        """Serve ``source`` over local HTTP as the public catalog URL."""
        http_root = self.root / catalog_constants._HTTP
        http_root.mkdir(exist_ok=True)
        shutil.copyfile(source, http_root / catalog_constants._GZIP_NAME)
        if self._httpd is None:
            request_handler = partial(
                SimpleHTTPRequestHandler,
                directory=str(http_root),
            )
            self._httpd = ThreadingHTTPServer(
                (catalog_constants._HOST, 0),
                request_handler,
            )
            threading.Thread(target=self._httpd.serve_forever, daemon=True).start()
        port = self._httpd.server_address[1]
        host = catalog_constants._HOST
        name = catalog_constants._GZIP_NAME
        self.catalog_url = f"http://{host}:{port}/{name}"
        (self.root / catalog_constants._ENV_NAME).write_text(
            env_text(self._database_url, self.catalog_url),
        )
        return self.catalog_url

    def install_fake_psql(self) -> Path:
        psql = self.root / catalog_constants._BIN / "psql"
        psql.write_text(catalog_constants._FAKE_PSQL)
        psql.chmod(catalog_constants._EXEC_MODE)
        log = self.root / "psql.log"
        self.extra["PSQL_LOG"] = str(log)
        return log

    def _child_env(self) -> dict[str, str]:
        env = os.environ.copy()
        env["ENV_FILE"] = str(self.root / catalog_constants._ENV_NAME)
        env["DATABASE_URL"] = self._database_url
        inherited = os.environ.get("PATH", "")
        stub = str(self.root / catalog_constants._BIN)
        env["PATH"] = os.pathsep.join([stub, inherited])
        env.pop("JUZI_LOAD_CATALOG_YES", None)
        if self.catalog_url:
            env["JUZI_CATALOG_URL"] = self.catalog_url
        else:
            env.pop("JUZI_CATALOG_URL", None)
        env.update(self.extra)
        return env
