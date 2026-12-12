# Sends AsalAri Pro from this computer to the Oracle Cloud server and runs the setup there.
# The first run installs everything; later runs update the app (data, secrets and users are kept).
#
#   powershell -ExecutionPolicy Bypass -File deploy\oracle\upload.ps1 -Ip 130.61.25.7 -Key C:\Users\...\ssh-key.key
#   ... -Domain asal.uz        your own domain instead of the free <ip>.sslip.io address
#
# Uses the ssh, scp and tar that come with Windows 10/11.
param(
    [Parameter(Mandatory = $true)][string]$Ip,
    [Parameter(Mandatory = $true)][string]$Key,
    [string]$User = "ubuntu",
    [string]$Domain = "",
    [string]$Email = ""
)
$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
if (-not (Test-Path $Key)) { throw "SSH kalit fayli topilmadi: $Key" }

# ssh refuses a private key that other Windows users can read.
icacls $Key /inheritance:r /grant:r "$($env:USERNAME):(R)" | Out-Null

$Archive = Join-Path $env:TEMP "asalari-upload.tgz"
Write-Output "1/3 Loyiha yig'ilmoqda..."
Push-Location $Root
try {
    tar -czf $Archive `
        --exclude=node_modules --exclude=.venv --exclude=__pycache__ --exclude=.mypy_cache `
        --exclude=.ruff_cache --exclude=.pytest_cache --exclude=dist --exclude=test-results `
        --exclude=playwright-report --exclude=*.egg-info --exclude=.coverage --exclude=.env `
        --exclude=backend/var --exclude=desktop/dist --exclude=desktop/lib --exclude=mobile/*/build `
        --exclude=.git --exclude=backups `
        backend frontend infrastructure scripts deploy site docker-compose.yml docker-compose.oracle.yml .env.example
} finally { Pop-Location }
Write-Output ("   {0:N1} MB" -f ((Get-Item $Archive).Length / 1MB))

$Ssh = @("-i", $Key, "-o", "StrictHostKeyChecking=accept-new", "-o", "ServerAliveInterval=30")
Write-Output "2/3 Serverga yuborilmoqda ($User@$Ip)..."
scp @Ssh $Archive "${User}@${Ip}:/tmp/asalari-upload.tgz"
if ($LASTEXITCODE -ne 0) { throw "Yuborib bo'lmadi. IP, kalit fayli va Oracle'da 22-port ochiqligini tekshiring." }

Write-Output "3/3 Serverda o'rnatilmoqda (birinchi marta 10-15 daqiqa)..."
$envs = ""
if ($Domain) { $envs += "DOMAIN=$Domain " }
if ($Email) { $envs += "ACME_EMAIL=$Email " }
$remote = "set -e; sudo mkdir -p /opt/asalari && sudo tar -xzf /tmp/asalari-upload.tgz -C /opt/asalari && rm /tmp/asalari-upload.tgz && cd /opt/asalari && sudo $envs bash deploy/oracle/setup-server.sh"
ssh @Ssh -t "${User}@${Ip}" $remote
if ($LASTEXITCODE -ne 0) { throw "Serverda o'rnatish xato bilan tugadi (yuqoridagi xabarni ko'ring)." }
Remove-Item $Archive -ErrorAction SilentlyContinue
