# Only run during a producer-assigned UE window. No export to production.
param([Parameter(Mandatory)][string]$EditorCmd)
$ErrorActionPreference='Stop'
$lab=(Resolve-Path "$PSScriptRoot/../../../Handoff/VFX03/Preview").Path
$ue=(Resolve-Path -LiteralPath $EditorCmd).Path
if((Split-Path $ue -Leaf) -ne 'UnrealEditor-Cmd.exe'){throw 'Expected UE 5.8 commandlet executable'}
python -B "$PSScriptRoot/check.py"
if($LASTEXITCODE){throw 'Check LFS sources'}
$flags=@('-WaitMutex','-unattended','-nop4','-nosplash','-NoSound','-NoLiveCoding','-NullRHI','-NoShaderCompile','-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities')
Push-Location -LiteralPath $lab
try {
    foreach($item in 'build','probe'){
        & $ue "$lab/VFX03Lab.uproject" @flags -run=pythonscript "-script=$PSScriptRoot\$item.py" | Out-Null
        $marker=if($item -eq 'build'){'VFX03 candidate authored'}else{'VFX03 readback passed'}
        if($LASTEXITCODE -or !(Select-String -Quiet -LiteralPath "$lab/Saved/Logs/VFX03Lab.log" -Pattern $marker)){
            throw "$item failed, see Saved/Logs/VFX03Lab.log"
        }
    }
    & $ue "$lab/VFX03Lab.uproject" @flags -run=DataValidation | Out-Null
    if($LASTEXITCODE){throw 'DataValidation failed'}
} finally { Pop-Location }
