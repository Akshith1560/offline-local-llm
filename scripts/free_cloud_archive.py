"""Export a completed vector snapshot, or restore it into a new directory.

Supports both legacy ChromaDB (``chroma.sqlite3``) and embedded sqlite-vec
(``vectors.sqlite3``). Kept standalone for container builds that copy only
``scripts/free_cloud_archive.py`` without ``backend/``.
"""
import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "manifest.json"
MAX_BYTES = 8 * 1024**3


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def _verify_chroma(db):
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as connection:
        if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("SQLite integrity check failed")


def _verify_sqlite_vec(db):
    import sqlite_vec

    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as connection:
        connection.enable_load_extension(True)
        try:
            sqlite_vec.load(connection)
        finally:
            connection.enable_load_extension(False)
        connection.row_factory = sqlite3.Row
        if [tuple(r) for r in connection.execute("PRAGMA integrity_check").fetchall()] != [("ok",)]:
            raise ValueError("SQLite integrity check failed")
        if connection.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("SQLite foreign key check failed")
        chunk_count = int(connection.execute("SELECT COUNT(*) AS n FROM chunks").fetchone()["n"])
        fts_count = int(connection.execute("SELECT COUNT(*) AS n FROM chunks_fts_docsize").fetchone()["n"])
        if chunk_count != fts_count:
            raise ValueError(f"FTS5 docsize mismatch: chunks={chunk_count}, fts={fts_count}")
        connection.execute("SELECT rowid FROM chunks_fts LIMIT 1").fetchall()
        meta_rows = connection.execute(
            "SELECT collection_key, embedding_dim FROM store_meta ORDER BY collection_key"
        ).fetchall()
        for row in meta_rows:
            collection_key = str(row["collection_key"])
            dim = None if row["embedding_dim"] is None else int(row["embedding_dim"])
            chunk_rids = {
                int(r["rid"])
                for r in connection.execute(
                    "SELECT rid FROM chunks WHERE collection_key = ?",
                    (collection_key,),
                ).fetchall()
            }
            if dim is None:
                if chunk_rids:
                    raise ValueError(f"Collection {collection_key!r} has chunks without embedding_dim")
                continue
            vec_table = "vec_chunks_" + hashlib.sha256(collection_key.encode("utf-8")).hexdigest()[:16]
            exists = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
                (vec_table,),
            ).fetchone()
            if exists is None:
                raise ValueError(f"Missing vec0 table {vec_table!r}")
            vec_rows = connection.execute(
                f"SELECT rowid, length(embedding) AS blob_len FROM {vec_table}"
            ).fetchall()
            if chunk_rids != {int(r["rowid"]) for r in vec_rows}:
                raise ValueError(f"vec0 rowid mismatch for {collection_key!r}")
            expected_bytes = dim * 4
            if any(int(r["blob_len"]) != expected_bytes for r in vec_rows):
                raise ValueError(f"Invalid vector byte length in {vec_table!r}")


def verify(folder):
    chroma_db = folder / "chroma.sqlite3"
    vec_db = folder / "vectors.sqlite3"
    if not chroma_db.is_file() and not vec_db.is_file():
        raise ValueError("Missing vector database")
    if chroma_db.is_file():
        _verify_chroma(chroma_db)
    if vec_db.is_file():
        _verify_sqlite_vec(vec_db)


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
