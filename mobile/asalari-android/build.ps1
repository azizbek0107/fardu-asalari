# Builds the AsalAri Android app (a full-screen WebView over the CRM) as an APK. It opens the cloud server
# (-Url, default https://asalari.onrender.com/); -Url http://localhost:5190/ uses this computer over USB.
# With -Install it also installs it on the phone connected by USB (and for localhost runs adb reverse).
# Uses only the Android SDK and the Java that ships with Android Studio.
#
#   powershell -ExecutionPolicy Bypass -File mobile\asalari-android\build.ps1 [-Install] [-Inspectable] [-Url <url>]
#
# -Inspectable lets automated tests drive the WebView from the computer (chrome://inspect).
param([switch]$Install, [switch]$Inspectable, [string]$Url = "https://asalari.onrender.com/")
if (-not $Url.EndsWith("/")) { $Url += "/" }
$ErrorActionPreference = "Stop"
$Here  = $PSScriptRoot
$Root  = Resolve-Path (Join-Path $Here "..\..")
$Sdk   = Join-Path $env:LOCALAPPDATA "Android\Sdk"
$Tools = Get-ChildItem (Join-Path $Sdk "build-tools") -Directory | Sort-Object { [version]($_.Name -replace '[^0-9.]', '') } | Select-Object -Last 1
$Jar   = Join-Path $Sdk "platforms\android-36\android.jar"
$Adb   = Join-Path $Sdk "platform-tools\adb.exe"
$Jdk   = if ($env:JAVA_HOME) { $env:JAVA_HOME } else { "C:\Program Files\Android\Android Studio\jbr" }
$env:PATH = "$Jdk\bin;$env:PATH"   # apksigner.bat and d8.bat need java on PATH

$Out = Join-Path $Here "build"
Remove-Item $Out -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force "$Out\gen", "$Out\classes", "$Out\dex", "$Out\src" | Out-Null

function Invoke-Tool([string]$Exe, [string[]]$Arguments) {
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$(Split-Path $Exe -Leaf) failed ($LASTEXITCODE)" }
}

# 1. Launcher icons, drawn by desktop\make_icon.py (the same honeycomb as the Windows app).
Copy-Item (Join-Path $Here "res") "$Out\res-src" -Recurse
$icons = @{ "mdpi" = 48; "hdpi" = 72; "xhdpi" = 96; "xxhdpi" = 144; "xxxhdpi" = 192 }
$py = "import sys; sys.path.insert(0, r'$Root\desktop'); import make_icon as m`n"
foreach ($d in $icons.Keys) {
    New-Item -ItemType Directory -Force "$Out\res-src\mipmap-$d" | Out-Null
    $py += "open(r'$Out\res-src\mipmap-$d\ic_launcher.png','wb').write(m.render($($icons[$d])))`n"
}
$py | python -
if ($LASTEXITCODE -ne 0) { throw "icons failed" }

# 2. Resources and manifest.
Invoke-Tool "$($Tools.FullName)\aapt2.exe" @("compile", "--dir", "$Out\res-src", "-o", "$Out\res.zip")
Invoke-Tool "$($Tools.FullName)\aapt2.exe" @("link", "-o", "$Out\unsigned.apk", "-I", $Jar, "--manifest", "$Here\AndroidManifest.xml",
    "--java", "$Out\gen", "--min-sdk-version", "24", "--target-sdk-version", "36", "$Out\res.zip")

# 3. Java -> classes -> dex. BuildFlags is rewritten in the build copy only.
Copy-Item "$Here\src\*" "$Out\src" -Recurse
$flags = Get-ChildItem "$Out\src" -Recurse -Filter BuildFlags.java | Select-Object -First 1
$text = (Get-Content $flags.FullName -Raw) -replace 'URL = "[^"]*"', "URL = `"$Url`""
if ($Inspectable) { $text = $text.Replace("INSPECTABLE = false", "INSPECTABLE = true") }
$text | Set-Content $flags.FullName -Encoding ascii
$sources = @(Get-ChildItem "$Out\src", "$Out\gen" -Recurse -Filter *.java | ForEach-Object FullName)
Invoke-Tool "$Jdk\bin\javac.exe" (@("-nowarn", "--release", "11", "-classpath", $Jar, "-d", "$Out\classes") + $sources)
$classes = @(Get-ChildItem "$Out\classes" -Recurse -Filter *.class | ForEach-Object FullName)
Invoke-Tool "$($Tools.FullName)\d8.bat" (@("--lib", $Jar, "--min-api", "24", "--output", "$Out\dex") + $classes)

# 4. Put classes.dex into the APK, align, sign with a local key.
@"
import zipfile
with zipfile.ZipFile(r'$Out\unsigned.apk', 'a') as z:
    z.write(r'$Out\dex\classes.dex', 'classes.dex')
"@ | python -
Invoke-Tool "$($Tools.FullName)\zipalign.exe" @("-f", "-p", "4", "$Out\unsigned.apk", "$Out\aligned.apk")
$KeyDir = Join-Path $env:USERPROFILE ".asalari"
New-Item -ItemType Directory -Force $KeyDir | Out-Null
$Key = Join-Path $KeyDir "android.keystore"
if (-not (Test-Path $Key)) {
    Invoke-Tool "$Jdk\bin\keytool.exe" @("-genkeypair", "-keystore", $Key, "-storepass", "android", "-keypass", "android",
        "-alias", "asalari", "-keyalg", "RSA", "-keysize", "2048", "-validity", "10000", "-dname", "CN=AsalAri Pro")
}
$Apk = Join-Path $Out "AsalAri.apk"
Invoke-Tool "$($Tools.FullName)\apksigner.bat" @("sign", "--ks", $Key, "--ks-pass", "pass:android", "--out", $Apk, "$Out\aligned.apk")
Write-Output "APK: $Apk  ($Url)"

if ($Install) {
    Invoke-Tool $Adb @("install", "-r", $Apk)
    if ($Url.StartsWith("http://localhost")) { Invoke-Tool $Adb @("reverse", "tcp:5190", "tcp:5190") }
    Invoke-Tool $Adb @("shell", "am", "start", "-n", "uz.asalari.app/.MainActivity")
    Write-Output "Telefonga o'rnatildi va ochildi."
}
