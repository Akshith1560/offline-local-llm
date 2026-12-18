import hashlib
import json
import shutil
import subprocess
import sqlite3
import sys
import threading
import zipfile
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.request import urlopen

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts import free_cloud_archive as archive, free_cloud_benchmark as benchmark


@pytest.fixture
def snapshot(tmp_path, monkeypatch):
    monkeypatch.setattr(archive, "ROOT", tmp_path)
    folder = tmp_path / ".free-cloud/backups/one"
    folder.mkdir(parents=True)
    with closing(sqlite3.connect(folder / "chroma.sqlite3")) as db:
        db.execute("CREATE TABLE sample AS SELECT 42 AS id")
    (folder / "segment").mkdir()
    (folder / "segment/data").write_bytes(b"vector")
    return folder


def test_roundtrip(snapshot, tmp_path):
    output = tmp_path / "new/index.zip"
    archive.export(snapshot, output)
    with pytest.raises(FileExistsError, match="Export destination"):
        archive.export(snapshot, output)
    dest = tmp_path / "recovered"
    archive.restore(output, dest)
    assert (dest / "segment/data").read_bytes() == b"vector"
    with closing(sqlite3.connect(dest / "chroma.sqlite3")) as db:
        assert db.execute("SELECT id FROM sample").fetchone() == (42,)
    with pytest.raises(FileExistsError):
        archive.restore(output, dest)


def test_missing_archive(tmp_path):
    with pytest.raises(FileNotFoundError, match="Archive file"):
        archive.restore(tmp_path / "missing.zip", tmp_path / "target")


@pytest.mark.parametrize("case", ["missing", "mismatch", "checksum", "corrupt"])
def test_invalid_snapshot(tmp_path, case):
    path = tmp_path / "snapshot.zip"
    data = b"invalid SQLite file" * 32
    digest = hashlib.sha256(data).hexdigest()
    with zipfile.ZipFile(path, "w") as file:
        file.writestr("vectors/chroma.sqlite3", data)
        if case != "missing":
            manifest = {"chroma.sqlite3": digest if case != "checksum" else "0" * 64}
            file.writestr(archive.MANIFEST, json.dumps({} if case == "mismatch" else manifest))
    dest = tmp_path / "target"
    errors = {"missing": "Missing manifest", "mismatch": "do not match", "checksum": "checksum"}
    if case == "corrupt":
        with pytest.raises(sqlite3.DatabaseError):
            archive.restore(path, dest)
    else:
        with pytest.raises(ValueError, match=errors[case]):
            archive.restore(path, dest)
    assert not dest.exists()


def test_benchmark(tmp_path, monkeypatch, capsys):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            assert self.path == "/api/models"
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"engines":{"ollama":["tiny"]}}')

        def do_POST(self):
            assert self.path == "/api/chat/stream"
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert payload["model"] == "tiny"
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"type":"token","text":"hello"}\n{"type":"done"}\n')

    key = tmp_path / ".free-cloud/api-key"
    key.parent.mkdir()
    key.write_text("test-only-value")
    monkeypatch.setattr(benchmark, "__file__", str(tmp_path / "scripts/benchmark.py"))
    monkeypatch.setattr(sys, "argv", ["benchmark", "tiny", "--runs", "1"])
    times = iter([1, 1.125, 1.5])
    monkeypatch.setattr(benchmark, "perf_counter", lambda: next(times))
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        def local_request(request, timeout):
            request.full_url = f"http://127.0.0.1:{server.server_port}{request.selector}"
            return urlopen(request, timeout=timeout)

        monkeypatch.setattr(benchmark, "urlopen", local_request)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            benchmark.main()
        finally:
            server.shutdown()
            thread.join()
    result = capsys.readouterr()
    assert key.read_text() not in result.out + result.err
    assert json.loads(result.out) == {
        "model": "tiny", "run": 1, "first_token_ms": 125, "total_ms": 500,
    }


def test_archive_cli(snapshot, tmp_path):
    """Exercise the actual entry point on both CI platforms in a disposable root."""
    script = tmp_path / "scripts" / "free_cloud_archive.py"
    script.parent.mkdir()
    shutil.copyfile(archive.__file__, script)
    output = tmp_path / "new folder" / "index.zip"
    restored = tmp_path / "restored index"

    def run(operation, source, target):
        return subprocess.run(
            [sys.executable, str(script), operation, str(source), str(target)],
            cwd=tmp_path, capture_output=True, timeout=30,
        )

    for operation, source, target in [
        ("export", snapshot, output), ("restore", output, restored),
    ]:
        result = run(operation, source, target)
        assert result.returncode == 0, result.stderr
        assert result.stdout.startswith(f"Completed {operation} ".encode())
        assert run(operation, source, target).returncode != 0
    assert (restored / "segment/data").read_bytes() == b"vector"
    assert archive.digest(restored / "chroma.sqlite3") == archive.digest(snapshot / "chroma.sqlite3")
