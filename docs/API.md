# API Documentation

## Base URL

```
http://localhost:8000
```

## Authentication

Optional API key authentication (if enabled in `.env`):

```
Authorization: Bearer {API_KEY}
```

## Response Format

All responses are in JSON format.

### Success Response
```json
{
  "status": "success",
  "data": {}
}
```

### Error Response
```json
{
  "detail": "Error message",
  "status_code": 400
}
```

## Endpoints

### Health Check

**GET** `/health`

Check system health and status.

**Response:**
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

### Chat

**POST** `/api/chat`

Send a message to the LLM.

**Request Body:**
```json
{
  "message": "What is machine learning?",
  "use_documents": true,
  "num_documents": 3,
  "max_tokens": 2048,
  "temperature": 0.7,
  "top_p": 0.95
}
```

**Parameters:**
- `message` (string, required): User query
- `use_documents` (boolean, optional): Use document context (default: false)
- `num_documents` (integer, optional): Number of documents to retrieve (1-10, default: 3)
- `max_tokens` (integer, optional): Max response length (default: 2048)
- `temperature` (float, optional): Response creativity (0.0-2.0, default: 0.7)
- `top_p` (float, optional): Nucleus sampling (0.0-1.0, default: 0.95)

**Response:**
```json
{
  "message": "What is machine learning?",
  "response": "Machine learning is a subset of artificial intelligence...",
  "model": "llama2",
  "context_used": true,
  "timestamp": "2024-01-10T10:30:00Z"
}
```

### Chat Streaming

**POST** `/api/chat/stream`

Stream responses in real-time.

**Request Body:** Same as `/api/chat`

**Response:** Server-Sent Events (SSE) stream

```
data: "Machine"
data: " learning"
data: " is"
...
```

### Upload Document

**POST** `/api/documents/upload`

Upload and process a document.

**Request:** multipart/form-data
- `file`: Document file (PDF, TXT, DOCX, MD)

**Response:**
```json
{
  "success": true,
  "message": "Document processed successfully",
  "document_id": "abc123def456",
  "chunk_count": 15
}
```

### List Documents

**GET** `/api/documents`

List all uploaded documents.

**Response:**
```json
{
  "documents": [
    {
      "id": "abc123def456",
      "filename": "research.pdf",
      "upload_date": "2024-01-10T10:00:00Z",
      "chunk_count": 15,
      "file_size": 2048000
    }
  ]
}
```

### Delete Document

**DELETE** `/api/documents/{document_id}`

Delete a document from the knowledge base.

**Response:**
```json
{
  "success": true,
  "message": "Document deleted"
}
```

### List Models

**GET** `/api/models`

List available models.

**Response:**
```json
{
  "models": ["llama2", "mistral", "neural-chat"],
  "current_model": "llama2"
}
```

### Switch Model

**POST** `/api/models/switch`

**Query Parameters:**
- `model_name` (string, required): Name of model to switch to

**Response:**
```json
{
  "success": true,
  "message": "Switched to mistral"
}
```

## Error Codes

| Code | Message | Solution |
|------|---------|----------|
| 400 | Bad Request | Check request format and parameters |
| 404 | Not Found | Resource doesn't exist |
| 500 | Internal Server Error | Check logs and LLM connection |
| 503 | Service Unavailable | LLM service is offline |

## Rate Limiting

Current limits (per minute):
- Chat: 60 requests
- Upload: 10 requests
- Other endpoints: 100 requests

## Example Requests

### Using cURL

```bash
# Simple chat
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hello, what can you do?"
  }'

# Chat with documents
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What does my document contain?",
    "use_documents": true,
    "num_documents": 5
  }'

# Upload document
curl -X POST http://localhost:8000/api/documents/upload \
  -F "file=@document.pdf"

# List models
curl http://localhost:8000/api/models

# Switch model
curl -X POST "http://localhost:8000/api/models/switch?model_name=mistral"
```

### Using Python Requests

```python
import requests

# Chat
response = requests.post(
    'http://localhost:8000/api/chat',
    json={
        'message': 'What is AI?',
        'use_documents': True
    }
)
print(response.json())

# Upload document
with open('document.pdf', 'rb') as f:
    files = {'file': f}
    response = requests.post(
        'http://localhost:8000/api/documents/upload',
        files=files
    )
print(response.json())
```

### Using JavaScript/Node.js

```javascript
// Chat
const response = await fetch('http://localhost:8000/api/chat', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({
    message: 'What is AI?',
    use_documents: true
  })
});
const data = await response.json();
console.log(data);

// Upload document
const formData = new FormData();
formData.append('file', fileInput.files[0]);
const uploadResponse = await fetch(
  'http://localhost:8000/api/documents/upload',
  {
    method: 'POST',
    body: formData
  }
);
const uploadData = await uploadResponse.json();
console.log(uploadData);
```
