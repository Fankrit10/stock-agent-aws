$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Stock Agent AWS - Deploy Automatico" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# ── Helpers ───────────────────────────────────────────────────────────────────
function Wait-StackStatus {
    param($StackName, $Region, $TargetStatuses, $FailStatuses, $TimeoutSecs = 300)
    $local:ErrorActionPreference = "Continue"
    $elapsed = 0
    while ($elapsed -lt $TimeoutSecs) {
        Start-Sleep -Seconds 10
        $elapsed += 10
        # Suppress errors — stack may not exist (= deleted successfully)
        $status = aws cloudformation describe-stacks `
            --stack-name $StackName --region $Region `
            --query "Stacks[0].StackStatus" --output text 2>&1
        if ($LASTEXITCODE -ne 0) { $status = "DOES_NOT_EXIST" }
        $status = $status.Trim()
        Write-Host "  [${elapsed}s] Stack status: $status" -ForegroundColor Gray
        if ($TargetStatuses -contains $status) { return $status }
        if ($FailStatuses -contains $status) {
            Write-Host "ERROR: Stack entro en estado de fallo: $status" -ForegroundColor Red
            exit 1
        }
    }
    Write-Host "ERROR: Timeout esperando stack status" -ForegroundColor Red
    exit 1
}

function Get-StackStatus {
    param($StackName, $Region)
    $local:ErrorActionPreference = "Continue"
    $out = aws cloudformation describe-stacks `
        --stack-name $StackName --region $Region `
        --query "Stacks[0].StackStatus" --output text 2>&1
    if ($LASTEXITCODE -ne 0) { return "DOES_NOT_EXIST" }
    return $out.Trim()
}

function Test-EcrRepo {
    param($RepoName, $Region)
    $local:ErrorActionPreference = "Continue"
    aws ecr describe-repositories --repository-names $RepoName --region $Region 2>&1 | Out-Null
    return $LASTEXITCODE -eq 0
}

function Test-S3Bucket {
    param($BucketName)
    $local:ErrorActionPreference = "Continue"
    aws s3api head-bucket --bucket $BucketName 2>&1 | Out-Null
    return $LASTEXITCODE -eq 0
}

# ── Leer .env ─────────────────────────────────────────────────────────────────
$envPath = "..\.env"
if (-not (Test-Path $envPath)) {
    Write-Host "ERROR: No se encontro .env en $envPath" -ForegroundColor Red; exit 1
}
$cfg = @{}
Get-Content $envPath | ForEach-Object {
    $line = $_.Trim()
    if ($line -and -not $line.StartsWith('#') -and $line -match '^([^=]+)\s*=\s*(.*)$') {
        $cfg[$matches[1].Trim()] = $matches[2].Trim().Trim('"')
    }
}
$Environment       = $cfg["ENV"]
$Region            = $cfg["AWS_REGION"]
$BedrockModelId    = $cfg["BEDROCK_MODEL_ID"]
$LangfusePublicKey = $cfg["LANGFUSE_PUBLIC_KEY"]
$LangfuseSecretKey = $cfg["LANGFUSE_SECRET_KEY"]
$LangfuseHost      = if ($cfg["LANGFUSE_HOST"]) { $cfg["LANGFUSE_HOST"] } else { "https://cloud.langfuse.com" }

foreach ($key in @("ENV","AWS_REGION","BEDROCK_MODEL_ID")) {
    if (-not $cfg[$key]) {
        Write-Host "ERROR: '$key' no definido en .env" -ForegroundColor Red; exit 1
    }
}

$AccountId = (aws sts get-caller-identity --query Account --output text 2>&1).Trim()
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: No se pudo obtener AWS Account ID" -ForegroundColor Red; exit 1
}

$Suffix      = $AccountId.Substring($AccountId.Length - 4)
$StackName   = "stock-agent-$Environment-$Suffix"
$ConstructId = "StockAgent$($Environment.Substring(0,1).ToUpper() + $Environment.Substring(1))Stack"
$EcrRepoName = "$StackName-api"
$BucketName  = "$StackName-documents"
$EcrUri      = "$AccountId.dkr.ecr.$Region.amazonaws.com/$EcrRepoName"
$ClusterName = "$StackName-cluster"
$ServiceName = "$StackName-api"
$SecretName  = "$StackName/langfuse"

