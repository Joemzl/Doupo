# From this task's root. Outputs remain in Saved/Studio.
param([string]$UE='D:/Softwares/Epic Game/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',
      [string]$Blender='D:/Softwares/blender/blender.exe')
$ErrorActionPreference='Stop'
$src=$PSScriptRoot
$root=(Get-Item -LiteralPath $src).Parent.Parent.Parent.Parent.Parent.FullName
Set-Location -LiteralPath $root
if(-not (Test-Path -LiteralPath Doupo.uproject)){throw 'Wrong root'}
if(Test-Path -LiteralPath Saved/Studio){throw 'Use a clean worktree. Existing Studio files kept.'}
New-Item -ItemType Directory -Path Saved/Studio/Content | Out-Null
'{"FileVersion":3,"EngineAssociation":"5.8"}' | Set-Content Saved/Studio/Studio.uproject
$qy='Content/Doupo/Characters/XiaoYan/Teen/QingYi'
$main=$root
if(-not (Test-Path "$main/$qy/SK_XiaoYan_Teen_QingYi.uasset")){
    $main=(Get-Item -LiteralPath $root).Parent.Parent.Parent.FullName
}
$stage="Saved/Studio/$qy"
New-Item -ItemType Directory -Force $stage | Out-Null
foreach ($name in 'SK_XiaoYan_Teen_QingYi','SK_XiaoYan_Teen_QingYi_Skeleton','M_QY_Palette','A_QY_Idle','A_QY_Punch1','A_QY_Burst','A_QY_Pull') {
    Copy-Item -LiteralPath "$main/$qy/$name.uasset" -Destination $stage
}
Get-ChildItem $stage -File | ForEach-Object { "$($_.Name) $((Get-FileHash $_.FullName).Hash)" } | Set-Content Saved/Studio/qy.txt
foreach($script in 'textures','geometry','qa'){
    python -B "$src/$script.py"
    if($LASTEXITCODE){throw $script}
}
& $Blender -b --factory-startup -t 4 --python-exit-code 1 -P "$src/readback.py"
if($LASTEXITCODE){throw 'Blender'}
$flags=@("$root/Saved/Studio/Studio.uproject",'-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities','-unattended','-nop4','-nosplash','-NoSound','-NoLiveCoding','-NoRestoreOpenAssets','-NoLoadStartupPackages')
& $UE @flags -run=pythonscript -nullrhi -NoShaderCompile "-script=$src/build.py" > Saved/Build.txt 2>&1
if($LASTEXITCODE){throw 'Build'}
& $UE @flags -RenderOffscreen -NoTextureStreaming -windowed -ResX=1600 -ResY=900 -NoScreenMessages "-ExecutePythonScript=$src/capture.py" > Saved/Capture.txt 2>&1
if($LASTEXITCODE -or (Get-ChildItem Saved/Studio/Shots/*.png).Count -ne 15){throw 'Capture'}
python -B "$src/compare.py"
if($LASTEXITCODE){throw 'Image comparison'}
& $ue @flags -run=pythonscript -nullrhi -NoShaderCompile "-script=$src/probe.py" > Saved/Probe.txt 2>&1
if($LASTEXITCODE){Get-Content Saved/Probe.txt -Tail 12; throw 'probe'}
if(-not (Select-String -Path Saved/Probe.txt -Pattern 'Success - 0 error')){throw 'Probe failed'}
& $ue @flags /Game/Probe -game -RenderOffscreen -windowed -ResX=1600 -ResY=900 -NoScreenMessages -NoVSync -benchmark -fps=60 -benchmarkseconds=16 '-ExecCmds=r.VSync 0,t.MaxFPS 0,r.ScreenPercentage 100,csvprofile frames=840' > Saved/Perf.txt 2>&1
Get-ChildItem Saved/Studio/Saved/Profiling -Recurse -File | ForEach-Object FullName
python -B "$src/stats.py"
if($LASTEXITCODE){throw 'Profile'}
