"""Export a completed vector snapshot, or restore it into a new directory."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import sqlite3
import tempfile
import zipfile
import os

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "manifest.json"
MAX_BYTES = 8 * 1024**3


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def verify(folder):
    db = folder / "chroma.sqlite3"
    if not db.is_file():
        raise ValueError("Missing vector database")
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as connection:
        if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("SQLite integrity check failed")


def export(snapshot, destination):
    snapshot = snapshot.resolve()
    if snapshot.parent != (ROOT / ".free-cloud/backups").resolve():
        raise ValueError("Select a completed snapshot under .free-cloud/backups")
    files = sorted(path for path in snapshot.rglob("*") if path.is_file())
    if any(path.is_symlink() for path in snapshot.rglob("*")):
        raise ValueError("Snapshot contains symlinks")
    verify(snapshot)
    destination = destination.absolute()
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Export destination must be new")
    destination.parent.mkdir(parents=True, exist_ok=True)
    manifest = {path.relative_to(snapshot).as_posix(): digest(path) for path in files}
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        archive = Path(temp) / "snapshot.zip"
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zip_file:
            for path in files:
                zip_file.write(path, "vectors/" + path.relative_to(snapshot).as_posix())
            zip_file.writestr(MANIFEST, json.dumps(manifest, sort_keys=True))
        os.link(archive, destination)


def restore(archive, destination):
    archive = Path(archive)
    if not archive.is_file():
        raise FileNotFoundError(f"Archive file not found: {archive}")
    destination = destination.absolute()
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Restore destination must be new")
    with zipfile.ZipFile(archive) as zip_file:
        entries = zip_file.infolist()
        names = {entry.filename for entry in entries}
        if len(entries) != len(names) or sum(e.file_size for e in entries) > MAX_BYTES:
            raise ValueError("Duplicate entries or archive size limit exceeded")
        if MANIFEST not in names:
            raise ValueError("Missing manifest.json")
        if zip_file.getinfo(MANIFEST).file_size > 1024**2:
            raise ValueError("Manifest too large")
        manifest = json.loads(zip_file.read(MANIFEST))
        if not isinstance(manifest, dict) or names != {MANIFEST} | {"vectors/" + n for n in manifest}:
            raise ValueError("Archive entries do not match manifest")
        destination.mkdir(mode=0o700)
        try:
            for filename, checksum in manifest.items():
                relative = PurePosixPath(filename)
                if (relative.is_absolute() or ".." in relative.parts or not relative.parts
                        or relative.as_posix() != filename or "\\" in filename or ":" in filename):
                    raise ValueError("Invalid archive path")
                output = destination.joinpath(*relative.parts)
                output.parent.mkdir(parents=True, exist_ok=True)
                with zip_file.open("vectors/" + filename) as source, output.open("xb") as target:
                    shutil.copyfileobj(source, target)
                if digest(output) != checksum:
                    raise ValueError("Archive checksum mismatch")
            verify(destination)
        except BaseException:
            shutil.rmtree(destination)
            raise


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["export", "restore"])
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    action = export if args.operation == "export" else restore
    action(args.source, args.destination)
    print("Completed", args.operation, args.destination)


if __name__ == "__main__":
    main()
