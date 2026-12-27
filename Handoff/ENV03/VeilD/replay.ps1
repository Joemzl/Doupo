# PowerShell 7. Local scratch only. Supply the CL-12 FitA copy, not a project root.
param(
    [Parameter(Mandatory)][string]$EditorCmd,
    [Parameter(Mandatory)][string]$FitA
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/../../..").Path
$lab = "$root/Saved/ENV03/VeilD_Check/Lab"
if (Test-Path -LiteralPath $lab) { throw "Use a fresh scratch tree. $lab already exists." }
$ue = (Resolve-Path -LiteralPath $EditorCmd).Path
$src = (Resolve-Path -LiteralPath $FitA).Path
$manifest = Get-Content -LiteralPath "$root/Handoff/ENV03/UE08/Moonlit.sha256"
if ($manifest.Count -ne 35) { throw 'Expected 35 entries' }
function Confirm-MoonlitCopy([string]$Base) {
    foreach ($line in $manifest) {
        $hash,$path = $line -split '  ',2
        if ((Get-FileHash -LiteralPath "$Base/$path").Hash -ne $hash) { throw $path }
    }
}
Confirm-MoonlitCopy $root
$tr = 'Content/Doupo/Characters/XiaoYan/Teen/QingYi/Trials'
$parts = @('FitA_v01/A_QY_Idle','FitA_v01/SK_QY_FitA_Skeleton','FitA_v01/M_FitA_Head',
    'FitA_v01/M_FitA_Cloth','FitA_v01/M_FitA_Detail','FitA_v01/T_FitA_Cloth',
    'FitA_v01/T_FitA_Head','FitB_v03/SK_QY_FitB03f')
foreach ($key in $parts) {
    if (!(Test-Path -LiteralPath "$src/$tr/$key.uasset")) { throw $key }
}
$d = 'Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit'
New-Item -ItemType Directory -Path "$lab/$d","$lab/$tr/FitA_v01","$lab/$tr/FitB_v03" -Force | Out-Null
foreach ($key in $parts) {
    Copy-Item -LiteralPath "$src/$tr/$key.uasset" -Destination "$lab/$tr/$key.uasset"
}
foreach ($line in $manifest) {
    $hash,$path = $line -split '  ',2
    Copy-Item -LiteralPath "$root/$path" -Destination "$lab/$path"
}
$proj = "$lab/Stage.uproject"
'{"FileVersion":3,"EngineAssociation":"5.8"}' | Set-Content -LiteralPath $proj -Encoding utf8NoBOM
$scriptpath = (Resolve-Path "$PSScriptRoot/preview.py").Path
$args1=@(('"{0}"' -f $proj),'-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities','-NoEOS','-NoEpicPortal','-NoEditorAnalytics','-NoAnalytics','-NoCrashDialog','-ini:Engine:[HTTP]:bUseNullHttp=True,[HTTP]:bEnableHttp=False','-DisablePlugins=UdpMessaging,TcpMessaging,AndroidFileServer','-unattended','-nop4','-nosplash','-NoSound','-NoLiveCoding','-NoRestoreOpenAssets','-RenderOffscreen','-ResX=1280','-ResY=720','-windowed','-NoLoadStartupPackages',('-ExecCmds="py {0}"' -f $scriptpath))
$gpu=@(Get-CimInstance Win32_Process -Filter "Name='UnrealEditor-Cmd.exe' OR Name='UnrealEditor.exe'" | Where-Object { $_.CommandLine -notmatch '-nullrhi' })
if ($gpu.Count -gt 0) { throw 'GPU in use' }
$process=Start-Process -FilePath $ue -ArgumentList $args1 -WindowStyle Hidden -PassThru -Wait -WorkingDirectory (Resolve-Path $lab).Path
$log = Get-Content -LiteralPath "$lab/Saved/Logs/Stage.log" -Raw
if ($process.ExitCode -ne 0 -or $log -notmatch 'VEIL COMPLETE' -or
    $log -match 'LogEOSSDK:|LogPython: Error|Failed to compile Material|LogShaderCompilers: Error') {
    throw "Check $lab/Saved/Logs/Stage.log"
}
Confirm-MoonlitCopy $root
Confirm-MoonlitCopy $lab
Get-FileHash -LiteralPath "$lab/$d/M_TrainingTarget_Veil.uasset","$lab/Shots/Hold_D074.png","$lab/Shots/Hold_O.png"
