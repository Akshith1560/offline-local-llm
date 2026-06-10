# Usage Guide

## Web Interface

### Accessing the Application

1. Open your browser
2. Navigate to `http://localhost:3000`
3. You should see the chat interface

### Chat Interface

#### Basic Chat
1. Type your message in the text input field
2. Click "Send" or press Enter
3. Wait for the AI response

#### Using Document Context
1. Upload documents first (see Document Management below)
2. Enable "Use Documents" toggle
3. Set number of relevant documents to retrieve (1-10)
4. Send your message
5. AI will use document context for answering

#### Model Selection
1. Click "Model Selection"
2. Choose from available models
3. Click "Switch"
4. Confirmation message will appear

#### Settings
1. Open Settings panel
2. Adjust parameters:
   - **Max Tokens**: Maximum response length (256-8192)
   - **Temperature**: Response creativity (0.0-2.0)
     - Low: More deterministic
     - High: More creative
   - **Top P**: Nucleus sampling (0.0-1.0)
3. Click "Save"

### Document Management

#### Upload Document
1. Click "Upload Document" button
2. Select a file (PDF, TXT, DOCX, MD)
3. File is automatically processed
4. Confirmation message shows document ID

#### View Uploaded Documents
1. Click "My Documents"
2. See all uploaded documents
3. View metadata: filename, chunks, upload date

#### Delete Document
1. In "My Documents"
2. Click "Delete" next to a document
3. Confirm deletion
4. Document removed from knowledge base

## REST API

### Authentication (Optional)

If API key is enabled in `.env`:

```bash
APT_KEY_ENABLED=true
API_KEY=your-secret-key
```

Include in requests:
```bash
-H "Authorization: Bearer your-secret-key"
```

### Chat Endpoint

#### Request
```bash
POST /api/chat
Content-Type: application/json

{
  "message": "What is artificial intelligence?",
  "use_documents": true,
  "num_documents": 3,
  "max_tokens": 2048,
  "temperature": 0.7,
  "top_p": 0.95
}
```

#### Response
```json
{
  "message": "What is artificial intelligence?",
  "response": "Artificial intelligence (AI) is the simulation of human intelligence...",
  "model": "llama2",
  "context_used": true,
  "timestamp": "2024-01-10T10:30:00"
}
```

### Chat Streaming Endpoint

```bash
POST /api/chat/stream
Content-Type: application/json

{
  "message": "Tell me a story",
  "max_tokens": 2048,
  "temperature": 0.8
}
```

Response is streamed as text chunks.

### Document Upload

```bash
POST /api/documents/upload
Content-Type: multipart/form-data

-F "file=@document.pdf"
```

Response:
```json
{
  "success": true,
  "message": "Document processed successfully",
  "document_id": "abc123def456"
}
```

### List Documents

```bash
GET /api/documents
```

Response:
```json
{
  "documents": [
    {
      "id": "abc123def456",
      "filename": "research.pdf",
      "chunk_count": 15,
      "upload_date": "2024-01-10T10:00:00"
    }
  ]
}
```

### Delete Document

```bash
DELETE /api/documents/{document_id}
```

### List Models

```bash
GET /api/models
```

Response:
```json
{
  "models": ["llama2", "mistral", "neural-chat"],
  "current_model": "llama2"
}
```

### Switch Model

```bash
POST /api/models/switch
?model_name=mistral
```

### Health Check

```bash
GET /health
```

Response:
```json
{
  "status": "healthy",
  "message": "All systems operational",
  "llm_framework": "ollama",
  "current_model": "llama2",
  "llm_service": {
    "status": "online",
    "endpoint": "http://localhost:11434"
  },
  "vector_db": {
    "status": "online",
    "document_count": 5
  }
}
```

## Python Client Example

```python
import requests
import json

class LLMClient:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
    
    def chat(self, message, use_documents=False):
        response = requests.post(
            f"{self.base_url}/api/chat",
            json={
                "message": message,
                "use_documents": use_documents,
                "max_tokens": 2048,
                "temperature": 0.7
            }
        )
        return response.json()
    
    def upload_document(self, file_path):
        with open(file_path, 'rb') as f:
            files = {'file': f}
            response = requests.post(
                f"{self.base_url}/api/documents/upload",
                files=files
            )
        return response.json()
    
    def list_models(self):
        response = requests.get(f"{self.base_url}/api/models")
        return response.json()

# Usage
client = LLMClient()

# Simple chat
response = client.chat("Hello, how are you?")
print(response['response'])

# Chat with documents
response = client.chat("What does the document say?", use_documents=True)
print(response['response'])

# Upload document
upload_response = client.upload_document("document.pdf")
print(upload_response)

# List models
models = client.list_models()
print(models)
```

## Best Practices

### Query Optimization
- Ask specific questions for better answers
- Use context from documents
- Keep queries concise
- Use proper grammar and punctuation

### Document Management
- Upload relevant documents only
- Use consistent file formats
- Organize by topic/department
- Delete outdated documents

### Performance
- Adjust max_tokens based on needs
- Use lower temperature for factual Q&A
- Use higher temperature for creative tasks
- Monitor response times

### Privacy
- All data stays local
- No internet required
- No cloud processing
- Secure on your premises
