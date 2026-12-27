<#
QA-02 空工程，从本工作树执行。与客户端协调 UBT，Frames 另约 GPU。
  ./Tools/QA/M1/SlatePlay.ps1 -Mode Build
  ./Tools/QA/M1/SlatePlay.ps1 -Mode CPU
  ./Tools/QA/M1/SlatePlay.ps1 -Mode Bare
  ./Tools/QA/M1/SlatePlay.ps1 -Mode Frames

交 CL，专用普通窗口，仅在另行安排的独占时段操作。以下为示例，不由脚本启动。
先验空工程普通窗口。以下命令仅供已排期的 CL 在专用会话执行。
  $Engine = 'D:/Softwares/Epic Game/UE_5.8/Engine'
  $Project = (Resolve-Path ./Saved/QA02/Slate/ExternalHost/QA02Host.uproject).Path
  $Plugin = (Resolve-Path ./Saved/QA02/Slate/Probe/Plugins/SlatePlay/SlatePlay.uplugin).Path
  $Id = [guid]::NewGuid().ToString('N')
  $Log = Join-Path (Split-Path $Project) "Saved/QA02-$Id.log"
  & "$Engine/Binaries/Win64/UnrealEditor.exe" $Project /Engine/Maps/Templates/Template_Default "-Plugin=$Plugin" -EnablePlugins=SlatePlay -QA02Window -QA02CloseBlank "-QA02Slate=$Id" "-abslog=$Log"
主窗可用后最多被动等待 20 秒。确认仍无前台且获准分验后，换新 Id 和 Log 分开记录。
A 仅上述空工程窗口命令再加 -QA02ObserveOnly，禁止自动聚焦及键鼠，查 PLAY_ONLY 和首帧。
B 保持相同插件 DLL，-Mode Frames 独立离屏。两者均不计前台输入成功，不混签。
正式同版由 CL 另设已构建的 $Project，保持默认玩家地图，不改项目、设置、角色或 DLL。
  $Id = [guid]::NewGuid().ToString('N')
  $Log = Join-Path (Split-Path $Project) "Saved/QA02-$Id.log"
  & "$Engine/Binaries/Win64/UnrealEditor.exe" $Project "-Plugin=$Plugin" -EnablePlugins=SlatePlay -QA02Window "-QA02Slate=$Id" "-abslog=$Log"
正式测试仅开制作人指定的新实例，每场单独生成 Id 和 Log。仅支持 Doupo 默认 L_Training 和 TrainingGameMode。
上例为前台专窗。其余类型只替换 -QA02Window 所在参数组，按 CL-12 的 Provenance.ps1 和 index.py 配对。
  前台 -QA02Window                                  -Slate           --slate
  A    -QA02Window -QA02ObserveOnly                 -PlayOnly        --play-only
  B    -RenderOffscreen -unattended -QA02Isolated    -SlateOffscreen  --slate-offscreen
不传地图、-M1、回放、Automation、-game、-nullrhi 或固定帧。离屏参数只适用 B，A 只允许零输入。
禁止 PIE 期间定时退出或强退。前台键鼠仅当前台主窗口无人接管或弹窗时，允许一次内部 Slate 初始聚焦，失焦即停。
仅结束本次 PIE，等待 QA02EndPIE 和 QA02Stopped。QA02CloseBlank 只用于无人操作的空工程。
正式工程默认由 CL 在确认 PIE 结束后正常关闭专用编辑器。仅为获准的一次性实例加 -QA02ExitOwned，
成功、无用户接管或弹窗、地图没换、无未保存地图与内容且 EndPIE 后，才向本实例请求正常关窗。
出现 QA02Hold 或保存提示应保留现场交还。不得自动操作提示。保存完整日志、外置模块版本、A 一张或其余两张原帧与回执。
  $Frames = Join-Path (Split-Path $Project) "Saved/QA02/$Id"
  python -X utf8 -B Tools/QA/M1/index.py --slate $Log --frames $Frames --build $Sha --receipt $BuildJson --params $Params --rig $ReleaseJson --content $Content
