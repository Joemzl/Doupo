# Run from this checkout. Archive only fresh output, keeping the previous run.
param([switch]$ReuseBuild, [switch]$FitB03f, [switch]$Render, [switch]$Movies, [switch]$Fixture, [switch]$FitA)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Id = git -C $Root rev-parse HEAD
if (!$Id -or (git -C $Root status --porcelain -- Source Config data/combat_params.json Tools/VFX/VFX03/TrainingFX.h Tools/Training Doupo.uproject Content/Doupo)) {
    throw 'Commit or isolate the candidate before collecting QA evidence.'
}
$Output = Join-Path $Root ("Saved/CL12/{0}/{1}" -f $Id.Substring(0,7),(Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item $Output -ItemType Directory | Out-Null
$Saved = Join-Path $Root 'Saved/M1'
$Proof = & "$PSScriptRoot/Provenance.ps1" -Target Editor -Inspect -Build:(!$ReuseBuild)
if ($Proof.changes.Count -or $Proof.build -ne $Id -or $Proof.id -notmatch '^[0-9a-f]{32}$') { throw 'Invalid build proof' }
$BuildBase = Join-Path $Saved "Build-$($Proof.id)"
if ($Proof.buildLog -ne "$BuildBase.log" -or !(Test-Path -LiteralPath $Proof.buildLog -PathType Leaf) -or
    (Get-FileHash -LiteralPath "$BuildBase.json").Hash -ne (Get-FileHash -LiteralPath "$Saved/Build-Editor.json").Hash) {
    throw 'Missing or mismatched build record'
}
Copy-Item -LiteralPath $Proof.buildLog,"$BuildBase.json" -Destination $Output
function Invoke-TrainingCheck([string]$Mode, [int]$Hz, [string]$Label, [hashtable]$Options) {
    if ((git -C $Root rev-parse HEAD) -ne $Id) { throw 'Candidate changed during collection' }
    $Start = Get-Date
    if ($FitB03f) { $Options += @{FitB03f=$true; Circle=$true; PassSide=$true; Rim=$true} }
    & "$PSScriptRoot/Training.ps1" -Mode $Mode -FPS $Hz -Fixture:$Fixture -FitA:$FitA @Options | Tee-Object "$Output/$Label.txt" | Select-Object -Last 2
    $Token = @(Select-String -LiteralPath "$Output/$Label.txt" -Pattern '^M1Invocation run=([0-9a-f]{32}) ')
    if ($Token.Count -ne 1) { throw "Invalid invocation: $Label" }
    $Invocation=$Token[0].Matches[0].Groups[1].Value
    $Actual=Get-Item -LiteralPath "$Saved/$Mode-$Hz-$Invocation.log"
    if ($Actual.LastWriteTime -lt $Start -or !(Select-String -LiteralPath $Actual.FullName -Pattern "^LogInit: Command Line: .* -M1Receipt=$($Proof.id) .* -M1RunId=$Invocation ")) {
        throw "Wrong build or run: $Label"
    }
    Copy-Item -LiteralPath $Actual.FullName -Destination "$Output/$Label.log"
    if ($Mode -eq 'Movie') {
        $Run = (Select-String -Path "$Output/$Label.log" -Pattern 'M1Run build=\w+ run=(\w+)').Matches[0].Groups[1].Value
        Copy-Item -LiteralPath "$Saved/Movie-$Hz-$Run.mp4" -Destination $Output
    }
    if ($Mode -in 'Court','Shots') {
        New-Item "$Output/$Label" -ItemType Directory | Out-Null
        Get-ChildItem "$Saved/Shots/M1_*.png" | Where-Object LastWriteTime -ge $Start | Copy-Item -Destination "$Output/$Label"
    }
}
Write-Output $Output
Invoke-TrainingCheck Tests 30 Automation @{}
Invoke-TrainingCheck Tests 30 EnglishCI @{EnglishCI=$true}
foreach ($Hz in 30,60) {
    foreach ($Mode in 'Replay','Motion') {
        Invoke-TrainingCheck $Mode $Hz "$Mode-$Hz" @{Trace=$true}
    }
    if ($Movies) { Invoke-TrainingCheck Movie $Hz "Movie-$Hz" @{Trace=$true; Width=960; Height=540; AudioProbe=$true} }
}
if ($Render) {
    Invoke-TrainingCheck Shots 30 Small @{Trace=$true; Width=960; Height=540; AudioProbe=$true}
    Invoke-TrainingCheck Shots 60 NoFX @{Trace=$true; NoFX=$true}
    foreach ($X in 45,90) {
        Invoke-TrainingCheck Court 30 "Court-$X" @{Feedback=$true; Shoulder=$X; Width=1920; Height=1080; AudioProbe=$true}
    }
    Invoke-TrainingCheck Profile 60 Profile @{Trace=$true; Width=1920; Height=1080}
}
python -I "$PSScriptRoot/verify.py" $Output $Id
if ($LASTEXITCODE) { throw "QA evidence failed: $Output" }
Write-Output $Output
