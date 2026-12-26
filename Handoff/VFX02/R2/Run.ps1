param(
    [ValidateSet('Prepare','Verify','Preview','Replay','Bench','All')]
    [string]$Mode='Prepare',
    [string]$ArtContent=(Join-Path $PSScriptRoot '../../../Content/Doupo'),
    [string]$UE='D:\Softwares\Epic Game\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$source=Resolve-Path -LiteralPath '../../../Content/Doupo/VFX/VFX01'
$local=Join-Path $PSScriptRoot 'Content/Doupo/VFX/VFX01'
$hashes=(Get-Content -Raw verification.json | ConvertFrom-Json).sha256
New-Item -ItemType Directory -Path $local -Force | Out-Null
foreach($asset in $hashes.PSObject.Properties){
    if($asset.Name -notmatch '^(M|NS)_[A-Za-z]+\.uasset$'){throw 'Unexpected asset name'}
    $original=Join-Path $source $asset.Name
    $dest=Join-Path $local $asset.Name
    if((Get-FileHash -LiteralPath $original).Hash -ne $asset.Value){throw "Check LFS/version: $original"}
    if(Test-Path -LiteralPath $dest){
        if((Get-FileHash -LiteralPath $dest).Hash -ne $asset.Value){throw "Local edit detected: $dest"}
    }else{Copy-Item -LiteralPath $original -Destination $dest}
}
foreach($part in 'Characters/XiaoYan/Teen/QingYi','Environments/XiaoFamily/HillCourt/Moonlit'){
    $local=Join-Path $PSScriptRoot "Content/Doupo/$part"
    New-Item -ItemType Directory -Force -Path $local | Out-Null
    $from=Join-Path $ArtContent $part
    foreach($item in Get-ChildItem -LiteralPath $from -File){
        if($item.Extension -notin @('.umap','.uasset')){continue}
        $dest=Join-Path $local $item.Name
        if(Test-Path -LiteralPath $dest){
            if((Get-FileHash $dest).Hash -ne (Get-FileHash $item.FullName).Hash){throw "Preview version mismatch: $dest"}
        }else{Copy-Item -LiteralPath $item.FullName -Destination $dest}
    }
}
if($Mode -eq 'Prepare'){return}
$proj=Join-Path $PSScriptRoot 'R2Lab.uproject'
$flags=@('-unattended','-nop4','-nosplash','-NoSound','-NoLiveCoding','-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities')
if($Mode -in 'Verify','All'){
    & $UE $proj @flags -run=DataValidation -nullrhi -NoShaderCompile | Out-Null
    if($LASTEXITCODE){throw 'DataValidation failed'}
    & $UE $proj @flags -run=pythonscript -nullrhi -NoShaderCompile "-script=$PWD\probe.py" | Out-Null
    if($LASTEXITCODE -or !(Select-String -Quiet -Path Saved/Logs/R2Lab.log -Pattern 'VFX02 readback passed')){throw 'Readback failed'}
}
$tests=@{Preview='stage';Replay='replay';Bench='bench'}
foreach($test in 'Preview','Replay','Bench'){
    if($Mode -notin $test,'All'){continue}
    $file=$tests[$test]
    & $UE $proj @flags -RenderOffscreen -NoRestoreOpenAssets -NoLoadStartupPackages -NoTextureStreaming -windowed -ResX=1280 -ResY=720 -NoScreenMessages "-ExecutePythonScript=$PWD\$file.py" | Out-Null
    $log='Saved/Logs/R2Lab.log'
    if($LASTEXITCODE -or (Select-String -Quiet -Path $log -Pattern 'LogPython: Error|Failed to compile Material|Fatal error')){throw "$test failed, see $log"}
    $hits=@(Select-String -Path $log -Pattern 'VFX02 (shot|bench|replay passed)')
    if($hits.Count -ne @{Preview=22;Replay=1;Bench=18}[$test]){throw "Incomplete $test"}
    Write-Output "$test passed ($($hits.Count))"
}
if($Mode -eq 'All'){
    python metrics.py
    if($LASTEXITCODE){throw 'Metrics failed'}
}