按上表替换 --slate。前台单列“正常编辑器 Play，编辑器自动键鼠，非真人”。A/B 不互签，不签普通玩家操作、音画质量或手感。
键盘走 Slate 事件，鼠标直达已聚焦 SViewport 的鼠标事件，不覆盖 OS 指针、桌面命中或其他 UI 拦截。
不带插件参数重新打开即回到默认入口。普通入口另用 --pie，切勿沿用本场。
#>
param(
    [ValidateSet('Build','CPU','Frames','Bare')][string]$Mode='CPU',
    [string]$Engine='D:/Softwares/Epic Game/UE_5.8/Engine'
)
# Isolated blank host only. Never open the player project from this script.
$ErrorActionPreference='Stop'
$Root = (Resolve-Path "$PSScriptRoot/../../..").Path
$Work = Join-Path $Root 'Saved/QA02/Slate'
$HostDir = Join-Path $Work 'Probe'
$Project = Join-Path $HostDir 'QA02Host.uproject'
$Ext = Join-Path $HostDir 'Plugins/SlatePlay'
$Plugin = Join-Path $Ext 'SlatePlay.uplugin'
$Id = [guid]::NewGuid().ToString('N')
New-Item -ItemType Directory -Force $HostDir,$Ext | Out-Null
if ($Mode -eq 'Build') {
    if (!(Test-Path $Project)) {
        '{"FileVersion":3,"EngineAssociation":"5.8","Category":"Tests"}' | Set-Content -Encoding ascii -LiteralPath $Project
    }
    Copy-Item -LiteralPath "$PSScriptRoot/SlatePlay/SlatePlay.uplugin","$PSScriptRoot/SlatePlay/Source" -Destination $Ext -Recurse -Force
    & "$Engine/Build/BatchFiles/Build.bat" UnrealEditor Win64 Development "-Project=$Project" "-Plugin=$Plugin" -NoUBA -NoHotReloadFromIDE -MaxParallelActions=3 "-Log=$Work/Build-$Id.log"
    if ($LASTEXITCODE -or !(Test-Path "$Ext/Binaries/Win64/UnrealEditor-SlatePlay.dll")) { throw "Build failed $Id" }
    return
}
$Clean = Join-Path $Work 'ExternalHost'
New-Item -ItemType Directory -Force $Clean | Out-Null
$Project = Join-Path $Clean 'QA02Host.uproject'
if (!(Test-Path $Project)) { Copy-Item -LiteralPath "$HostDir/QA02Host.uproject" -Destination $Project }
if ((Test-Path "$Clean/Plugins") -or (Get-Content -Raw $Project) -match 'Plugins') { throw 'Host must be clean' }
if (!(Test-Path "$Ext/Binaries/Win64/UnrealEditor-SlatePlay.dll")) { throw 'Build first' }
$Log = Join-Path $Work "$Mode-$Id.log"
$Flags = @('-RenderOffscreen','-unattended','-nosound','-nosplash','-nop4','-NoLiveCoding','-NoRestoreOpenAssets','-windowed','-ResX=1280','-ResY=720','-NoScreenMessages','-NoAnalytics','-NoCrashDialog',"-abslog=$Log")
if ($Mode -ne 'Bare') { $Flags += @("-Plugin=$Plugin",'-EnablePlugins=SlatePlay',"-QA02Slate=$Id",'-QA02OwnHost') }
if ($Mode -ne 'Frames') { $Flags += '-nullrhi' }
if ($Mode -eq 'Bare') { $Flags += '-seconds=10' } # No module, no PIE.
Write-Output "QA02 $Mode log=$Log"
& "$Engine/Binaries/Win64/UnrealEditor-Cmd.exe" $Project /Engine/Maps/Templates/Template_Default @Flags
if ($Mode -eq 'Bare') {
    if ($LASTEXITCODE -or (Select-String -LiteralPath $Log -Pattern 'SlatePlay|QA02Origin|QA02Input|Creating play world package') -or
        !(Select-String -LiteralPath $Log -SimpleMatch 'LogExit: Exiting.')) { throw "Bare regression $Log" }
    return
}
$Raw = Get-Content -Raw -LiteralPath $Log
if (!$Raw.Contains('Mounting External plugin SlatePlay') -or
    $Raw -match 'Fatal error|Unhandled Exception|QA02Unclosed|Assertion failed' -or
    $Raw -notmatch "(?s)QA02Origin id=$Id mode=EditorSlate host=1.*QA02Result id=$Id .*QA02EndPIE id=$Id .*QA02Stopped id=$Id end=1 active=0.*LogExit: Exiting\..*Log file closed,") {
    throw "Missing isolated external module or clean exit $Log"
}
if (!$LASTEXITCODE -and $Mode -eq 'CPU' -and (Select-String -LiteralPath $Log -SimpleMatch "QA02Result id=$Id PIE_ONLY zero_size")) {
    Write-Warning 'NullRHI PIE only. Zero-sized viewports cannot verify inputs or rendering.'
    return
}
if ($LASTEXITCODE -or !(Select-String -LiteralPath $Log -SimpleMatch "QA02Result id=$Id PASS")) { throw "Slate verification failed $Log" }
