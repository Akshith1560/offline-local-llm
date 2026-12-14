# Studio RC handoff · 2026-12-14 UTC

**Hold v1.0.** Work is local to the Codex cloud checkout at `/workspace/offline-local-llm-studio-rc`. Branch `development/studio-v1-rc` starts from `08770226a35737dc7210ae78a79042d532145f73`. Use `git log -1 --oneline` for the review commit and `git diff HEAD^ HEAD` for its changes. Preserve the separate React workspace at `/workspace/offline-local-llm`. No push, merge or tag was performed.

## Work log

- 06:05–06:07 UTC · Created an independent Git checkout from the pinned object and a Python 3.11 environment. Reproduced archive failures (`3 failed, 4 passed in 0.68s`) and Chromium Stop output (`Actual value: Response incomplete.`).
- 06:07–06:08 · Handled user aborts separately from stream errors. Added archive parent creation, explicit destination, input and manifest checks, and deterministic SQLite close. Added browser, archive, benchmark, configuration and ranking tests. Included the imported scripts in the backend Docker image. CI checks each shell file separately and real inference includes RC pushes.
- 06:08–06:10 · Ran host and container suites, Chromium against real loopback FastAPI, Ollama and Chroma, model timings and a stopped-index restore. The original Compose build failed during pip TLS validation. A temporary build used the host CA as a BuildKit secret only for pip. No certificate or key is packaged.

## Continue in an isolated cloud workspace

Use a clean checkout of the base above and apply the supplied format patch with `git am` only if the review commit is absent. Keep legacy README.md and docs/API.md unchanged. No laptop setup is required.

```bash
uv venv --python 3.11
uv pip install -r backend/requirements.txt
.venv/bin/python -m compileall -q backend scripts
.venv/bin/python -m pytest backend/tests -q
node --check backend/web/app.js
for script in scripts/cloud_*.sh scripts/free_cloud_*.sh; do bash -n "$script" || exit 1; done
python -m json.tool .devcontainer/devcontainer.json >/dev/null
docker compose -f docker/docker-compose.yml config --quiet
docker compose -f docker/docker-compose.yml build backend
docker compose -f docker/docker-compose.yml run --rm --no-deps backend python -m pytest backend/tests -q
```

For the optional browser test, use a disposable empty index and an authenticated Studio on loopback port 8000 with a matching .free-cloud/api-key and working local generation and embedding models. The test adds two synthetic documents. Run `CHROMIUM_PATH=/usr/bin/chromium python scripts/studio_browser_check.py` with Python Playwright available. The observed answer depends on model weights.

## Review boundary

The exact results and timing samples are in STUDIO_V1_ACCEPTANCE.md. [NOT RUN / BLOCKED] Fresh pip-audit and adversarial testing were excluded. Carry forward the eight previously reported advisories for chromadb 1.5.9 and orjson 3.13.0 as unconfirmed. Additional malformed path and symlink cases and the full forwarded-origin rejection matrix remain outside this test pass. No independent typecheck or full accessibility audit was performed.

Keep the release blocked pending the open acceptance gates. Use a real free Codespace only after confirming quota and the zero-spend cap. Confirm port privacy, supervisor, backup and stop/resume there. Repeat retrieval and timing with distinct installed models. Obtain approval before publishing the branch for CI and before any merge or tag.

## Recorded output

```text
30 passed in 1.99s
30 passed in 2.86s
Generation stopped.
Completed locally · first chunk 1435 ms · total 5001 ms The gate for AX-102 is **blue**. [1]
Studio browser checks passed
Completed export .free-cloud/export/final.zip
Completed restore .free-cloud/restored-final
{"status":"ready","engines":{"ollama":{"online":true,"models":1}},"authentication_enabled":true,"network_policy":"local engine origins; enforce egress at OS/network layer"}['AX-101.txt', 'AX-102.txt']
AX-102.txt The gate for AX-102 is blue. [1]
{"model": "studio-chat:latest", "run": 1, "first_token_ms": 394, "total_ms": 19540}
{"model": "studio-chat:latest", "run": 2, "first_token_ms": 504, "total_ms": 2448}
{"model": "studio-chat:latest", "run": 3, "first_token_ms": 213, "total_ms": 1956}
```
