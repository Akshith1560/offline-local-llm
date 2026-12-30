# Private AI Studio on Codespaces

Use the development/studio-v1-rc branch and keep port 8000 Private. Open the forwarded URL while signed into GitHub. Get the access key privately from .free-cloud/api-key and choose Connect. The app does not save the key.

Quick, Balanced and Detailed cap generation at 160, 512 and 1024 tokens. The selector lists installed chat models. Ollama keeps a used model warm for 15 minutes when memory permits. Document answers have expandable excerpts.

New chat keeps previous conversations in the current tab. Browser saving is off by default and unencrypted when enabled. Up to 25 conversations with 60 messages each are saved, with 4096 characters per assistant reply. Up to 12 recent messages are sent for context. Clear chat removes the selected chat. Turning off storage clears the saved browser copy, while current tab history lasts until reload.

## Operations

The Codespace can sleep. The supervisor runs only while the machine is awake. Startup runs bash scripts/free_cloud_launch.sh and uses .free-cloud/launch.lock to avoid duplicate instances. Check .free-cloud/runtime.log for failures. After five rapid failures, fix the cause and repeat the launch command. The supervisor checks both endpoints and retries after sustained unavailability.

Run .venv/bin/python scripts/free_cloud_backup.py while the supervised service is running and idle. It briefly stops the service, takes a copy of the vector index, restores to a temporary folder, checks file hashes and SQLite integrity and starts the service again. The original index is never replaced. Snapshots in .free-cloud/backups are private, unencrypted, and use Codespace storage. They exclude the API key, models and browser history. They do not survive Codespace deletion. Review storage before taking more snapshots.

## Managed hosting

The public React preview disables chat unless a backend is explicitly selected at build time. Set `REACT_APP_SAME_ORIGIN_API=true` only behind a same-origin proxy, or configure `REACT_APP_API_URL` for a compatible API. Never embed the private key in a client build. Use the private studio for keyed access.

Render deployments require `CLOUD_MODE=1` and a random `API_KEY` of at least 32 characters stored as a service secret. When no custom `CLOUD_ORIGIN` is provided, the authenticated server accepts only its assigned Render hostname and loopback. An explicit HTTPS origin takes precedence. Verify `/health` and model readiness separately. A successful HTTP response alone does not establish inference availability. A hosted web container does not automatically include Ollama or vLLM.
