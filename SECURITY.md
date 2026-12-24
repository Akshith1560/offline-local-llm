# Security Policy

## Supported Branches

| Branch | Security Support |
| --- | --- |
| `handoff/studio-v1-rc` / `main` (post-reconciliation) | Active |

## Reporting a Vulnerability

Please **do not** open public GitHub issues for security vulnerabilities, credential leaks, or offline-boundary bypasses.

Report vulnerabilities privately via GitHub Security Advisories (`Security` -> `Advisories` -> `Report a vulnerability`) on `Akshith1560/offline-local-llm`.

## Offline & Privacy Invariants

- **Strict Local-Only Inference**: Telemetry (`ANONYMIZED_TELEMETRY=False`), Hugging Face Hub (`HF_HUB_OFFLINE=1`), and Transformers (`TRANSFORMERS_OFFLINE=1`) are forced offline, and `httpx.AsyncClient` disables proxy env inheritance (`trust_env=False`).
- **Loopback Engine Guard**: `local_url()` restricts Ollama/vLLM targets strictly to local HTTP origins (`127.0.0.1`, `localhost`, `::1`, `ollama`, `vllm`).
- **Cloud-Mode Authentication**: `CLOUD_MODE=1` enforces a minimum 32-character `API_KEY` compared via `hmac.compare_digest`, exact `CLOUD_ORIGIN` matching, `TrustedHostMiddleware`, and `sec-fetch-site` CSRF checks.
