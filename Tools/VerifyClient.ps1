param(
    [Parameter(Mandatory)][string]$Engine,
    [switch]$Build
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Project = Join-Path $Root 'Doupo.uproject'
$Editor = Join-Path $Engine 'Binaries/Win64/UnrealEditor-Cmd.exe'
$Logs = Join-Path $Root 'Saved/ClientChecks'
New-Item -ItemType Directory -Path $Logs -Force | Out-Null

if ($Build) {
    $Builder = Join-Path $Engine 'Build/BatchFiles/Build.bat'
    & $Builder DoupoEditor Win64 Development "-Project=$Project" -WaitMutex -NoHotReloadFromIDE
    if ($LASTEXITCODE -ne 0) { throw 'DoupoEditor build failed' }
}

$Log = Join-Path $Logs 'Core.log'
& $Editor $Project -unattended -NoSplash -NoLiveCoding -nosound -nop4 -nullrhi -stdout -FullStdOutLogOutput `
    '-ExecCmds=Automation RunTests Doupo.Core' '-TestExit=Automation Test Queue Empty' |
    Set-Content -LiteralPath $Log -Encoding utf8
if ($LASTEXITCODE -ne 0) { throw "UE failed, see $Log" }
$Results = @(Select-String -LiteralPath $Log -SimpleMatch 'Test Completed. Result=')
if (!($Results.Line -match 'Result=\{Success\}.*Path=\{Doupo\.Core\.CombatRules\}') -or
    ($Results.Line -notmatch 'Result=\{Success\}')) {
    throw "Required test missing or failed, see $Log"
}
$Results.Line
