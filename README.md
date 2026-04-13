# Stock Agent AWS - AI Agent with FastAPI & LangGraph

AI agent solution on AWS that provides real-time and historical stock price queries with streaming responses.

## Architecture

- **Backend**: Python FastAPI with LangGraph ReAct agent
- **Infrastructure**: AWS CDK (TypeScript)
- **Services**: 
  - AWS Agentcore (ECS Fargate)
  - AWS Cognito (Authentication)
  - Amazon Bedrock (LLM)
  - Amazon S3 (Document storage)
  - Amazon OpenSearch Serverless (Vector DB for RAG)
- **Observability**: Langfuse Cloud (free tier)

## Project Structure

```
stock-agent-aws/
├── api/                    # FastAPI application
│   ├── routes/            # API endpoints
│   ├── schemas/           # Pydantic models
│   └── main.py           # FastAPI app entry point
├── agent/                 # LangGraph agent logic
│   ├── tools/            # Finance tools (yfinance)
│   ├── graph.py          # Agent graph definition
│   └── config.py         # Agent configuration
├── auth/                  # Cognito authentication
├── knowledge/             # RAG knowledge base
│   ├── documents/        # PDF storage
│   └── retriever.py      # Document retrieval
├── cdk/                   # AWS CDK infrastructure
│   ├── bin/              # CDK app entry
│   ├── lib/              # Stack definitions
│   └── modules/          # Reusable constructs
├── notebooks/             # Demo notebooks
├── tests/                 # Unit tests
├── Dockerfile            # Container image
├── requirements.txt      # Python dependencies
└── .env.example         # Environment variables template
```

## Prerequisites

- Python 3.11+
- Node.js 18+ (for CDK)
- AWS CLI configured
- Docker

## Quick Start

### 1. Setup Python Environment

```bash
python -m venv venv
.\venv\Scripts\Activate.ps1  # Windows
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your configuration
```

### 3. Deploy Infrastructure

```bash
cd cdk
npm install
npm run deploy:dev
```

### 4. Run Locally

```bash
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

## Deployment Steps

(To be completed in iterations)

## Testing

See `notebooks/demo.ipynb` for usage examples.

## License

MIT
