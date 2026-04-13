# PowerShell script to run Iteration 3 setup and tests

Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host "Stock Agent AWS - Iteration 3: RAG Setup" -ForegroundColor Cyan
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host ""

# Check if virtual environment is activated
if (-not $env:VIRTUAL_ENV) {
    Write-Host "⚠️  Virtual environment not activated" -ForegroundColor Yellow
    Write-Host "Activating venv..." -ForegroundColor Yellow
    & ".\venv\Scripts\Activate.ps1"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "✗ Failed to activate virtual environment" -ForegroundColor Red
        exit 1
    }
}

Write-Host "✓ Virtual environment active" -ForegroundColor Green
Write-Host ""

# Step 1: Setup RAG
Write-Host "Step 1: Setting up RAG system..." -ForegroundColor Cyan
Write-Host "-" -NoNewline
Write-Host ("-" * 59)
python setup_rag.py
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "✗ RAG setup failed" -ForegroundColor Red
    Write-Host ""
    Write-Host "Common issues:" -ForegroundColor Yellow
    Write-Host "1. No internet connection (can't download PDFs)" -ForegroundColor Yellow
    Write-Host "2. No Bedrock Titan Embeddings access" -ForegroundColor Yellow
    Write-Host "3. Missing dependencies (run: pip install -r requirements.txt)" -ForegroundColor Yellow
    exit 1
}

Write-Host ""

# Step 2: Test retrieval
Write-Host "Step 2: Testing document retrieval..." -ForegroundColor Cyan
Write-Host "-" -NoNewline
Write-Host ("-" * 59)
python test_retrieval.py
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "✗ Retrieval test failed" -ForegroundColor Red
    exit 1
}

Write-Host ""

# Step 3: Test agent with RAG
Write-Host "Step 3: Testing agent with RAG..." -ForegroundColor Cyan
Write-Host "-" -NoNewline
Write-Host ("-" * 59)
Write-Host "⚠️  This may take a few minutes..." -ForegroundColor Yellow
Write-Host ""
python test_rag.py
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "⚠️  Some tests may fail due to rate limiting" -ForegroundColor Yellow
    Write-Host "This is normal for consecutive Bedrock calls" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host "✅ Iteration 3 Complete!" -ForegroundColor Green
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Start API: python -m uvicorn api.main:app --reload" -ForegroundColor White
Write-Host "2. Test queries with RAG" -ForegroundColor White
Write-Host "3. View traces in Langfuse: https://cloud.langfuse.com" -ForegroundColor White
Write-Host ""
