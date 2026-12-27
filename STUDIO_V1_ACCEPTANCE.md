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

## 2026-12-14 UTC · Codex cloud RC evidence

Release remains on hold. Tested on Linux CPU on development/studio-v1-rc based on 08770226a3. The following evidence applies to the isolated cloud checkout.

| Gate | Evidence |
|---|---|
| 1 · Static checks | [VERIFIED-EXECUTION] Python compileall, Node syntax, seven individual bash syntax checks, devcontainer JSON and three Compose configurations exited 0. Both workflow files parsed. Ruff F and E9 on changed Python files printed `All checks passed!` |
| 2 · Linux | [VERIFIED-EXECUTION] Python 3.11 reported `30 passed in 1.99s`. Includes configuration validation, forwarded POST and DELETE contract, existing 401/403 cases, candidate selection, SQLite archives and benchmark output. |
| 3 · Docker | [VERIFIED-EXECUTION] Compose backend tests reported `30 passed in 2.86s`. Stock build failed with `CERTIFICATE_VERIFY_FAILED`. A temporary Dockerfile mounted the host CA for pip. Standard CI build remains unconfirmed. |
| 4 · Browser | [VERIFIED-EXECUTION] Chromium at 1440×900 streamed, stopped, started a new chat, cycled themes, checked opt-in persistence and erase, and expanded citations. At 375×812 the drawer opened and closed without horizontal overflow. |
| 5 · Recovery | [VERIFIED-EXECUTION] Exported a stopped Chroma copy, restored into a fresh directory, started a new process, listed both documents and retrieved AX-102 first. |
| 6 · Dependencies | [INSPECTED-ONLY] Installed chromadb 1.5.9 and orjson 3.13.0 match the earlier report of eight advisories. [NOT RUN / BLOCKED] No new pip-audit result. Current applicability, count and fix status remain unconfirmed. |
| 7 · Inference | [VERIFIED-EXECUTION] One Qwen model on Ollama CPU. The chat alias studio-chat and embedding name local-qwen share weights. [NOT RUN / BLOCKED] Second model, default model pair, cold timing, GPU and vLLM runtime. Registry download returned Forbidden. |
| 8 · Release | [NOT RUN / BLOCKED] Actual Codespaces private port 8000, supervisor restart, backup command, stop/resume and automatic startup. GitHub Actions Ubuntu, Windows, Docker and real-inference results pending. |

Observed browser and recovery output follows.

```text
Generation stopped.
Completed locally · first chunk 1435 ms · total 5001 ms The gate for AX-102 is **blue**. [1]
Studio browser checks passed
Completed export .free-cloud/export/final.zip
Completed restore .free-cloud/restored-final
{"status":"ready","engines":{"ollama":{"online":true,"models":1}},"authentication_enabled":true,"network_policy":"local engine origins; enforce egress at OS/network layer"}['AX-101.txt', 'AX-102.txt']
AX-102.txt The gate for AX-102 is blue. [1]
```

Three consecutive runs of `python scripts/free_cloud_benchmark.py studio-chat:latest --runs 3` used the loaded model. The first run overlapped Docker activity. These measurements do not establish performance on a Codespace.

```jsonl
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

## 2026-12-27 UTC · hardening/v80-studio-v1-acceptance-and-audit (worktree off origin/main 64a71d4)

Executed P0 acceptance + audit on a clean linked worktree created from freshly fetched `origin/main` (commit `64a71d4`, branch `hardening/v80-studio-v1-acceptance-and-audit`, tracking origin/main). Remote `development/studio-v1-rc` confirmed at `08770226a35737dc7210ae78a79042d532145f73` (not checked out, per instructions). All commands run in the worktree at `C:\Users\panen\Projects\offline-local-llm-wt`; Python 3.13.1, network available for PyPI/pip-audit only (no paid services, no cloud writes, $0).

| Gate | Command | Result | Evidence tag |
|---|---|---|---|
| Backend integration tests | `python -m pytest backend/tests/test_integration.py -v` | **8 passed** | `[VERIFIED-EXECUTION]` |
| Full backend suite | `python -m pytest backend/tests -q` (from repo root) | **64 passed** | `[VERIFIED-EXECUTION]` |
| Frontend lint | `npx eslint src` | exit 0, no findings | `[VERIFIED-EXECUTION]` |
| Frontend unit tests | `CI=true npm test` | **2 suites / 6 passed** | `[VERIFIED-EXECUTION]` |
| Frontend production build | `npm run build` | compiled successfully (49.61 kB JS, 3.74 kB CSS) | `[VERIFIED-EXECUTION]` |
| Dependency audit | `python -m pip_audit -r backend/requirements.txt` | **13 known vulnerabilities in 2 packages**, exit 1 | `[VERIFIED-EXECUTION]` |

pip-audit findings (no fix versions reported; recorded, not remediated by version bump):
- `chromadb 1.5.9`: PYSEC-2026-311, PYSEC-2026-3813, PYSEC-2026-3814, PYSEC-2026-3815
- `orjson 3.13.0`: PYSEC-2026-4403, PYSEC-2026-4404, PYSEC-2026-4405, PYSEC-2026-4406

These match the eight advisories previously carried as unconfirmed; they are now confirmed by a live `pip-audit` run. Because `Fix Versions` is empty for every entry, no direct version bump is available from the index; they remain tracked open findings rather than being silently suppressed.

Branch inspected: `development/studio-v1-rc` exists only on `origin` at `08770226a3` (per HANDOFF); not merged, not tagged, no force-push.

Backend `app.py` reviewed: local-only engine-origin enforcement, API-key HMAC comparison, cross-origin/cross-site denial, security headers (Cache-Control no-store, X-Content-Type-Options, X-Frame-Options DENY, Referrer-Policy, CSP), 10 MiB upload cap, document lifecycle with Chroma, citation grounding. No code defect found; no test fix required. Legacy `README.md` and `docs/API.md` left unchanged.