# Logical IDs del CDK synth (deterministas)
$EcrLogicalId = "EcrApiRepository4E604F88"
$S3LogicalId  = "S3DocumentsBucket701889CB"

Write-Host "Configuracion:" -ForegroundColor Green
Write-Host "  Stack Name  : $StackName"
Write-Host "  Construct ID: $ConstructId"
Write-Host "  Region      : $Region  |  Account: $AccountId"
Write-Host "  ECR         : $EcrRepoName"
Write-Host "  S3 Bucket   : $BucketName"
Write-Host ""

$env:ENV             = $Environment
$env:AWS_REGION      = $Region
$env:BEDROCK_MODEL_ID = $BedrockModelId

$TotalStart = Get-Date

# ── [1/7] Compilar TypeScript ──────────────────────────────────────────────────
Write-Host "[1/7] Compilando TypeScript..." -ForegroundColor Yellow
npm run build
if ($LASTEXITCODE -ne 0) { Write-Host "ERROR: fallo npm run build" -ForegroundColor Red; exit 1 }
Write-Host "OK - TypeScript compilado" -ForegroundColor Green
Write-Host ""

# ── [2/7] Limpiar stack roto + importar recursos retenidos ───────────────────
Write-Host "[2/7] Verificando estado del stack..." -ForegroundColor Yellow
$stackStatus = Get-StackStatus -StackName $StackName -Region $Region
Write-Host "  Estado actual: $stackStatus" -ForegroundColor Cyan

$badStates = @("ROLLBACK_COMPLETE","REVIEW_IN_PROGRESS","CREATE_FAILED","UPDATE_ROLLBACK_COMPLETE","DELETE_FAILED")

