param(
    [switch]$Release
)

$ErrorActionPreference = "Stop"

New-Item -ItemType Directory -Force -Path "D:\android\temp" | Out-Null

$env:TEMP = "D:\android\temp"
$env:TMP = "D:\android\temp"
$env:CARGO_BUILD_JOBS = "1"
$env:LIBRARY_PATH = "D:\rust\rustup\toolchains\stable-x86_64-pc-windows-gnu\lib\rustlib\x86_64-pc-windows-gnu\lib\self-contained"
$env:GRADLE_USER_HOME = "D:\android\.gradle"
$env:JAVA_HOME = "D:\android\jdk17"
$env:ANDROID_HOME = "D:\android\sdk"
$env:ANDROID_SDK_ROOT = "D:\android\sdk"
$env:NDK_HOME = "D:\android\sdk\ndk\27.2.12479018"
$env:RUSTUP_HOME = "D:\rust\rustup"
$env:CARGO_HOME = "D:\rust\cargo"

$ndkBin = "$env:NDK_HOME\toolchains\llvm\prebuilt\windows-x86_64\bin"
$env:CC_aarch64_linux_android = "$ndkBin\aarch64-linux-android24-clang.cmd"
$env:CXX_aarch64_linux_android = "$ndkBin\aarch64-linux-android24-clang++.cmd"
$env:AR_aarch64_linux_android = "$ndkBin\llvm-ar.exe"
$env:CARGO_TARGET_AARCH64_LINUX_ANDROID_LINKER = "$ndkBin\aarch64-linux-android24-clang.cmd"

$env:PATH = "$ndkBin;D:\rust\mingw\bin;D:\rust\cargo\bin;D:\android\jdk17\bin;D:\android\sdk\platform-tools;$env:PATH"

$androidDir = Join-Path $PSScriptRoot "src-tauri\gen\android"
$jniDir = Join-Path $androidDir "app\src\main\jniLibs\arm64-v8a"
$soSrc = Join-Path $PSScriptRoot "src-tauri\target\aarch64-linux-android\release\libaetherbot_lib.so"

# Stop any lingering Gradle daemon first so Cargo has maximum RAM
if (Test-Path (Join-Path $androidDir "gradlew.bat")) {
    Push-Location $androidDir
    & .\gradlew.bat --stop | Out-Null
    Pop-Location
}

Write-Host "[1/3] Building frontend (vite build)..." -ForegroundColor Cyan
Set-Location $PSScriptRoot
npm run build
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[2/3] Building Rust Android library (aarch64 release, low-memory mode)..." -ForegroundColor Cyan
Set-Location (Join-Path $PSScriptRoot "src-tauri")
cargo build --package aetherbot --target aarch64-linux-android --features "tauri/custom-protocol" --lib --release
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

New-Item -ItemType Directory -Force -Path $jniDir | Out-Null
Copy-Item $soSrc (Join-Path $jniDir "libaetherbot_lib.so") -Force

Write-Host "[3/3] Packaging APK with Gradle (no-daemon, skipping duplicate Rust build)..." -ForegroundColor Cyan
Set-Location $androidDir
if ($Release) {
    & .\gradlew.bat assembleArm64Release --no-daemon -x rustBuildArm64Release --console=plain
} else {
    & .\gradlew.bat assembleArm64Debug --no-daemon -x rustBuildArm64Debug --console=plain
}
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "`nAPK build finished! Output files:" -ForegroundColor Green
Get-ChildItem (Join-Path $androidDir "app\build\outputs\apk") -Recurse -Filter "*.apk" |
    Select-Object FullName, @{n="SizeMB";e={[math]::Round($_.Length/1MB, 2)}} |
    Format-Table -AutoSize
