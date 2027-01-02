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

For the optional browser test, use a disposable empty index and an authenticated Studio on loopback port 8000 with a matching .free-cloud/api-key and working local generation and embedding models. The test adds two synthetic documents. Run `npm ci --prefix typed-ui/studio` followed by `CHROMIUM_PATH=/usr/bin/chromium npm --prefix typed-ui/studio test` using Node 24. The observed answer depends on model weights.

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

## 2026-12-18 UTC · Follow-up to ce2b178

[VERIFIED-EXECUTION] Linux Python 3.11 printed `31 passed in 3.46s`. Docker printed `31 passed in 2.75s` with the temporary BuildKit CA mount. The stock build again failed with CERTIFICATE_VERIFY_FAILED. Compileall, Node syntax, seven shell scripts, devcontainer JSON, Compose configurations, workflow shell syntax and Ruff F/E9 passed.

The new archive test invokes the CLI in a disposable project with paths containing spaces. It checks both successful operations, overwrite refusal and recovered bytes. The existing Ubuntu and Windows matrix discovers it. The real-inference workflow now calls the full browser script after deleting its persistence fixture. The script uses the CI API_KEY or the existing local key file.

[VERIFIED-EXECUTION] Chromium with Ollama and a fresh Chroma index exercised Stop, themes, retrieval, history and the mobile drawer. A prior substring check accepted an ambiguous answer. The revised check requires the quoted sentence, a first-source citation and exact history restoration. Citation position may vary. Other valid phrasings can still fail this strict quotation test. The run used one Qwen model under two names.

```text
Generation stopped.
Completed locally · first chunk 1136 ms · total 3871 ms The exact sentence about AX-102 is: [1] The garden project AX-102 has a blue gate.
Studio browser checks passed
```

[NOT RUN / BLOCKED] Hosted Actions including Windows, actual Codespaces, a second distinct model, GPU/vLLM and fresh dependency audit remain pending. Release remains on hold. For a checkout already at ce2b178 apply only the follow-up patch. For the original base use the two-commit series instead.

---

## 2026-12-27 UTC · hardening/v80-studio-v1-acceptance-and-audit (this session)

Created clean linked git worktree off freshly fetched `origin/main` (`64a71d4`) at `C:\Users\panen\Projects\offline-local-llm-wt`, branch `hardening/v80-studio-v1-acceptance-and-audit` tracking origin/main. No merge to main, no force-push, no tag. `$0` throughout (no paid services, no cloud writes).

Inspected:
- `backend/app.py` — local-only engine-origin enforcement, API-key HMAC compare, cross-origin/cross-site denial, security headers, 10 MiB upload cap, Chroma document lifecycle, citation grounding. Reviewed, no code defect.
- `backend/tests/test_integration.py` — **8 passed** (citation grounding, stream duplication, auth/host/models, persistent document lifecycle).
- Active branches: `development/studio-v1-rc` confirmed only on `origin` at `08770226a35737dc7210ae78a79042d532145f73` (not checked out). Current branch: `hardening/v80-studio-v1-acceptance-and-audit`.

Verification results (all `[VERIFIED-EXECUTION]`, Python 3.13.1):
- `python -m pytest backend/tests/test_integration.py -v` → 8 passed
- `python -m pytest backend/tests -q` (repo root) → 64 passed
- `npx eslint src` → exit 0
- `CI=true npm test` (frontend) → 2 suites / 6 passed
- `npm run build` (frontend) → compiled successfully
- `python -m pip_audit -r backend/requirements.txt` → **13 known vulnerabilities in 2 packages**, exit 1:
  - chromadb 1.5.9: PYSEC-2026-311, PYSEC-2026-3813/3814/3815
  - orjson 3.13.0: PYSEC-2026-4403/4404/4405/4406
  - No fix versions reported; tracked open, not suppressed.

No verified backend/test code issue found requiring a fix. Legacy `README.md`, `docs/API.md`, and the original offline edition preserved unchanged.

Updated `STUDIO_V1_ACCEPTANCE.md` with this evidence; committing reviewed files on `hardening/v80-studio-v1-acceptance-and-audit` and opening a PR against main (no merge).

### Studio TypeScript migration

Edit typed-ui/studio/app.ts and run npm --prefix typed-ui/studio run build. Commit the generated backend/web/app.js with the source. The browser acceptance test now lives at typed-ui/studio/browser.mts. Both the original Python test and its TypeScript replacement passed against a local fixture in Chromium at desktop and mobile viewport sizes. Real model acceptance runs separately in GitHub Actions. Physical-device behavior remains unverified.
