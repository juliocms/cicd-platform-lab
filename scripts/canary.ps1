param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("promote-v2", "rollback-v1")]
    [string]$Action
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$source = Join-Path $root "deploy\nginx\variants\$Action.conf"
$target = Join-Path $root "deploy\nginx\active.conf"

Copy-Item -LiteralPath $source -Destination $target -Force
docker compose -f (Join-Path $root "docker-compose.canary.yml") exec nginx nginx -s reload
if ($LASTEXITCODE -ne 0) {
    throw "Nginx reload failed. The active configuration is $Action; inspect docker compose logs."
}

Write-Host "Traffic configuration updated: $Action"
