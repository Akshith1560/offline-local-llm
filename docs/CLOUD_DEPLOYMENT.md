# Private cloud edition

All AI inference, document parsing, embedding and vector storage run on a privately managed Linux VM. A browser connects over an authenticated tunnel. This is not an air gap or a hosted multi-tenant product.

## Provisioning

Recommended: Google Compute Engine G2 (e.g. g2-standard-4, NVIDIA L4 24 GB), subject to region, quota, account eligibility and budget. CPU-only VM is possible but slower. Start with 100 GB persistent disk; keep Docker volumes on persistent storage. Billing alerts are not hard caps. Stop the VM when idle; disk and other resources can still incur charges.

Use a dedicated VPC, least-privilege IAM and OS Login/IAP TCP forwarding. Allow inbound SSH only from the official IAP range; do not open ports 8000 or 11434 to the internet. Arrange controlled provisioning egress for package/image/model downloads (e.g. approved Cloud NAT). No real confidential data until organizational approval. Install Docker Engine, Compose plugin and for GPU mode compatible NVIDIA drivers and NVIDIA Container Toolkit; verify nvidia-smi. Cloud Shell is a management terminal, not GPU inference host.

Official docs:
- https://docs.cloud.google.com/compute/docs/gpus/create-gpu-vm-g-series
- https://docs.cloud.google.com/iap/docs/using-tcp-forwarding
- https://cloud.google.com/products/compute/pricing

## Deploy on VM

    git clone -b development/private-cloud https://github.com/Akshith1560/offline-local-llm.git
    cd offline-local-llm
    bash scripts/cloud_prepare.sh
    bash scripts/cloud_start.sh gpu

Use cpu instead of gpu for CPU-only. Preparation downloads images, dependencies and model weights in a temporary staging container with no published ports. Runtime uses an internal Compose network, loopback-only backend port, no Ollama public port, and never pulls images on start. Verify and enforce egress at VM/VPC level too. Pin approved image digests and dependencies before production.

The generated .cloud.env holds a private API key; do not share or commit it. Enter it in the UI after connecting. No individual accounts or tenant isolation.

## Private access

With authorized Google Cloud CLI and IAP permissions, on your client:

    gcloud compute ssh VM_NAME --zone=ZONE --tunnel-through-iap -- -N -L 8000:127.0.0.1:8000

Open http://127.0.0.1:8000 on that client. No local AI installation required.

Browser-only development alternative: Cloud Shell can create an IAP SSH tunnel and its authenticated Web Preview can proxy a forwarded port. Not live-tested. Set CLOUD_ORIGIN to exact HTTPS preview origin (no wildcard) in .cloud.env, rerun cloud_start.sh. In Cloud Shell use the SSH command above and Web Preview port 8000 if unused. Proxy behavior and headers may require additional configuration; do not disable host/origin checks. Close preview/tunnel when finished. An always-on browser URL with identity-aware HTTPS reverse proxy requires separate infrastructure and validation.

## Test directly on VM

    docker compose --env-file .cloud.env -p private-ai-cloud -f docker/docker-compose.yml -f docker/compose.cloud.yml exec -T backend python scripts/smoke_test.py --documents
    docker compose --env-file .cloud.env -p private-ai-cloud -f docker/docker-compose.yml -f docker/compose.cloud.yml exec -T ollama ollama ps
    nvidia-smi

Verify UI through tunnel, document persistence, unauthenticated requests return 401, GPU use and absence of unexpected external traffic. Use synthetic data. API keys and Chroma data are not application-level encrypted; enable cloud disk encryption and access controls and evaluate requirements. Actual VM runtime, GPU and isolation are unverified.

Stop containers without deleting volumes:

    docker compose --env-file .cloud.env -p private-ai-cloud -f docker/docker-compose.yml -f docker/compose.cloud.yml stop

Then stop VM using cloud console. Do not use down -v unless intentionally deleting stored data. Scripts do not create cloud infrastructure.
