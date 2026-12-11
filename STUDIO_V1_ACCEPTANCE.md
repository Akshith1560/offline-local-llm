# Private AI Studio v1.0 release candidate

This branch combines the v0.9.1 recovery and backup work and the v0.9.2 retrieval and model work. Complete this checklist in one pass before tagging v1.0.

| Check | Pass condition |
|---|---|
| Private access | Codespaces shows port 8000 as Private. The app requires a valid API key. A foreign origin and a missing key are rejected. |
| Chat and interface | A real response streams. Stop, New chat, theme, phone layout, and opt-in browser history work. |
| Service recovery | Stop the backend during idle testing. The supervisor restarts it and the health endpoint returns HTTP 200. |
| Full Codespace lifecycle | Index a synthetic test document. Stop the Codespace in GitHub, resume the same Codespace, and verify the app starts without a terminal command and can cite the document. |
| Portable archive | Run the commands below. Extract into a fresh directory and verify the restored document through a locally started backend configured with that directory. |
| Retrieval | Upload two short documents with similar descriptions and different reference codes. Ask for the exact code. Check the response and expand the source excerpts. |
| Model selection | Install a second CPU-friendly local model if storage allows. Select both models in turn and verify each streams a response. |
| Timing | Record first-token and total times for the primary and second model. Label a run cold only if the model was unloaded before the run. |
| Release | Confirm Ubuntu, Windows, Docker, and real-inference checks for the candidate commit. Tag v1.0 only after the full acceptance pass. |

## Export and restore

Run the existing snapshot command while the cloud service is idle.

```bash
.venv/bin/python scripts/free_cloud_backup.py
python scripts/free_cloud_archive.py export .free-cloud/backups/<snapshot-id> /tmp/private-ai-index.zip
python scripts/free_cloud_archive.py restore /tmp/private-ai-index.zip .free-cloud/restored-index
```

Replace the snapshot placeholder with the completed folder name. The ZIP contains unencrypted document index data and excludes authentication keys and chat history. Download or store it privately. Restore creates a new directory, validates member paths and hashes, and runs SQLite integrity checks. Keep the active index in place when testing.

## Benchmark installed models

```bash
python scripts/free_cloud_benchmark.py qwen2.5:1.5b <installed-second-model> --runs 3
```

Use the exact name from the model selector. The benchmark prints model names and elapsed times. It reads the access key inside the Codespace.
