# Script para obtener información de AWS necesaria para .env

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "AWS Information Retrieval" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if AWS CLI is installed
$awsVersion = aws --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "AWS CLI installed: $awsVersion" -ForegroundColor Green
} else {
    Write-Host "AWS CLI not installed" -ForegroundColor Red
    Write-Host "Install from: https://aws.amazon.com/cli/" -ForegroundColor Yellow
    exit 1
}

Write-Host ""
Write-Host "Fetching AWS Account Information..." -ForegroundColor Yellow
Write-Host ""

# Get AWS Account ID
$accountId = aws sts get-caller-identity --query Account --output text 2>&1

if ($LASTEXITCODE -eq 0) {
    Write-Host "AWS Account ID: $accountId" -ForegroundColor Green
    Write-Host ""
    Write-Host "Add this to your .env file:" -ForegroundColor Yellow
    Write-Host "AWS_ACCOUNT_ID=$accountId" -ForegroundColor White
} else {
    Write-Host "Could not retrieve AWS Account ID" -ForegroundColor Red
    Write-Host "Make sure you have configured AWS credentials:" -ForegroundColor Yellow
    Write-Host "  aws configure" -ForegroundColor White
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Current AWS Configuration:" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$identityJson = aws sts get-caller-identity 2>&1
if ($LASTEXITCODE -eq 0) {
    $identity = $identityJson | ConvertFrom-Json
    Write-Host "User/Role: $($identity.Arn)" -ForegroundColor White
    Write-Host "Account: $($identity.Account)" -ForegroundColor White
    Write-Host "User ID: $($identity.UserId)" -ForegroundColor White
} else {
    Write-Host "Could not retrieve full identity information" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Next Steps:" -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "1. Copy the AWS_ACCOUNT_ID to your .env file" -ForegroundColor White
Write-Host "2. Create Langfuse account: https://cloud.langfuse.com" -ForegroundColor White
Write-Host "3. Get Langfuse API keys and add to .env" -ForegroundColor White
Write-Host "4. Request Bedrock model access in AWS Console" -ForegroundColor White
Write-Host ""
