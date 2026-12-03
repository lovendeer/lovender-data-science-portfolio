param([string]$Repository = "lovender-data-science-portfolio")
$ErrorActionPreference = "Stop"
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
    throw "Install GitHub CLI, then run gh auth login for lovendeer. No repository has been created."
}
$account = gh api user --jq .login
if ($LASTEXITCODE -ne 0 -or $account -ne "lovendeer") {
    throw "Publication requires authentication as lovendeer; current account is '$account'. No changes made."
}
if (-not (Test-Path ".git")) {
    throw "Run this script from the delivered source repository, after reviewing its contents and initializing git."
}
gh repo create "lovendeer/$Repository" --public --source . --remote origin --push
if ($LASTEXITCODE -ne 0) { throw "GitHub publication failed. Check the error above; do not force-push." }
Write-Output "Published source: https://github.com/lovendeer/$Repository"
Write-Output "Enable Settings > Pages > Source: GitHub Actions to publish the dashboard."