if ($badStates -contains $stackStatus) {
    Write-Host "  Stack en estado invalido ($stackStatus). Limpiando..." -ForegroundColor Yellow

    # Borrar changesets pendientes
    Write-Host "  Borrando changesets pendientes..." -ForegroundColor Gray
    $changeSets = aws cloudformation list-change-sets --stack-name $StackName --region $Region `
        --query "Summaries[*].ChangeSetName" --output text 2>&1
    if ($LASTEXITCODE -eq 0 -and $changeSets -and $changeSets.Trim() -ne "" -and $changeSets.Trim() -ne "None") {
        $changeSets.Trim().Split("`t`n`r") | ForEach-Object {
            $csName = $_.Trim()
            if ($csName -and $csName -ne "None") {
                Write-Host "    Borrando changeset: $csName" -ForegroundColor Gray
                aws cloudformation delete-change-set --stack-name $StackName `
                    --change-set-name $csName --region $Region 2>&1 | Out-Null
            }
        }
        Start-Sleep -Seconds 5
    } else {
        Write-Host "    Sin changesets pendientes" -ForegroundColor Gray
    }

    # Borrar el stack roto
    Write-Host "  Borrando stack fallido..." -ForegroundColor Gray
    aws cloudformation delete-stack --stack-name $StackName --region $Region 2>&1 | Out-Null
    Write-Host "  Esperando que se elimine el stack..." -ForegroundColor Gray
    $finalStatus = Wait-StackStatus -StackName $StackName -Region $Region `
        -TargetStatuses @("DOES_NOT_EXIST","DELETE_COMPLETE") `
        -FailStatuses @("DELETE_FAILED") -TimeoutSecs 180
    Write-Host "  Stack eliminado correctamente" -ForegroundColor Green
    $stackStatus = "DOES_NOT_EXIST"
}

# Si el stack no existe, eliminar recursos huerfanos para que CDK los recree limpios
if ($stackStatus -eq "DOES_NOT_EXIST") {
    $ecrExists    = Test-EcrRepo -RepoName $EcrRepoName -Region $Region
    $bucketExists = Test-S3Bucket -BucketName $BucketName

    Write-Host "  ECR repo '$EcrRepoName' existe: $ecrExists" -ForegroundColor Gray
    Write-Host "  S3 bucket '$BucketName' existe: $bucketExists" -ForegroundColor Gray

    if ($ecrExists -or $bucketExists) {
        Write-Host "  Recursos huerfanos detectados. Eliminando para que CDK los recree..." -ForegroundColor Yellow

        if ($ecrExists) {
            Write-Host "  Eliminando ECR repo '$EcrRepoName'..." -ForegroundColor Gray
            aws ecr delete-repository --repository-name $EcrRepoName --region $Region --force 2>&1 | Out-Null
            if ($LASTEXITCODE -ne 0) {
                Write-Host "ERROR: no se pudo eliminar ECR repo" -ForegroundColor Red; exit 1
            }
            Write-Host "  OK - ECR repo eliminado" -ForegroundColor Gray
        }

        if ($bucketExists) {
            $local:ErrorActionPreference = "Continue"
            Write-Host "  Vaciando bucket S3 '$BucketName'..." -ForegroundColor Gray
            aws s3 rm "s3://$BucketName" --recursive --region $Region 2>&1 | Out-Null
            Write-Host "  Eliminando bucket S3 '$BucketName'..." -ForegroundColor Gray
            aws s3api delete-bucket --bucket $BucketName --region $Region 2>&1 | Out-Null
            if ($LASTEXITCODE -ne 0) {
                Write-Host "ERROR: no se pudo eliminar S3 bucket" -ForegroundColor Red; exit 1
            }
            Write-Host "  OK - S3 bucket eliminado" -ForegroundColor Gray
        }

        Write-Host "  OK - Recursos huerfanos eliminados" -ForegroundColor Green
    }
}
Write-Host "OK - Stack listo para deploy" -ForegroundColor Green
Write-Host ""

# ── [3/7] CDK Bootstrap ────────────────────────────────────────────────────────
Write-Host "[3/7] Verificando CDK bootstrap..." -ForegroundColor Yellow
$bootstrapCheck = & { $ErrorActionPreference = "Continue"; aws cloudformation describe-stacks --stack-name CDKToolkit `
    --region $Region --query "Stacks[0].StackStatus" --output text 2>&1 }
if ($LASTEXITCODE -ne 0) {
    Write-Host "  Ejecutando cdk bootstrap..." -ForegroundColor Gray
    npx cdk bootstrap "aws://$AccountId/$Region"
    if ($LASTEXITCODE -ne 0) { Write-Host "ERROR: fallo cdk bootstrap" -ForegroundColor Red; exit 1 }
} else {
    Write-Host "  Bootstrap ya existe ($bootstrapCheck)" -ForegroundColor Gray
}
Write-Host "OK - Bootstrap listo" -ForegroundColor Green
Write-Host ""

# ── [4/7] CDK Deploy ──────────────────────────────────────────────────────────
Write-Host "[4/7] Desplegando infraestructura CDK..." -ForegroundColor Yellow
Write-Host "  Stack: $ConstructId  (desiredCount=0, sin imagen todavia)" -ForegroundColor Gray
$DeployStart = Get-Date
npx cdk deploy $ConstructId --require-approval never
if ($LASTEXITCODE -ne 0) { Write-Host "ERROR: fallo cdk deploy" -ForegroundColor Red; exit 1 }
$DeploySecs = [math]::Round(((Get-Date) - $DeployStart).TotalSeconds, 1)
Write-Host "OK - Infraestructura desplegada en ${DeploySecs}s" -ForegroundColor Green
Write-Host ""

# Obtener outputs
$outputs = aws cloudformation describe-stacks --stack-name $StackName `
    --query "Stacks[0].Outputs" --output json | ConvertFrom-Json
$AlbUrl = ($outputs | Where-Object { $_.OutputKey -eq "ApiUrl" }).OutputValue
Write-Host "  ALB URL: $AlbUrl" -ForegroundColor Cyan
Write-Host ""

# ── [5/7] Actualizar Langfuse secret ──────────────────────────────────────────
Write-Host "[5/7] Actualizando Langfuse secret..." -ForegroundColor Yellow
if ($LangfusePublicKey -and $LangfuseSecretKey) {
    $secretObj = [ordered]@{ public_key = $LangfusePublicKey; secret_key = $LangfuseSecretKey; host = $LangfuseHost }
    $secretVal = $secretObj | ConvertTo-Json -Compress
    aws secretsmanager put-secret-value `
        --secret-id $SecretName --secret-string $secretVal --region $Region | Out-Null
    if ($LASTEXITCODE -ne 0) { Write-Host "WARN: No se pudo actualizar el secret" -ForegroundColor Yellow }
    else { Write-Host "OK - Langfuse secret actualizado" -ForegroundColor Green }
} else {
    Write-Host "WARN: LANGFUSE_PUBLIC_KEY o SECRET_KEY no estan en .env" -ForegroundColor Yellow
}
Write-Host ""

