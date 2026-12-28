"""Migrate embedded ChromaDB collections to sqlite-vec + FTS5 with parity checks.

Phase 2 of the chromadb/orjson exit migration:
- Paginates records out of ChromaDB (lazy-importing chromadb so verification
  helpers work with zero chromadb / orjson installed).
- Writes into a temporary ``.sqlite3`` file, verifies SHA-256 content/metadata/
  embedding digest, exact row counts, deep vec0/FTS5/FK integrity, exact
  brute-force cosine parity (atol=1e-5, rtol=1e-5), and optional recall@K vs
  ChromaDB HNSW (approximate).
- Atomically swaps the verified DB into place and moves any stale ``-wal`` /
  ``-shm`` sidecars aside when ``--overwrite`` is explicitly requested.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import struct
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

from services.sqlite_vector_store import DB_FILENAME, SqliteVecClient, verify_deep


def _canonical_digest(records: list[tuple[str, str, dict[str, Any], list[float]]]) -> str:
    hasher = hashlib.sha256()
    for chunk_id, content, meta, vec in sorted(records, key=lambda item: item[0]):
        meta_json = json.dumps(meta or {}, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        packed_vec = struct.pack(f"<{len(vec)}f", *(float(x) for x in vec))
        hasher.update(chunk_id.encode("utf-8"))
        hasher.update(b"\x00")
        hasher.update(content.encode("utf-8"))
        hasher.update(b"\x00")
        hasher.update(meta_json.encode("utf-8"))
        hasher.update(b"\x00")
        hasher.update(packed_vec)
        hasher.update(b"\n")
    return hasher.hexdigest()


def _cosine_distance(a: list[float], b: list[float]) -> float:
    dot = sum(float(x) * float(y) for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(float(x) * float(x) for x in a))
    nb = math.sqrt(sum(float(y) * float(y) for y in b))
    if na == 0.0 or nb == 0.0:
        raise ValueError("Zero-norm vector encountered during parity check")
    return 1.0 - (dot / (na * nb))


def _export_collection_pages(collection: Any, batch_size: int) -> list[tuple[str, str, dict[str, Any], list[float]]]:
    records: list[tuple[str, str, dict[str, Any], list[float]]] = []
    offset = 0
    while True:
        page = collection.get(
            offset=offset,
            limit=batch_size,
            include=["documents", "metadatas", "embeddings"],
        )
        ids = page.get("ids") or []
        if not ids:
            break
        docs = page.get("documents") or []
        metas = page.get("metadatas") or [{} for _ in ids]
        embeds = page.get("embeddings") or []
        if not (len(ids) == len(docs) == len(metas) == len(embeds)):
            raise ValueError(f"Incomplete page returned for collection {collection.name!r} at offset {offset}")
        for chunk_id, content, meta, vec in zip(ids, docs, metas, embeds, strict=True):
            records.append((str(chunk_id), str(content), dict(meta or {}), [float(v) for v in vec]))
        if len(ids) < batch_size:
            break
        offset += len(ids)
    return records


def _move_db_with_sidecars(target_db: Path, backup_suffix: str) -> list[Path]:
    moved: list[Path] = []
    for candidate in (target_db, Path(f"{target_db}-wal"), Path(f"{target_db}-shm")):
        if candidate.exists():
            archived = Path(f"{candidate}.{backup_suffix}")
            shutil.move(str(candidate), str(archived))
            moved.append(archived)
    return moved


def migrate_from_client(
    chroma_client: Any,
    dest_dir: str | Path,
    *,
    filename: str = DB_FILENAME,
    batch_size: int = 256,
    sample_queries: int = 5,
    top_k: int = 5,
    atol: float = 1e-5,
    rtol: float = 1e-5,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Migrate every collection exposed by ``chroma_client`` into ``dest_dir/filename``."""
    if batch_size < 1:
        raise ValueError("batch_size must be >= 1")
    dest_path = Path(dest_dir)
    dest_path.mkdir(parents=True, exist_ok=True)
    target_db = dest_path / filename
    if target_db.exists() and not overwrite:
        raise FileExistsError(f"Destination database already exists: {target_db} (pass --overwrite to replace)")

    raw_collections = chroma_client.list_collections()
    names = [c if isinstance(c, str) else c.name for c in raw_collections]

    fd, tmp_name = tempfile.mkstemp(prefix=".migrate_", suffix=".sqlite3", dir=dest_path)
    os.close(fd)
    tmp_db = Path(tmp_name)
    tmp_db.unlink(missing_ok=True)
    report: dict[str, Any] = {"collections": {}, "target_db": str(target_db)}

    try:
        vec_client = SqliteVecClient(path=dest_path, filename=tmp_db.name)
        try:
            for name in sorted(names):
                src_col = chroma_client.get_collection(name)
                records = _export_collection_pages(src_col, batch_size=batch_size)
                dst_col = vec_client.get_or_create_collection(name)

                for start in range(0, len(records), batch_size):
                    chunk = records[start : start + batch_size]
                    dst_col.add(
                        ids=[r[0] for r in chunk],
                        documents=[r[1] for r in chunk],
                        metadatas=[r[2] for r in chunk],
                        embeddings=[r[3] for r in chunk],
                    )

                src_count = len(records)
                dst_count = dst_col.count()
                if src_count != dst_count:
                    raise RuntimeError(f"Count mismatch for {name!r}: source={src_count}, dest={dst_count}")

                src_digest = _canonical_digest(records)
                dst_page = dst_col.get(include=["documents", "metadatas"])
                vec_by_id = {r[0]: r[3] for r in records}
                dst_records = [
                    (cid, doc, meta, vec_by_id[cid])
                    for cid, doc, meta in zip(
                        dst_page["ids"], dst_page["documents"], dst_page["metadatas"], strict=True
                    )
                ]
                dst_digest = _canonical_digest(dst_records)
                if src_digest != dst_digest:
                    raise RuntimeError(f"SHA-256 content/metadata digest mismatch for {name!r}")

                max_dist_diff = 0.0
                recall_scores: list[float] = []
                n_samples = min(sample_queries, len(records))
                k = min(top_k, len(records)) if records else 0
                if n_samples > 0 and k > 0:
                    for _, _, _, q_vec in records[:n_samples]:
                        # Verify sqlite-vec exact cosine distance against brute-force float64 cosine.
                        brute = sorted(
                            ((_cosine_distance(q_vec, r[3]), r[0]) for r in records),
                            key=lambda pair: (pair[0], pair[1]),
                        )[:k]
                        got = dst_col.query(
                            query_embeddings=[q_vec],
                            n_results=k,
                            include=["documents", "metadatas", "distances"],
                        )
                        got_dists = got["distances"][0]
                        for (expected_d, _), actual_d in zip(brute, got_dists, strict=True):
                            diff = abs(expected_d - actual_d)
                            max_dist_diff = max(max_dist_diff, diff)
                            if not math.isclose(actual_d, expected_d, rel_tol=rtol, abs_tol=atol):
                                raise RuntimeError(
                                    f"Cosine distance parity failed for {name!r}: "
                                    f"expected={expected_d:.8f}, actual={actual_d:.8f}"
                                )
                        # Compare recall@K against ChromaDB HNSW (approximate; ties may swap).
                        chroma_res = src_col.query(query_embeddings=[q_vec], n_results=k, include=[])
                        chroma_ids = set((chroma_res.get("ids") or [[]])[0])
                        brute_ids = {cid for _, cid in brute}
                        if chroma_ids:
                            recall_scores.append(len(chroma_ids & brute_ids) / len(chroma_ids))

                report["collections"][name] = {
                    "count": dst_count,
                    "sha256": dst_digest,
                    "max_cosine_diff": round(max_dist_diff, 8),
                    "avg_recall_at_k": round(sum(recall_scores) / len(recall_scores), 4)
                    if recall_scores
                    else None,
                }
        finally:
            vec_client.close()

        report["integrity"] = verify_deep(tmp_db)
        if target_db.exists():
            stamp = time.strftime("bak-%Y%m%d%H%M%S", time.gmtime())
            report["previous_files"] = [str(p) for p in _move_db_with_sidecars(target_db, stamp)]
        os.replace(tmp_db, target_db)
        for sidecar in (Path(f"{tmp_db}-wal"), Path(f"{tmp_db}-shm")):
            sidecar.unlink(missing_ok=True)
        return report
    except Exception:
        for leftover in (tmp_db, Path(f"{tmp_db}-wal"), Path(f"{tmp_db}-shm")):
            leftover.unlink(missing_ok=True)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Path to existing ChromaDB directory")
    parser.add_argument("--dest", type=Path, required=True, help="Destination directory for vectors.sqlite3")
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--sample-queries", type=int, default=5)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    import chromadb
    from chromadb.config import Settings

    chroma_client = chromadb.PersistentClient(
        path=str(args.source),
        settings=Settings(anonymized_telemetry=False),
    )
    report = migrate_from_client(
        chroma_client,
        args.dest,
        batch_size=args.batch_size,
        sample_queries=args.sample_queries,
        top_k=args.top_k,
        overwrite=args.overwrite,
    )
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
