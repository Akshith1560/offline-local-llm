"""Stop the cloud services briefly, snapshot the Chroma directory and verify a copy."""
from pathlib import Path
import os, subprocess as sp, tempfile, shutil, time, hashlib, fcntl

root = Path(__file__).resolve().parents[1]
os.chdir(root)
cloud = root / ".free-cloud"
os.umask(0o077)

def digest(path):
    return {f.relative_to(path): hashlib.sha256(f.read_bytes()).digest()
            for f in path.rglob("*") if f.is_file()}

def main():
    if os.getenv("CODESPACES") != "true":
        raise SystemExit("Codespaces only")
    pid = int((cloud/"supervisor.pid").read_text())
    if pid <= 1 or b"scripts/free_cloud_supervise.sh" not in Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0"):
        raise SystemExit("No matching supervisor")
    source = cloud/"vectors"
    if not (source/"chroma.sqlite3").is_file():
        raise SystemExit("Missing vector index")
    backups = cloud/"backups"
    backups.mkdir(exist_ok=True, mode=0o700)
    os.kill(pid, 15)
    try:
        with (cloud/"launch.lock").open("a") as lock:
            for _ in range(90):
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    time.sleep(1)
            else:
                raise RuntimeError("Shutdown timed out")
            with tempfile.TemporaryDirectory(dir=backups) as temp:
                snapshot = Path(temp)/"snapshot"
                restored = Path(temp)/"restore"
                shutil.copytree(source, snapshot)
                shutil.copytree(snapshot, restored)
                if digest(source) != digest(restored):
                    raise RuntimeError("Restore checksum mismatch")
                sp.run([".venv/bin/python","-c",
                        "import sqlite3,sys; con=sqlite3.connect(sys.argv[1]); assert con.execute('pragma integrity_check').fetchone()==('ok',)",
                        str(restored/"chroma.sqlite3")], check=True)
                snapshot.rename(backups/time.strftime("%Y%m%d-%H%M%S",time.gmtime()))
                print("Snapshot restore and integrity check passed")
    finally:
        sp.run(["bash","scripts/free_cloud_launch.sh"],check=True)

if __name__ == "__main__":
    main()
