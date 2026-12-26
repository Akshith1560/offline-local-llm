# Private AI Platform — development milestone 1

This branch introduces a same-origin, no-CDN browser workspace served by FastAPI. It replaces the active entry point; the older React manifest and Python handler modules are retained as historical scaffolding, not the active runtime. React/TypeScript and refined optical effects are a later migration. The existing main branch is not changed.

## Native Windows development

Use Python 3.11 and install Ollama from its official distribution. On a connected preparation machine, obtain the dependencies and approved local models (example: llama3.2 and nomic-embed-text); follow your organization's licensing and integrity review. Native Ollama must have cloud features disabled (OLLAMA_NO_CLOUD=1, restart the service) and outbound internet blocked for offline operation. Local model files must already exist before use. The UI and API never pull models.

From the repository root, in PowerShell:
    py -3.11 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
    .\.venv\Scripts\python.exe backend/app.py

Open http://127.0.0.1:8000. For offline installation, prepare a compatible wheelhouse and install with --no-index --find-links; transfer verified model assets using an approved process. Set environment variables in the shell before launching. No automatic .env loading in the native runtime. Choose local model per request, not via mutable global selection. The vLLM option expects an already-running local OpenAI-compatible HTTP server with a preinstalled model; set LLM_FRAMEWORK=both or vllm and VLLM_HOST. Document embeddings still use Ollama. Native vLLM usually requires a compatible Linux/WSL environment. GPU support is not validated.

## Containers

From root: docker compose -f docker/docker-compose.yml build
Provision the Ollama model volume with previously verified local model data before starting the isolated stack. Build and obtain all images on a connected preparation machine, export/import the images on the target host, then start with:
    docker compose -f docker/docker-compose.yml up -d --no-build --pull never
The private internal network intentionally prevents normal external connectivity. Verify host access and egress on the actual Docker implementation. No separate frontend container is required. GPU acceleration is not enabled by default. Pin image digests and dependency lockfiles after validation.

## Security boundaries

Loopback binding by default; Compose publishes only loopback, does not publish Ollama. Optional single shared API key (X-API-Key), not user accounts or RBAC. Do not expose to LAN or the internet until authentication, TLS, authorization, quotas, and audit controls are implemented. No promises of air-gap or secure deletion: OS/network controls, full-disk encryption, backups, and packet-capture validation are needed. Local Chroma text is plaintext. Deletion removes live index records, not historical disk blocks or backups. The old index is not migrated; re-index approved documents into private_data. Treat extracted text as untrusted and keep ingestion limited to trusted files; parser isolation and decompression limits are future hardening. Document citations identify retrieved chunks, not guaranteed verified facts.

## Acceptance checks

- Start with local models preinstalled; inspect /health and model listing.
- Test text generation, streaming, document upload, citation display, restart persistence and deletion.
- Repeat with internet blocked; monitor for egress, including the model engine.
- Set a strong random API_KEY and test rejection of unauthorized API calls.
- Test a real GPU on target hardware and record response latency, memory and throughput.
- Unit tests and CI configuration are included; successful real model inference, container build and air-gap tests are not claimed until executed.

## Next milestones

Conversation history with explicit storage consent, individual users and RBAC, encryption, safe document parsing, richer source verification, benchmarks, multilingual evaluation, offline speech and vision, React/TypeScript workspace, and controlled human-approved automation. No autonomous external actions or shell execution in this milestone.

## Milestone 2

See [Windows testing guide](TESTING_WINDOWS.md). Added bounded conversational context, opt-in plaintext browser history, stream completion validation, cancellation control, measured response timing, trusted-host checks, integration tests with simulated engines and real persistent Chroma, Windows CI and Docker backend build/test jobs. Optional NVIDIA Compose override is unverified on target hardware. No per-user accounts or enterprise security yet.
