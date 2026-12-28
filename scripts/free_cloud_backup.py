"""Stop the cloud services briefly, snapshot the vector directory and verify a copy.

Supports embedded sqlite-vec (``vectors.sqlite3`` via SQLite Online Backup API +
deep ``vec0``/FTS5 verification) as well as legacy ChromaDB (``chroma.sqlite3``).
"""
import fcntl
import hashlib
import os
import shutil
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path

root = Path(__file__).resolve().parents[1]
os.chdir(root)
cloud = root / ".free-cloud"
os.umask(0o077)


def digest(path):
    return {
        f.relative_to(path): hashlib.sha256(f.read_bytes()).digest()
        for f in path.rglob("*")
        if f.is_file()
    }


def _snapshot_sqlite_vec(source_db: Path, snapshot_dir: Path, restored_dir: Path) -> None:
    sys.path.insert(0, str(root / "backend"))
    from services.sqlite_vector_store import backup_sqlite_vec, verify_deep

    snapshot_dir.mkdir(parents=True, exist_ok=True)
    restored_dir.mkdir(parents=True, exist_ok=True)
    snap_db = snapshot_dir / "vectors.sqlite3"
    rest_db = restored_dir / "vectors.sqlite3"
    backup_sqlite_vec(source_db, snap_db)
    shutil.copy2(snap_db, rest_db)
    if hashlib.sha256(snap_db.read_bytes()).digest() != hashlib.sha256(rest_db.read_bytes()).digest():
        raise RuntimeError("Restore checksum mismatch for vectors.sqlite3")
    verify_deep(rest_db)


def main():
    if os.getenv("CODESPACES") != "true":
        raise SystemExit("Codespaces only")
    pid = int((cloud / "supervisor.pid").read_text())
    if pid <= 1 or b"scripts/free_cloud_supervise.sh" not in Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0"):
        raise SystemExit("No matching supervisor")
    source = cloud / "vectors"
    has_vec = (source / "vectors.sqlite3").is_file()
    has_chroma = (source / "chroma.sqlite3").is_file()
    if not has_vec and not has_chroma:
        raise SystemExit("Missing vector index")
    backups = cloud / "backups"
    backups.mkdir(exist_ok=True, mode=0o700)
    os.kill(pid, 15)
    try:
        with (cloud / "launch.lock").open("a") as lock:
            for _ in range(90):
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    time.sleep(1)
            else:
                raise RuntimeError("Shutdown timed out")
            with tempfile.TemporaryDirectory(dir=backups) as temp:
                snapshot = Path(temp) / "snapshot"
                restored = Path(temp) / "restore"
                if has_vec:
                    _snapshot_sqlite_vec(source / "vectors.sqlite3", snapshot, restored)
                else:
                    shutil.copytree(source, snapshot)
                    shutil.copytree(snapshot, restored)
                    if digest(source) != digest(restored):
                        raise RuntimeError("Restore checksum mismatch")
                    sp.run(
                        [
                            ".venv/bin/python",
                            "-c",
                            (
                                "import sqlite3,sys; con=sqlite3.connect(sys.argv[1]); "
                                "assert con.execute('pragma integrity_check').fetchone()==('ok',)"
                            ),
                            str(restored / "chroma.sqlite3"),
                        ],
                        check=True,
                    )
                snapshot.rename(backups / time.strftime("%Y%m%d-%H%M%S", time.gmtime()))
                print("Snapshot restore and integrity check passed")
    finally:
        sp.run(["bash", "scripts/free_cloud_launch.sh"], check=True)


if __name__ == "__main__":
    main()