# ── [6/7] Build y push Docker image ───────────────────────────────────────────
Write-Host "[6/7] Build y push Docker image..." -ForegroundColor Yellow
Write-Host "  Login ECR..." -ForegroundColor Gray
aws ecr get-login-password --region $Region | `
    docker login --username AWS --password-stdin "$AccountId.dkr.ecr.$Region.amazonaws.com"
if ($LASTEXITCODE -ne 0) { Write-Host "ERROR: fallo ECR login" -ForegroundColor Red; exit 1 }

$BuildStart = Get-Date
Write-Host "  docker build (puede tardar 5-10 min)..." -ForegroundColor Gray
docker build -t "${StackName}:latest" ..
if ($LASTEXITCODE -ne 0) { Write-Host "ERROR: fallo docker build" -ForegroundColor Red; exit 1 }

Write-Host "  docker push -> $EcrUri" -ForegroundColor Gray
docker tag "${StackName}:latest" "${EcrUri}:latest"
docker push "${EcrUri}:latest"
if ($LASTEXITCODE -ne 0) { Write-Host "ERROR: fallo docker push" -ForegroundColor Red; exit 1 }

$BuildSecs = [math]::Round(((Get-Date) - $BuildStart).TotalSeconds, 1)
Write-Host "OK - Imagen subida en ${BuildSecs}s" -ForegroundColor Green
Write-Host ""

# ── [7/7] Escalar ECS y esperar healthy ───────────────────────────────────────
Write-Host "[7/7] Escalando ECS a 1 tarea y esperando..." -ForegroundColor Yellow
aws ecs update-service `
    --cluster $ClusterName --service $ServiceName `
    --desired-count 1 --force-new-deployment `
    --region $Region | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Host "ERROR: fallo update-service" -ForegroundColor Red; exit 1 }
Write-Host "  Servicio actualizado. Polling cada 15s (max 5 min)..." -ForegroundColor Gray

$maxWait = 300; $elapsed = 0; $healthy = $false
while ($elapsed -lt $maxWait) {
    Start-Sleep -Seconds 15; $elapsed += 15
    $svc = aws ecs describe-services --cluster $ClusterName --services $ServiceName `
        --region $Region | ConvertFrom-Json
    $running = $svc.services[0].runningCount
    $pending = $svc.services[0].pendingCount
    $desired = $svc.services[0].desiredCount
    Write-Host "  [${elapsed}s] running=$running  pending=$pending  desired=$desired" -ForegroundColor Gray
    if ($running -ge 1 -and $pending -eq 0) { $healthy = $true; break }
}

if ($healthy) { Write-Host "OK - Servicio ECS healthy" -ForegroundColor Green }
else {
    Write-Host "WARN: Servicio no alcanzo healthy en ${maxWait}s" -ForegroundColor Yellow
    Write-Host "      Revisa logs en CloudWatch: /ecs/$StackName-api" -ForegroundColor Gray
}
Write-Host ""

# ── Resumen ───────────────────────────────────────────────────────────────────
$TotalSecs = [math]::Round(((Get-Date) - $TotalStart).TotalSeconds, 1)
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Deploy Completado" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Stack  : $StackName"
Write-Host "Tiempos: CDK ${DeploySecs}s  |  Docker ${BuildSecs}s  |  Total ${TotalSecs}s"
Write-Host ""
if ($AlbUrl) {
    Write-Host "URLs disponibles:" -ForegroundColor Yellow
    Write-Host "  Chat UI  : $AlbUrl/ui/" -ForegroundColor Cyan
    Write-Host "  REST API : $AlbUrl/docs" -ForegroundColor Cyan
    Write-Host "  Health   : $AlbUrl/health" -ForegroundColor Cyan
    if (-not $healthy) {
        Write-Host ""
        Write-Host "  Espera 2-3 min mas para que el container termine de iniciar." -ForegroundColor Yellow
    }
} else {
    Write-Host "Busca 'ApiUrl' en CloudFormation -> $StackName -> Outputs" -ForegroundColor Yellow
}
Write-Host ""
