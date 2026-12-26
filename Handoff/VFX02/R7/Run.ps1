param(
    [ValidateSet('Prepare','Build','Verify','Preview','Bench','All')]
    [string]$Mode='Prepare',
    [string]$ArtContent=(Join-Path $PSScriptRoot '../../../Content/Doupo'),
    [string]$UE='D:\Softwares\Epic Game\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$source=Resolve-Path -LiteralPath '../../../Content/Doupo/VFX/VFX01'
$local=Join-Path $PSScriptRoot 'Content/Doupo/VFX/VFX01'
New-Item -ItemType Directory -Path $local -Force | Out-Null
foreach($item in Get-ChildItem -LiteralPath $source -Filter *.uasset){
    $dest=Join-Path $local $item.Name
    if(!(Test-Path -LiteralPath $dest)){Copy-Item -LiteralPath $item.FullName -Destination $dest}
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
$proj=Join-Path $PSScriptRoot 'R7Lab.uproject'
$flags=@('-unattended','-nop4','-nosplash','-NoSound','-NoLiveCoding','-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities')
if($Mode -in 'Build','All'){
    & $UE $proj @flags -run=pythonscript -nullrhi -NoShaderCompile "-script=$PWD\build.py" | Out-Null
    if($LASTEXITCODE -or !(Select-String -Quiet -Path Saved/Logs/R7Lab.log -Pattern 'VFX02 airflow built')){throw 'Build failed'}
}
if($Mode -in 'Verify','All'){
    & $UE $proj @flags -run=DataValidation -nullrhi -NoShaderCompile | Out-Null
    if($LASTEXITCODE){throw 'DataValidation failed'}
}
$tests=@{Preview='stage';Bench='bench'}
foreach($test in 'Preview','Bench'){
    if($Mode -notin $test,'All'){continue}
    $file=$tests[$test]
    & $UE $proj @flags -RenderOffscreen -NoRestoreOpenAssets -NoLoadStartupPackages -NoTextureStreaming -windowed -ResX=1280 -ResY=720 -NoScreenMessages "-ExecutePythonScript=$PWD\$file.py" | Out-Null
    $log='Saved/Logs/R7Lab.log'
    if($LASTEXITCODE -or (Select-String -Quiet -Path $log -Pattern 'LogPython: Error|Failed to compile Material|Fatal error')){throw "$test failed, see $log"}
    $hits=@(Select-String -Path $log -Pattern 'VFX02 (shot|bench)')
    if($hits.Count -ne @{Preview=14;Bench=18}[$test]){throw "Incomplete $test"}
    Write-Output "$test passed ($($hits.Count))"
}
if($Mode -eq 'All'){
    python metrics.py
    if($LASTEXITCODE){throw 'Metrics failed'}
}
