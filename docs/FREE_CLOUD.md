# Free cloud development edition (GitHub Codespaces)

This profile is a CPU-only development sandbox, not an always-on hosting service or an air-gapped environment. All inference and document indexing occur inside the Codespace. Browser port 8000 must remain Private. Never forward Ollama port 11434 publicly. Use synthetic data only.

## Cost and eligibility gate

A personal GitHub Free plan includes 120 core-hours and 15 GB-month storage each month. A 2-core Codespace consumes 2 core-hours per active hour (up to 60 hours if all included compute is unused). Actual availability may be less because of prior usage and storage consumption. No payment method is needed for the included quota; if no valid payment method is on file usage is blocked at exhaustion. If payment is already configured, check that the Codespaces budget blocks paid usage before creating anything. Account eligibility and remaining quota are not verified by the repository. Do not create a larger machine or enable paid spending. See https://docs.github.com/en/billing/concepts/product-billing/github-codespaces and https://github.com/settings/billing.

## Start from browser

1. Check personal billing quota and block paid overages. Open this branch, choose Code > Codespaces > New codespace, and select the 2-core machine. Creation consumes included quota.
2. The dev container automatically runs the official Ollama installer if needed, installs Python packages, downloads the two models and runs tests. This needs internet inside the cloud environment and executes the official, unpinned installer; review the setup scripts before creation. If the installer launches an Ollama service, preparation fails safely; stop the conflicting service and retry.
3. The post-start hook launches the app after preparation. In Ports verify 8000 is Private, then open the preview. Enter the key from `.free-cloud/api-key` (read privately from your own cloud terminal; never share it).
4. If setup fails, inspect `.free-cloud/runtime.log` and creation logs. From the cloud terminal run `bash scripts/free_cloud_bootstrap.sh` then `bash scripts/free_cloud_launch.sh` after stopping any conflicting process. No local installation required.
5. Test real inference in the cloud terminal: `API_KEY="$(cat .free-cloud/api-key)" .venv/bin/python scripts/smoke_test.py --documents`.
6. Stop the Codespace at https://github.com/codespaces when finished. Stopped storage still counts; deleting the Codespace destroys uncommitted data. Never commit secrets, models or private documents.

Default qwen2.5:1.5b is intentionally small; output quality and CPU speed are limited. Browser preview proxy compatibility, real inference and storage usage are not yet verified. Codespaces allows public internet egress; local model mode and application endpoint controls are not equivalent to network isolation. This is development-only, not production security.
