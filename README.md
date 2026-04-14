# Stock Agent AWS

AI agent that answers real-time and historical stock queries using Amazon Bedrock, LangGraph, and RAG over Amazon financial reports. Deployed on AWS ECS Fargate with a FastAPI + Gradio interface.

## Why CDK instead of Terraform

AWS CDK (TypeScript) was chosen because it is simpler and more productive for pure-AWS stacks: native constructs for Cognito, ECS Fargate, and ALB handle all wiring automatically, TypeScript gives compile-time safety, and the output is CloudFormation — the same engine Terraform calls under the hood. No extra abstraction layer needed.

## Architecture

```
User → ALB → ECS Fargate (FastAPI + Gradio)
                 ├── LangGraph ReAct agent
                 │     ├── retrieve_realtime_stock_price  (yfinance)
                 │     ├── retrieve_historical_stock_price (yfinance)
                 │     └── search_financial_documents     (FAISS + Bedrock Titan)
                 └── Bedrock Claude (LLM)

Auth:  AWS Cognito → JWT Bearer token
Obs:   Langfuse Cloud (free tier)
Infra: AWS CDK (TypeScript) → CloudFormation
```

## Prerequisites

| Tool | Notes |
|---|---|
| Python 3.12+ | |
| Node.js 18+ | for CDK |
| AWS CLI | `aws configure` |
| Docker (running) | required to build and push images to ECR |
| Bedrock model access | `claude-sonnet-4-x` + `amazon.titan-embed-text-v2:0` in `us-east-1` |

## Live demo (dev environment)

| | URL |
|---|---|
| Chat UI | http://stock-agent-dev-3208-alb-492104229.us-east-1.elb.amazonaws.com/ui/ |
| REST API docs | http://stock-agent-dev-3208-alb-492104229.us-east-1.elb.amazonaws.com/docs |
| Health | http://stock-agent-dev-3208-alb-492104229.us-east-1.elb.amazonaws.com/health |

**Test credentials**

| Field | Value |
|---|---|
| Username | `Usertest123` |
| Password | `Usertest123` |

Use these in the Chat UI login or in the `/auth/token` endpoint in the REST API docs.

## Run locally

```bash
# 1. Python environment
python -m venv venv
source venv/bin/activate          # macOS/Linux
.\venv\Scripts\Activate.ps1       # Windows

pip install -r requirements.txt

# 2. Build the RAG knowledge base (one-time, ~5-15 min)
python utils/setup_rag.py

# 3. Start the server
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

| URL | |
|---|---|
| http://localhost:8000/ui/ | Chat UI |
| http://localhost:8000/docs | Swagger / REST API |
| http://localhost:8000/health | Health check |

## Deploy to AWS

> **Docker must be running** before executing the deploy script — it builds and pushes the container image to ECR.

```powershell
# 1. Copy and fill in your .env
cp .env.example .env
# Set: LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, AWS_REGION, BEDROCK_MODEL_ID

# 2. Run the automated deploy script from the cdk/ folder
cd cdk
.\deploy.ps1
```

`deploy.ps1` handles everything in order:
1. Compile TypeScript CDK
2. CDK bootstrap (first time only)
3. CDK deploy — creates VPC, ECS, ALB, Cognito, ECR, S3, Secrets
4. Update Langfuse secret in Secrets Manager
5. Build and push Docker image to ECR
6. Scale ECS service to 1 and wait for healthy

At the end it prints the live URLs.

## Get a JWT token (REST API)

Use the `/auth/token` endpoint directly in the Swagger UI, or via curl:

```bash
API_URL=http://stock-agent-dev-3208-alb-492104229.us-east-1.elb.amazonaws.com

TOKEN=$(curl -s -X POST $API_URL/auth/token \
  -H "Content-Type: application/json" \
  -d '{"username":"Usertest123","password":"Usertest123"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# Streaming query
curl -N -X POST $API_URL/agent/query/stream \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the stock price for Amazon right now?"}'

# Non-streaming query
curl -X POST $API_URL/agent/query \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "What were Amazon Q3 2025 earnings?"}'
```

## Project structure

```
stock-agent-aws/
├── api/
│   ├── main.py              # FastAPI app + Gradio mount
│   ├── gradio_app.py        # Chat UI (/ui)
│   ├── pages.py             # /langfuse  /screenshots pages
│   ├── routes/
│   │   ├── auth.py          # POST /auth/token  (Cognito login)
│   │   └── agent.py         # POST /agent/query  /agent/query/stream
│   └── schemas/             # Pydantic request/response models
├── agent/
│   ├── graph.py             # LangGraph ReAct agent
│   ├── llm.py               # Bedrock Claude
│   ├── config.py            # Settings (env vars)
│   ├── observability.py     # Langfuse tracing
│   ├── tools/
│   │   ├── finance.py       # yfinance tools
│   │   └── rag_tools.py     # document search
│   └── rag/
│       ├── document_processor.py
│       ├── embeddings.py    # Bedrock Titan Embeddings
│       └── retriever.py     # FAISS vector store
├── auth/
│   ├── cognito.py           # JWT verification (JWKS)
│   └── middleware.py        # FastAPI Depends(get_current_user)
├── cdk/                     # AWS CDK infrastructure
│   ├── deploy.ps1           # One-command deploy script
│   └── lib/
│       ├── stock-agent-stack.ts
│       └── modules/         # Cognito, ECS, ECR, S3, IAM, Monitoring
├── tests/                   # All test files
├── utils/
│   ├── setup_rag.py         # Build FAISS vector store
│   └── list_bedrock_models.py
├── data/
│   ├── documents/           # Amazon PDFs
│   └── vector_store/        # FAISS index
├── Dockerfile
└── requirements.txt
```

## Tests

```bash
# Finance tools only (no AWS needed)
python tests/test_finance_tools.py

# Full agent + RAG (requires Bedrock access and built vector store)
python tests/test_agent.py
python tests/test_rag.py
```
