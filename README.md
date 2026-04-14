# Stock Agent AWS

AI agent that answers real-time and historical stock queries using Amazon Bedrock, LangGraph, and RAG over Amazon financial reports. Deployed on AWS ECS Fargate with a streaming FastAPI + Gradio interface.

## Why AWS CDK instead of Terraform

CDK (TypeScript) was chosen over Terraform because it ships with native AWS constructs for Cognito, ECS Fargate, and ALB that handle wiring automatically, has first-class IDE support with type-checking, and produces CloudFormation — the same engine Terraform's AWS provider calls under the hood. For a pure-AWS stack there is no practical benefit to the Terraform abstraction layer.

## Architecture

```
User → ALB → ECS Fargate (FastAPI + Gradio)
                 ├── LangGraph ReAct agent
                 │     ├── Tool: retrieve_realtime_stock_price  (yfinance)
                 │     ├── Tool: retrieve_historical_stock_price (yfinance)
                 │     └── Tool: search_financial_documents     (FAISS + Bedrock Titan)
                 └── Bedrock Claude (LLM)

Auth:  AWS Cognito User Pool → JWT Bearer token
Obs:   Langfuse Cloud (free tier)
Infra: AWS CDK (TypeScript) → CloudFormation
```

## Prerequisites

| Tool | Version |
|---|---|
| Python | 3.12+ |
| Node.js | 18+ |
| AWS CLI | configured (`aws configure`) |
| Docker | running |
| Bedrock model access | `claude-sonnet-4-x` + `amazon.titan-embed-text-v2:0` in `us-east-1` |

## 1 — Clone and configure

```bash
git clone <repo-url>
cd stock-agent-aws

cp .env.example .env
# Fill in:
#   LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY  → https://cloud.langfuse.com (free)
#   AWS_ACCOUNT_ID                             → aws sts get-caller-identity --query Account --output text
#   BEDROCK_MODEL_ID                           → leave default or use your inference profile ARN
```

## 2 — Python environment

```bash
python -m venv venv
# Windows:
.\venv\Scripts\Activate.ps1
# macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

## 3 — Build the RAG knowledge base

Downloads and indexes three Amazon financial PDFs into a local FAISS vector store.

```bash
# Full build (takes ~5-15 min — embeds ~500 chunks via Bedrock Titan)
python setup_rag.py

# Fast build for testing (only 2 pages)
PAGE_LIMIT=2 python setup_rag.py
```

## 4 — Run locally

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

| URL | Description |
|---|---|
| http://localhost:8000/ui/ | Gradio chat UI |
| http://localhost:8000/docs | Swagger / REST API |
| http://localhost:8000/health | Health check |

## 5 — Deploy to AWS

### 5a. Deploy infrastructure (CDK)

```bash
cd cdk
npm install
npx cdk bootstrap   # first time only
npm run deploy:dev
```

Copy the outputs into `.env`:
```
COGNITO_USER_POOL_ID=<CognitoUserPoolId output>
COGNITO_CLIENT_ID=<CognitoClientId output>
S3_BUCKET_NAME=<S3BucketName output>
```

### 5b. Build and push Docker image

```bash
# From project root
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
AWS_REGION=us-east-1
ECR_URI=$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/stock-agent-dev

aws ecr get-login-password --region $AWS_REGION \
  | docker login --username AWS --password-stdin $ECR_URI

docker build -t stock-agent .
docker tag stock-agent:latest $ECR_URI:latest
docker push $ECR_URI:latest
```

### 5c. Upload vector store to S3

```bash
aws s3 sync data/vector_store s3://$S3_BUCKET_NAME/vector_store/
```

The ECS task loads the vector store from S3 on startup (or rebuild in-container if missing).

## 6 — Deployed environment (dev)

| | URL |
|---|---|
| Chat UI | http://stock-agent-dev-3208-alb-492104229.us-east-1.elb.amazonaws.com/ui/ |
| REST API docs | http://stock-agent-dev-3208-alb-492104229.us-east-1.elb.amazonaws.com/docs |
| Health check | http://stock-agent-dev-3208-alb-492104229.us-east-1.elb.amazonaws.com/health |

**Test credentials (Cognito — dev environment)**

| Field | Value |
|---|---|
| Username | `Usertest123` |
| Password | `Usertest123` |

Use these to log in on the Chat UI or to get a JWT token for API calls (see section 7).

## 7 — Get a Cognito token (for authenticated API calls)

```bash
# Get token using the test user
TOKEN=$(aws cognito-idp initiate-auth \
  --client-id $COGNITO_CLIENT_ID \
  --auth-flow USER_PASSWORD_AUTH \
  --auth-parameters USERNAME=Usertest123,PASSWORD=Usertest123 \
  --region us-east-1 \
  --query 'AuthenticationResult.IdToken' --output text)
```

To create additional users:
```bash
aws cognito-idp admin-create-user \
  --user-pool-id $COGNITO_USER_POOL_ID \
  --username <new-username> \
  --temporary-password "<TempPass1>" \
  --message-action SUPPRESS \
  --region us-east-1

aws cognito-idp admin-set-user-password \
  --user-pool-id $COGNITO_USER_POOL_ID \
  --username <new-username> \
  --password "<FinalPass1>" \
  --permanent \
  --region us-east-1
```

## 8 — Query the deployed API

```bash
API_URL=http://stock-agent-dev-3208-alb-492104229.us-east-1.elb.amazonaws.com

# Streaming query
curl -N -X POST $API_URL/agent/query/stream \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the stock price for Amazon right now?"}'

# Non-streaming
curl -X POST $API_URL/agent/query \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "What were Amazon Q3 2025 earnings?"}'

# Gradio UI (browser)
open $API_URL/ui/
```

## Project structure

```
stock-agent-aws/
├── api/
│   ├── main.py              # FastAPI app + Gradio mount
│   ├── gradio_app.py        # Chat UI (/ui)
│   ├── routes/agent.py      # /agent/query  /agent/query/stream
│   └── schemas/             # Pydantic request/response models
├── agent/
│   ├── graph.py             # LangGraph ReAct agent
│   ├── llm.py               # Bedrock Claude
│   ├── config.py            # Settings (env vars)
│   ├── observability.py     # Langfuse tracing
│   ├── tools/
│   │   ├── finance.py       # yfinance tools
│   │   └── rag_tools.py     # document search tool
│   └── rag/
│       ├── document_processor.py
│       ├── embeddings.py    # Bedrock Titan Embeddings
│       └── retriever.py     # FAISS vector store
├── auth/
│   ├── cognito.py           # JWT verification (JWKS)
│   └── middleware.py        # FastAPI Depends(get_current_user)
├── cdk/                     # AWS CDK infrastructure
│   └── lib/
│       ├── stock-agent-stack.ts
│       └── modules/         # Cognito, ECS, ECR, S3, IAM, Monitoring
├── data/
│   ├── documents/           # Amazon PDFs (downloaded by setup_rag.py)
│   └── vector_store/        # FAISS index (generated by setup_rag.py)
├── scripts/download_documents.py
├── setup_rag.py
├── Dockerfile
└── requirements.txt
```

## Running tests

```bash
# Finance tools only (no AWS needed)
python test_finance_tools.py

# Full agent + RAG (requires Bedrock access and built vector store)
python test_agent.py
python test_rag.py
```
