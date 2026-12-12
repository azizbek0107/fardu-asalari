# Builds desktop\dist\AsalAri.exe (a single-file WinForms + WebView2 desktop program) with the C# compiler that
# ships with Windows, and puts an "AsalAri" shortcut on the desktop.
#
#   powershell -ExecutionPolicy Bypass -File desktop\build.ps1
#
# The WebView2 SDK DLLs are taken from the official NuGet package (downloaded once into desktop\lib).
# The WebView2 runtime itself is part of Windows 11 / Microsoft Edge.
$ErrorActionPreference = "Stop"
$Here = $PSScriptRoot
$Dist = Join-Path $Here "dist"
$Lib  = Join-Path $Here "lib"
$WebView2Version = "1.0.4370.26"
New-Item -ItemType Directory -Force $Dist, $Lib | Out-Null

$Core   = Join-Path $Lib "Microsoft.Web.WebView2.Core.dll"
$WinFms = Join-Path $Lib "Microsoft.Web.WebView2.WinForms.dll"
$Loader = Join-Path $Lib "WebView2Loader.dll"
if (-not ((Test-Path $Core) -and (Test-Path $WinFms) -and (Test-Path $Loader))) {
    Write-Output "WebView2 SDK $WebView2Version yuklanmoqda..."
    $tmp = Join-Path $env:TEMP "asalari-webview2-$WebView2Version"
    New-Item -ItemType Directory -Force $tmp | Out-Null
    $pkg = Join-Path $tmp "webview2.zip"
    Invoke-WebRequest "https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/$WebView2Version/microsoft.web.webview2.$WebView2Version.nupkg" -OutFile $pkg
    Expand-Archive $pkg -DestinationPath (Join-Path $tmp "pkg") -Force
    Copy-Item (Join-Path $tmp "pkg\lib\net462\Microsoft.Web.WebView2.Core.dll") $Core
    Copy-Item (Join-Path $tmp "pkg\lib\net462\Microsoft.Web.WebView2.WinForms.dll") $WinFms
    Copy-Item (Join-Path $tmp "pkg\runtimes\win-x64\native\WebView2Loader.dll") $Loader
}

$Icon = Join-Path $Dist "asalari.ico"
& python (Join-Path $Here "make_icon.py") $Icon
if ($LASTEXITCODE -ne 0) { throw "Icon was not created" }

# A running copy locks the exe.
Get-Process AsalAri -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Milliseconds 300

$Csc = Join-Path $env:WINDIR "Microsoft.NET\Framework64\v4.0.30319\csc.exe"
$Exe = Join-Path $Dist "AsalAri.exe"
# One self-contained file: the WebView2 DLLs are embedded and unpacked by the exe on first start.
& $Csc /nologo /target:winexe /platform:x64 /optimize+ "/out:$Exe" "/win32icon:$Icon" `
    /r:System.Windows.Forms.dll /r:System.Drawing.dll "/r:$Core" "/r:$WinFms" `
    "/resource:$Core,Microsoft.Web.WebView2.Core.dll" "/resource:$WinFms,Microsoft.Web.WebView2.WinForms.dll" `
    "/resource:$Loader,WebView2Loader.dll" (Join-Path $Here "AsalAri.cs")
if ($LASTEXITCODE -ne 0) { throw "Compilation failed" }
Remove-Item (Join-Path $Dist "*.dll") -ErrorAction SilentlyContinue

$Shell = New-Object -ComObject WScript.Shell
$Link = $Shell.CreateShortcut((Join-Path ([Environment]::GetFolderPath("Desktop")) "AsalAri.lnk"))
$Link.TargetPath = $Exe
$Link.WorkingDirectory = $Dist
$Link.IconLocation = "$Exe,0"
$Link.Description = "AsalAri Pro - asalarichilik fermasi"
$Link.Save()
Write-Output "Tayyor: $Exe"
