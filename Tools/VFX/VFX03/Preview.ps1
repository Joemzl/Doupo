param([Parameter(Mandatory)][string]$EditorCmd)
$ErrorActionPreference='Stop'
$lab=(Resolve-Path "$PSScriptRoot/../../../Handoff/VFX03/Preview").Path
$ue=(Resolve-Path -LiteralPath $EditorCmd).Path
$flags=@('-WaitMutex','-unattended','-nop4','-nosplash','-NoSound','-NoLiveCoding','-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities','-RenderOffscreen','-NoRestoreOpenAssets','-NoLoadStartupPackages','-NoTextureStreaming','-windowed','-ResX=1280','-ResY=720','-NoScreenMessages')
Push-Location -LiteralPath $lab
try {
    foreach($script in 'stage','bench','record'){
        & $ue "$lab/VFX03Lab.uproject" @flags "-ExecutePythonScript=$PSScriptRoot/$script.py" | Out-Null
        $log='Saved/Logs/VFX03Lab.log'
        if($LASTEXITCODE -or (Select-String -Quiet -LiteralPath $log -Pattern 'LogPython: Error|Failed to compile Material|Fatal error')){throw "$script failed"}
        $hits=@(Select-String -LiteralPath $log -Pattern 'VFX03 (shot|bench)')
        if($hits.Count -ne @{stage=28;bench=18;record=74}[$script]){throw "Incomplete $script"}
    }
    python -B "$PSScriptRoot/metrics.py"
    if($LASTEXITCODE){throw 'Metrics failed'}
    # End on the fixed-distance Blocked pair. Do not show the reel generator's default arrival position.
    foreach($i in 70..74){
        $source=if($i -le 71){'../Shots/17_Pull_Travel.png'}else{'../Shots/18_Blocked_Off.png'}
        Copy-Item -LiteralPath $source -Destination ('Saved/Reel/{0:D4}.png' -f $i)
    }
    ffmpeg -v error -y -framerate 15/2 -start_number 1 -i 'Saved/Reel/%04d.png' -frames:v 296 -an -vf fps=30 -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart ../VFX03.mp4
    if($LASTEXITCODE){throw 'Encoding failed'}
} finally { Pop-Location }
