param(
    [ValidateSet('Editor','Game')][string]$Target = 'Editor',
    [string]$Log = ''
)
# Local build receipt. Match the measured module to a plain Play run.
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Output = Join-Path $Root 'Saved/M1'
$Inputs = 'Source','Config','data/combat_params.json','Tools/Training','Tools/VFX/VFX03/TrainingFX.h','Content/Doupo','Doupo.uproject'
$Build = git -C $Root rev-parse HEAD
if ($LASTEXITCODE -or $Build -notmatch '^[a-f0-9]{40}$') { throw 'No local Git revision' }
$Changes = @(git -C $Root status --porcelain --untracked-files=all -- @Inputs)
if ($LASTEXITCODE) { throw 'Runtime working tree cannot be verified' }
$Name = if ($Target -eq 'Editor') { 'UnrealEditor-Doupo.dll' } else { 'Doupo.exe' }
$Binary = Join-Path $Root "Binaries/Win64/$Name"
$MD5 = (Get-FileHash -LiteralPath $Binary -Algorithm MD5).Hash
$Config = (Get-FileHash -LiteralPath "$Root/data/combat_params.json" -Algorithm MD5).Hash
$Manifest = [ordered]@{}
foreach ($Path in ('Content/Doupo','Config/Training/C3','data/combat_params.json')) {
    foreach ($File in (Get-ChildItem -File -Recurse -LiteralPath (Join-Path $Root $Path) | Sort-Object FullName)) {
        if ($File.Name -eq 'checks.bin' -or $File.Extension -notin '.json','.bin','.uasset','.umap') { continue }
        $Key = $File.FullName.Substring($Root.Length+1).Replace('\','/')
        if ($Key -match '/Trials/') { throw "Found trial in production directory $Key" }
        $Manifest[$Key] = (Get-FileHash -LiteralPath $File.FullName -Algorithm SHA256).Hash
    }
}
$MatchRun = ''
if ($Log) {
    $MatchesFound = @(Select-String -LiteralPath $Log -Pattern "M1Binary run=([a-f0-9]+) md5=$MD5 .*module=$([regex]::Escape($Name))")
    if (!$MatchesFound -or !(Select-String -LiteralPath $Log -Pattern "M1HillCourt .*md5=$Config")) {
        throw 'Module/configuration differs from the run'
    }
    $MatchRun = @($MatchesFound | ForEach-Object { $_.Matches[0].Groups[1].Value })
}
New-Item -ItemType Directory -Force $Output | Out-Null
$Receipt = Join-Path $Output ("Receipt-{0}-{1}.json" -f $Target,[guid]::NewGuid().ToString('N'))
[ordered]@{
    observedHead=$Build; changes=$Changes; target=$Target; module=$Name
    sha256=(Get-FileHash -LiteralPath $Binary -Algorithm SHA256).Hash
    md5=$MD5; paramsMD5=$Config; runs=$MatchRun; files=$Manifest
    measuredUtc=[datetime]::UtcNow.ToString('o')
} | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $Receipt -Encoding UTF8
Write-Output "M1Receipt observed=$Build dirty=$([int]($Changes.Count -gt 0)) md5=$MD5 files=$($Manifest.Count) path=$Receipt"
