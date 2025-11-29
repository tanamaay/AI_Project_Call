# Quick Start Guide - How to See Output

## Method 1: Interactive API Documentation (Easiest)

1. **Open your web browser**
2. **Navigate to**: `http://localhost:8000/docs`
3. **You'll see a Swagger UI** with all available endpoints
4. **Click "Try it out"** on any endpoint
5. **Fill in the parameters** and click "Execute"
6. **See the response** directly in the browser

## Method 2: Using the Test Script

1. **Install requests library** (if not already installed):
   ```bash
   pip install requests
   ```

2. **Run the test script**:
   ```bash
   python test_api.py
   ```

3. **Or test individual endpoints**:
   ```python
   python -c "import requests; print(requests.get('http://localhost:8000/healthz').json())"
   ```

## Method 3: Using curl (Command Line)

### Windows PowerShell:
```powershell
# Health check
Invoke-RestMethod -Uri http://localhost:8000/healthz

# Metrics
Invoke-RestMethod -Uri http://localhost:8000/metrics

# Upload a PDF (replace path)
$file = Get-Item "C:\path\to\contract.pdf"
Invoke-RestMethod -Uri http://localhost:8000/ingest -Method Post -InFile $file.FullName -ContentType "multipart/form-data"
```

### Linux/Mac/Git Bash:
```bash
# Health check
curl http://localhost:8000/healthz

# Metrics
curl http://localhost:8000/metrics

# Upload PDF
curl -X POST http://localhost:8000/ingest \
  -F "files=@/path/to/contract.pdf"
```

## Method 4: Using Postman or Insomnia

1. **Import the OpenAPI schema**: `http://localhost:8000/openapi.json`
2. **Create requests** for each endpoint
3. **Send requests** and view responses

## Example Workflow

### Step 1: Upload a PDF
```bash
# Using curl
curl -X POST http://localhost:8000/ingest \
  -F "files=@contract1.pdf" \
  -F "files=@contract2.pdf"
```

**Expected Output:**
```json
{
  "document_ids": ["uuid-1", "uuid-2"],
  "message": "Successfully ingested 2 document(s)"
}
```

### Step 2: Extract Fields
```bash
curl -X POST http://localhost:8000/extract \
  -H "Content-Type: application/json" \
  -d '{"document_id": "uuid-1"}'
```

**Expected Output:**
```json
{
  "document_id": "uuid-1",
  "parties": [{"name": "Company A", "role": "Client"}],
  "effective_date": "2024-01-01",
  "term": "12 months",
  ...
}
```

### Step 3: Ask Questions
```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the liability cap?", "document_ids": ["uuid-1"]}'
```

**Expected Output:**
```json
{
  "answer": "The liability cap is $100,000 USD...",
  "citations": [
    {
      "document_id": "uuid-1",
      "page": 5,
      "text_snippet": "...liability shall not exceed $100,000..."
    }
  ]
}
```

### Step 4: Audit Document
```bash
curl -X POST http://localhost:8000/audit \
  -H "Content-Type: application/json" \
  -d '{"document_id": "uuid-1"}'
```

**Expected Output:**
```json
{
  "document_id": "uuid-1",
  "findings": [
    {
      "severity": "high",
      "category": "auto_renewal",
      "description": "Auto-renewal with less than 30 days notice",
      "evidence": "..."
    }
  ],
  "risk_score": 0.8
}
```

## Viewing Streaming Responses

For the streaming endpoint (`/ask/stream`), you can use:

```bash
# Using curl
curl "http://localhost:8000/ask/stream?question=What%20is%20the%20termination%20period?&document_ids=uuid-1"
```

Or in Python:
```python
import requests

response = requests.get(
    "http://localhost:8000/ask/stream",
    params={"question": "What is the termination period?", "document_ids": "uuid-1"},
    stream=True
)

for line in response.iter_lines():
    if line:
        print(line.decode('utf-8'))
```

## Troubleshooting

- **Can't connect?** Make sure Docker container is running: `docker-compose ps`
- **Check logs**: `docker-compose logs api`
- **Restart container**: `docker-compose restart api`


