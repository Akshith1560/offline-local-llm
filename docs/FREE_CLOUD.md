# Free cloud development edition (GitHub Codespaces)

This profile is a CPU-only development sandbox, not an always-on hosting service or an air-gapped environment. All inference and document indexing occur inside the Codespace. Browser port 8000 must remain Private. Never forward Ollama port 11434 publicly. Use synthetic data only.

## Cost and eligibility gate

A personal GitHub Free plan includes 120 core-hours and 15 GB-month storage each month. A 2-core Codespace consumes 2 core-hours per active hour (up to 60 hours if all included compute is unused). Actual availability may be less because of prior usage and storage consumption. No payment method is needed for the included quota; if no valid payment method is on file usage is blocked at exhaustion. If payment is already configured, check that the Codespaces budget blocks paid usage before creating anything. Account eligibility and remaining quota are not verified by the repository. Do not create a larger machine or enable paid spending. See https://docs.github.com/en/billing/concepts/product-billing/github-codespaces and https://github.com/settings/billing.

## Start from browser

1. Open this branch in GitHub and select Code > Codespaces > New codespace. Explicitly select the 2-core machine and confirm the cost/usage details.
2. In the browser terminal install Ollama according to https://ollama.com/download/linux. Review any installer before executing it. If the installer starts Ollama automatically, stop that process using the official instructions before continuing.
3. Run `bash scripts/free_cloud_prepare.sh` once. The script downloads packages and the two small models into the remote workspace.
4. Run `bash scripts/free_cloud_start.sh`. Keep the terminal open.
5. In Ports verify 8000 is Private, then open its preview URL. Enter the API key from `.free-cloud/api-key` (read privately, never paste into chat or commits). Do not expose port 11434.
6. In a second terminal: `API_KEY="$(cat .free-cloud/api-key)" .venv/bin/python scripts/smoke_test.py --documents`.
7. Stop the application with Ctrl+C, then stop the Codespace at https://github.com/codespaces. Stopped storage still counts. Deleting a Codespace destroys uncommitted local data and the index; back up approved synthetic fixtures if needed. Never commit secrets, models or private documents.

Default qwen2.5:1.5b is intentionally small; output quality and CPU speed are limited. Browser preview proxy compatibility, real inference and storage usage are not yet verified. Codespaces allows public internet egress; local model mode and application endpoint controls are not equivalent to network isolation. This is development-only, not production security.
