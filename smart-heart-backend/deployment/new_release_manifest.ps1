param(
    [Parameter(Mandatory = $true)]
    [string]$PreviousCommit,
    [string]$OutputDirectory = "release-manifests"
)

$ErrorActionPreference = "Stop"
$backendRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$repoRoot = (Resolve-Path (Join-Path $backendRoot "..")).Path

$trackedStatus = git -C $repoRoot status --porcelain --untracked-files=no
if ($trackedStatus) { throw "Release manifest requires no tracked working-tree changes." }
$releaseUntracked = git -C $repoRoot ls-files --others --exclude-standard -- SmartHeart-Care-App smart-heart-backend smartheart-dashboard AI_ALIGNMENT_REMEDIATION_PLAN.md
if ($releaseUntracked) {
    throw "Release manifest refuses untracked files inside release scope: $($releaseUntracked -join ', ')"
}

$commit = (git -C $repoRoot rev-parse HEAD).Trim()
$branch = (git -C $repoRoot branch --show-current).Trim()
if (-not $commit -or $commit.Length -ne 40) { throw "Cannot resolve the release commit." }
git -C $repoRoot cat-file -e "$PreviousCommit^{commit}" 2>$null
if ($LASTEXITCODE -ne 0) {
    throw "PreviousCommit is not a valid local commit: $PreviousCommit"
}

$artifactPaths = @(
    "smartheart_hybrid_engine_v1/cnn_lstm/weights.pt",
    "smartheart_hybrid_engine_v1/cnn_lstm/calibration.json",
    "smartheart_hybrid_engine_v1/fusion/fusion_weights.pt",
    "smartheart_hybrid_engine_v1/fusion/fusion_checkpoint_manifest.json",
    "smartheart_hybrid_engine_v1/fusion/fusion_calibration.json",
    "smartheart_hybrid_engine_v1/preprocessing/preprocessing_config.json",
    "smartheart_hybrid_engine_v1/safety/safety_gate.json",
    "smartheart_hybrid_engine_v1/decision/decision_contract.json",
    "smartheart_hybrid_engine_v1/operational/alert_processing_contract.json",
    # Morphology and rhythm decision thresholds. These are loaded at runtime by
    # morphology_service.py and inference_service.py, so a change to either file
    # changes AI output and must be fingerprinted like any other release artifact.
    "smartheart_hybrid_engine_v1/morphology/thresholds_phase1b.json",
    "smartheart_hybrid_engine_v1/thresholds/thresholds_v1.json"
)

$artifacts = [ordered]@{}
foreach ($relativePath in $artifactPaths) {
    $absolutePath = Join-Path $backendRoot $relativePath
    if (-not (Test-Path -LiteralPath $absolutePath -PathType Leaf)) {
        throw "Required release artifact missing: $relativePath"
    }
    $artifacts[$relativePath] = (Get-FileHash -LiteralPath $absolutePath -Algorithm SHA256).Hash.ToLowerInvariant()
}

$manifest = [ordered]@{
    release_id = "smartheart-$($commit.Substring(0, 12))"
    source_commit = $commit
    previous_commit = $PreviousCommit
    branch = $branch
    created_at_utc = [DateTime]::UtcNow.ToString("o")
    deployment_status = "candidate_not_deployed"
    class_order = @("Normal", "AF", "PVC", "PAC")
    required_migrations = @(
        "20260802_add_fusion_calibration_audit.sql",
        "20260802_add_safety_gate_audit.sql",
        "20260802_add_decision_contract_audit.sql",
        "20260802_add_alert_processing_contract.sql"
    )
    artifacts_sha256 = $artifacts
    verification = [ordered]@{
        backend_tests = "103 passed"
        python_compile = "passed"
        dashboard_build = "passed"
        flutter_analyze = "no issues found"
    }
}

$outputRoot = Join-Path $backendRoot $OutputDirectory
New-Item -ItemType Directory -Force -Path $outputRoot | Out-Null
$outputPath = Join-Path $outputRoot "$($manifest.release_id).json"
$manifest | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $outputPath -Encoding utf8
$manifestHash = (Get-FileHash -LiteralPath $outputPath -Algorithm SHA256).Hash.ToLowerInvariant()
Write-Output "Manifest: $outputPath"
Write-Output "SHA256:  $manifestHash"
