# Installation Guide

## Prerequisites

- **OS**: Linux, macOS, or Windows (with WSL2)
- **Python**: 3.9 or higher
- **Node.js**: 16 or higher
- **RAM**: 8GB minimum (16GB+ recommended)
- **Disk Space**: 20GB+ free space
- **GPU** (optional): NVIDIA GPU for faster inference

## Option 1: Docker (Recommended)

### Step 1: Install Docker

```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install docker.io docker-compose

# macOS (using Homebrew)
brew install docker docker-compose

# Windows: Download Docker Desktop
# https://www.docker.com/products/docker-desktop
```

### Step 2: Clone Repository

```bash
git clone https://github.com/Akshith1560/offline-local-llm.git
cd offline-local-llm
```

### Step 3: Start Services

```bash
cd docker
docker-compose up -d
```

Access the application at: `http://localhost:3000`

## Option 2: Manual Installation

### Step 1: Clone Repository

```bash
git clone https://github.com/Akshith1560/offline-local-llm.git
cd offline-local-llm
```

### Step 2: Install Ollama

```bash
# Download from https://ollama.ai
# Or install via script:
curl https://ollama.ai/install.sh | sh

# Start Ollama
ollama serve

# In another terminal, pull a model
ollama pull llama2
ollama pull mistral  # Optional
```

### Step 3: Setup Backend

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate venv
source venv/bin/activate  # Linux/macOS
# or
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp ../.env.example .env

# Start backend
python app.py
```

Backend runs at: `http://localhost:8000`

### Step 4: Setup Frontend

```bash
# In a new terminal
cd frontend

# Install dependencies
npm install

# Start development server
npm start
```

Frontend runs at: `http://localhost:3000`

## Step 5: Verify Installation

### Check Health Endpoint

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "message": "All systems operational",
  "llm_framework": "ollama",
  "current_model": "llama2"
}
```

### Test Chat Endpoint

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello, what is your name?"}'
```

## Configuration

Edit `.env` file to customize:

```env
# LLM Settings
LLM_FRAMEWORK=ollama  # or vllm, or both
OLLAMA_MODEL=llama2   # or mistral, neural-chat, etc.

# API Settings
MAX_TOKENS=2048
TEMPERATURE=0.7

# Vector Database
VECTOR_DB_PATH=./chroma_data
```

## Hardware Recommendations

### Minimum Setup
- CPU: Intel i5/AMD Ryzen 5 or better
- RAM: 8GB DDR4
- Storage: 20GB SSD
- Inference: ~100ms per token

### Recommended Setup
- CPU: Intel i7/AMD Ryzen 7 or better
- RAM: 16GB+ DDR4
- Storage: 50GB+ SSD
- GPU: NVIDIA RTX 3060+ (optional)
- Inference: ~50ms per token

### High-Performance Setup
- CPU: Intel Xeon/AMD Epyc
- RAM: 32GB+ DDR4
- Storage: 100GB+ NVMe SSD
- GPU: NVIDIA A100/RTX A6000
- Inference: ~10-20ms per token

## Troubleshooting

### Ollama Connection Issues

```bash
# Check if Ollama is running
curl http://localhost:11434

# Restart Ollama
sudo systemctl restart ollama  # Linux
brew services restart ollama   # macOS
```

### Port Already in Use

```bash
# Change port in .env
PORT=8001  # Backend

# Or kill existing process
lsof -i :8000
kill -9 <PID>
```

### GPU Not Detected

```bash
# Check NVIDIA GPU
nvidia-smi

# Install CUDA toolkit if needed
cuda_latest_download_url="https://developer.nvidia.com/cuda-downloads"
```

## Next Steps

1. Check [USAGE.md](USAGE.md) for how to use the system
2. Review [API.md](API.md) for API endpoints
3. See [ARCHITECTURE.md](ARCHITECTURE.md) for system design
