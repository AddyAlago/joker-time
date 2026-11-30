param(
    [Parameter(Mandatory=$true)][string]$Serial,
    [switch]$Activate
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$sdkRoot = if ($env:ANDROID_HOME) { $env:ANDROID_HOME } else { Join-Path $env:LOCALAPPDATA 'Android/Sdk' }
$adb = Join-Path $sdkRoot 'platform-tools/adb.exe'
$apk = Join-Path $projectRoot 'artifacts/joker-time-debug.apk'
if (-not (Test-Path -LiteralPath $apk)) { throw 'Build first with: python tools/build.py' }
& $adb -s $Serial get-state
if ($LASTEXITCODE -ne 0) { throw 'Pair/connect the named watch with adb first.' }
& $adb -s $Serial install --no-incremental -r $apk
if ($LASTEXITCODE -ne 0) { throw 'Watch face installation failed.' }
if ($Activate) {
    & $adb -s $Serial shell am broadcast -a com.google.android.wearable.app.DEBUG_SURFACE --es operation set-watchface --es watchFaceId dev.addyalago.jokertime
    if ($LASTEXITCODE -ne 0) { throw 'Installed, but automatic activation failed. Select Joker Time on the watch.' }
}
Write-Output 'Installed Joker Time. Long-press the watch face to select it and customize complications.'
