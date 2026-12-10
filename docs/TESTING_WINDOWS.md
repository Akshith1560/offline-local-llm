# Windows verification guide

Use a non-sensitive test profile and approved models only. Start in the repository root. Install Git, Python 3.11 and Ollama; prepare model and Python packages while connected. For offline runtime disable cloud in the Ollama process and restart Ollama (OLLAMA_NO_CLOUD=1); verify the setting is effective for your installed version. Disconnect internet before testing.

    git switch development/private-ai-platform
    git pull --ff-only
    py -3.11 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
    .\.venv\Scripts\python.exe -m pytest backend/tests -q
    ollama list

Start the backend in its own PowerShell window:
    $env:HOST="127.0.0.1"
    $env:OLLAMA_MODEL="llama3.2"
    $env:EMBEDDING_MODEL="nomic-embed-text"
    .\.venv\Scripts\python.exe backend/app.py

Open http://127.0.0.1:8000. In another PowerShell:
    .\.venv\Scripts\python.exe scripts/smoke_test.py --documents

The script exercises real streaming, measured latency, actual model-grounded document retrieval and deletion. Use an isolated test index, not confidential data. For vLLM, configure a local server with a preinstalled chat model and use --engine vllm. Ollama remains required for document embeddings.

Manual tests: upload a text PDF, DOCX, Markdown and TXT. Ask about a unique fact; verify the retrieved sources. Restart backend and verify a document you intentionally retained persists; delete and check it no longer appears. Test Stop, Clear chat, follow-up context, and optional saved browser chat. Browser saved chat is plaintext; clear it and disable memory. Test narrow and wide layouts and light/dark OS settings.

GPU: run nvidia-smi, then generate a response and run ollama ps in another terminal; inspect processor column and GPU VRAM usage. CPU fallback is valid but not GPU verification. Optional Docker GPU override:
    docker compose -f docker/docker-compose.yml -f docker/compose.gpu.yml up -d --no-build --pull never
Requires Docker Desktop with compatible WSL2/NVIDIA GPU support, prebuilt images and provisioned model volume. Do not use Docker and native backend simultaneously on port 8000.

Security test: stop backend, set a randomly generated local API key in both backend and smoke-test shells, start backend again and verify /api/models without X-API-Key returns 401. Enter key in UI. Test host rejection with an invalid Host header. API key is single-user/shared; no LAN use until TLS/RBAC and authorization are built.

Offline test: preinstall everything, exit cloud-enabled apps, disable Wi-Fi and disconnect Ethernet (or test an isolated lab network). Reopen the browser and rerun smoke test. Verify no external connections using Resource Monitor or packet capture on the relevant interfaces; successful responses alone do not demonstrate no egress. Reconnect after testing. Use synthetic files and redact secrets from diagnostics.

CI has simulated model responses and a real Chroma index; it does not prove actual GPU inference or an air gap. Docker CI builds and tests the backend image, not real model inference. Record the exact commit, OS, model, GPU, latency, failures and evidence.
