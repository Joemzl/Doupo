param(
    [ValidateSet('Editor','Game')][string]$Target = 'Editor',
    [string]$Log = '',
    [string]$Run = '',
    [switch]$Build,
    [switch]$Inspect,
    [switch]$Slate,
    [switch]$PlayOnly,
    [switch]$SlateOffscreen,
    [string]$Engine = 'D:\Softwares\Epic Game\UE_5.8\Engine'
)
# Only a successful build can issue a receipt. A session always binds one run.
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Out = Join-Path $Root 'Saved/M1'
$Inputs = 'Source','Config','data/combat_params.json','Tools/Training','Tools/VFX/VFX03/TrainingFX.h','Content/Doupo','Doupo.uproject'
$Name = if ($Target -eq 'Editor') { 'UnrealEditor-Doupo.dll' } else { 'Doupo.exe' }
$Binary = Join-Path $Root "Binaries/Win64/$Name"
$Latest = Join-Path $Out "Build-$Target.json"
function Get-TrainingInputs {
    $Head = git -C $Root rev-parse HEAD
    if ($LASTEXITCODE -or $Head -notmatch '^[a-f0-9]{40}$') { throw 'No local Git revision' }
    $Changes = @(git -C $Root status --porcelain --untracked-files=all -- @Inputs)
    if ($LASTEXITCODE) { throw 'Cannot verify runtime changes' }
    $Files = [ordered]@{}
    foreach ($Path in $Inputs) {
        foreach ($File in (Get-ChildItem -File -Recurse -LiteralPath (Join-Path $Root $Path) | Sort-Object FullName)) {
            $Key = $File.FullName.Substring($Root.Length+1).Replace('\','/')
            if ($Key -match 'Content/Doupo/.*/Trials/') { throw "Trial in production directory $Key" }
            $Files[$Key] = (Get-FileHash -LiteralPath $File.FullName -Algorithm SHA256).Hash
        }
    }
    $Data = [Text.Encoding]::UTF8.GetBytes(($Files | ConvertTo-Json -Compress))
    $Hash = [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($Data)).Replace('-','')
    [pscustomobject]@{ head=$Head; changes=$Changes; files=$Files; digest=$Hash }
}
New-Item -ItemType Directory -Force $Out | Out-Null
$State = Get-TrainingInputs
if ($Build) {
    if ($Log) { throw 'Build before capture, never when certifying a log' }
    $Job = if ($Target -eq 'Editor') { 'DoupoEditor' } else { 'Doupo' }
    $Id = [guid]::NewGuid().ToString('N')
    $BuildLog = Join-Path $Out "Build-$Id.log"
    & (Join-Path $Engine 'Build/BatchFiles/Build.bat') $Job Win64 Development "-Project=$Root/Doupo.uproject" -WaitMutex -NoHotReloadFromIDE -MaxParallelActions=4 "-Log=$BuildLog" | Out-Host
    if ($LASTEXITCODE) { throw "$Job build failed" }
    $After = Get-TrainingInputs
    if ($State.digest -ne $After.digest -or $State.head -ne $After.head -or ($State.changes -join '') -ne ($After.changes -join '')) { throw 'Inputs changed during build' }
    $Report = [ordered]@{
        id=$Id; build=$State.head; target=$Target; changes=$State.changes; digest=$State.digest; module=$Name
        sha256=(Get-FileHash -LiteralPath $Binary -Algorithm SHA256).Hash
        md5=(Get-FileHash -LiteralPath $Binary -Algorithm MD5).Hash
        paramsMD5=(Get-FileHash -LiteralPath "$Root/data/combat_params.json" -Algorithm MD5).Hash
        paramsSHA256=$State.files['data/combat_params.json']; files=$State.files
        builtUtc=[datetime]::UtcNow.ToString('o'); buildLog=$BuildLog
    }
    $Report | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath "$Out/Build-$Id.json" -Encoding UTF8
    Copy-Item -LiteralPath "$Out/Build-$Id.json" -Destination $Latest
}
if (!(Test-Path -LiteralPath $Latest)) { throw 'No matching build receipt. Use -Build first.' }
$Record = Get-Content -LiteralPath $Latest -Raw | ConvertFrom-Json
if ($Record.target -ne $Target -or $Record.build -ne $State.head -or $Record.digest -ne $State.digest -or
    $Record.module -ne $Name -or $Record.sha256 -ne (Get-FileHash -LiteralPath $Binary -Algorithm SHA256).Hash -or
    $Record.md5 -ne (Get-FileHash -LiteralPath $Binary -Algorithm MD5).Hash -or
    $Record.paramsSHA256 -ne $State.files['data/combat_params.json']) { throw 'Stale binary or changed build inputs. Use -Build.' }
if ($Inspect) { return $Record }
if (!$Log) { Write-Output "M1BuildProof id=$($Record.id) build=$($State.head) module=$Name md5=$($Record.md5)"; return }
if ($State.changes.Count -or $Record.changes.Count) { throw 'A dirty build cannot certify a session' }
$Rows = @(Get-Content -LiteralPath $Log)
$Runs = @($Rows | Select-String 'Display: M1Run build=\S+ run=([a-f0-9]{32}) ')
if (!$Run -and $Runs.Count -eq 1) { $Run=$Runs[0].Matches[0].Groups[1].Value }
if ($Run -notmatch '^[a-f0-9]{32}$') { throw 'Select exactly one run with -Run' }
function Get-TrainingRow([string]$Tag) {
    $Found = @($Rows | Where-Object { $_ -match "Display: $Tag " -and $_ -match " run=$Run(\s|$)" })
    if ($Found.Count -ne 1) { throw "$Tag absent or repeated for $Run" }
    return $Found[0]
}
$Origin = Get-TrainingRow 'M1Origin'
$Role = [regex]::Match($Origin,' role=(\w+)').Groups[1].Value
$Plain = $Role -in 'PIE','Game'
$Launch = Get-TrainingRow 'M1Run'
$Mod = Get-TrainingRow 'M1Binary'
$Tuning = Get-TrainingRow 'M1HillCourt'
$Source = Get-TrainingRow 'M1Sources'
$Policy = Get-TrainingRow 'M1SourcePolicy'
$Ready = Get-TrainingRow 'M1Ready'
$Start = Get-TrainingRow 'M1Start'
$Cmd = @($Rows | Select-String 'LogInit: Command Line:')
if ($Cmd.Count -ne 1 -or $Origin -notmatch ' map=/Game/Doupo/Maps/(UEDPIE_\d+_)?L_Training$' -or
    $Start -notmatch ' map=(UEDPIE_\d+_)?L_Training ' -or $Ready -notmatch ' shading=ready ' -or
    $Launch -notmatch ' dirty=0 ' -or $Mod -notmatch " md5=$($Record.md5) .*module=$([regex]::Escape($Name))$" -or
    $Tuning -notmatch " md5=$($Record.paramsMD5) " -or
    $Source -notmatch 'fixture=0 trial=0 short=0 skin=/Game/Doupo/Characters/XiaoYan/Teen/QingYi/SK_XiaoYan_Teen_QingYi\.' -or
    $Policy -notmatch 'official=1 c3=1 arc=1 garment=1 ' -or $Origin -notmatch ' assisted=0 ') { throw 'World, module, config or assets differ from approved run' }
$SlateId=$null
$FrameHashes=[ordered]@{}
$SlateEnd=$null
$SlateStop=$null
$HasSlate=$Rows -match 'SlatePlay|QA02(?:Window|Slate|Origin|Viewport|Pointer|Input|Result|Stopped|EndPIE)\b'
$Routes=[int]$Slate.IsPresent+[int]$PlayOnly.IsPresent+[int]$SlateOffscreen.IsPresent
if ($Routes -gt 1 -or ($HasSlate -and !$Routes)) { throw 'Select one editor proof category explicitly' }
if ($Routes) {
    $Line=$Cmd[0].Line
    $Tokens=[regex]::Matches($Line,'(?i) -QA02Slate=([0-9a-f]{32})\b')
    if ($Role -ne 'PIE' -or $Target -ne 'Editor' -or $Runs.Count -ne 1 -or $Tokens.Count -ne 1 -or
        $Line -notmatch ' -EnablePlugins=SlatePlay\b' -or $Line -notmatch '-Plugin=.*[/\\]SlatePlay\.uplugin\b' -or
        $Line -match '-nullrhi|-QA02OwnHost|-QA02CloseBlank| -M1|-ExecCmds|-Automation|(?:^|\s)"?/(?:Game|Engine)/|\.umap\b' -or
        ($Line -match ' -QA02Isolated\b') -ne $SlateOffscreen.IsPresent -or
        ($Line -match ' -QA02Window\b') -eq $SlateOffscreen.IsPresent -or
        ($Line -match ' -RenderOffscreen\b') -ne $SlateOffscreen.IsPresent -or
        ($Line -match ' -QA02ObserveOnly\b') -ne $PlayOnly.IsPresent -or
        ($Line -match ' -unattended\b') -ne $SlateOffscreen.IsPresent -or
        ($Rows -match 'QA02Unclosed|QA02Inactive|Unhandled Exception|Fatal error|LogWindows: Error:')) { throw 'Invalid editor Slate route' }
    $SlateId=$Tokens[0].Groups[1].Value
    $Kind=if ($PlayOnly) { 'ObserveOnly' } else { 'EditorSlate' }
    $Result=if ($PlayOnly) { 'PLAY_ONLY step=0 walk=0' } else { 'PASS step=20 walk=1' }
    $Step=if ($PlayOnly) { 0 } else { 20 }
    $Stages=@($Rows -match 'Display: QA02(?:Origin|Result|EndPIE|Stopped) ')
    if ($Stages.Count -ne 4 -or $Stages[0] -notmatch "QA02Origin id=$SlateId mode=$Kind host=0 null=0$" -or
        $Stages[1] -notmatch "QA02Result id=$SlateId $Result$" -or
        $Stages[2] -notmatch "QA02EndPIE id=$SlateId step=$Step$" -or
        $Stages[3] -notmatch "QA02Stopped id=$SlateId end=1 active=0$" -or
        !($Rows -match 'Log file closed,')) { throw 'Incomplete editor Slate sequence' }
    $Shots=@(0)
    if ($PlayOnly) {
        if (($Rows -match 'Display: QA02(Input|Pointer|Focus) ') -or
            @($Rows -match "QA02Passive id=$SlateId map=UEDPIE_\d+_L_Training .* input=0$").Count -ne 1 -or
            @($Rows -match "QA02Readback id=$SlateId viewport=game ").Count -ne 1) { throw 'Expected passive viewport readback' }
    } else {
        $Shots+=19
        $Inputs=@($Rows -match 'Display: QA02Input ')
        $Keys='Tab','Tab','W','W','LeftMouseButton','LeftMouseButton','LeftMouseButton','LeftMouseButton','LeftMouseButton','LeftMouseButton','S','SpaceBar','SpaceBar','S','One','One','Two','Two'
        if ($Inputs.Count -ne 18 -or !($Rows -match 'M1Event .*event=Chain .*hits=5 damage=185 ') -or
            !($Rows -match 'M1Lesson step=6 ')) { throw 'Missing editor tutorial' }
        for ($K=0;$K -lt $Keys.Count;$K++) {
            $Edge=if ($K -eq 11) { 0 } elseif ($K -eq 12) { 1 } else { $K%2 }
            if ($Inputs[$K] -notmatch "QA02Input id=$SlateId step=$($K+1) key=$($Keys[$K]) edge=$Edge$") { throw "Unexpected Slate input $K" }
        }
    }
    $SlateEnd=$Stages[2]
    $SlateStop=$Stages[3]
    foreach ($I in $Shots) {
        $Png="Frame$I.png"
        $FrameHashes[$Png]=(Get-FileHash -LiteralPath "$Root/Saved/QA02/$SlateId/$Png" -Algorithm SHA256).Hash
    }
}
if ($Plain) {
    if ($Origin -notmatch "auto=0 assisted=0 replay=0 offscreen=$([int]$SlateOffscreen.IsPresent) " -or
        (!$SlateOffscreen -and $Cmd[0].Line -match '-RenderOffscreen') -or
        $Cmd[0].Line -match 'Automation RunTests|-M1Replay|-M1Fixture|-M1Fit' -or
        ($Role -eq 'PIE' -and ($Origin -notmatch 'pie=1 game=0' -or $Cmd[0].Line -match ' -game\b')) -or
        ($Role -eq 'Game' -and ($Origin -notmatch 'pie=0 game=1' -or ($Target -eq 'Editor' -and $Cmd[0].Line -notmatch ' -game\b')))) { throw 'Not an unassisted interactive entry' }
} elseif ($Role -notin 'Replay','Realtime','AutoPIE') { throw 'Unsupported entry route' }
if ($Launch -notmatch ' build=unversioned ' -and $Launch -notmatch " build=$($Record.build) ") { throw 'Session revision mismatch' }
if (!$Plain -and ($Origin -notmatch " receipt=$($Record.id) " -or $Tuning -notmatch "sha256=$($Record.paramsSHA256) bytesMatch=1")) { throw 'Missing session receipt' }
$Utc = [regex]::Match($Origin,' utc=(\S+) ').Groups[1].Value
if (!$Utc -or [datetimeoffset]$Utc -lt [datetimeoffset]$Record.builtUtc) { throw 'Log predates build' }
$Proof=$null
$LogHash=(Get-FileHash -LiteralPath $Log -Algorithm SHA256).Hash
if ($Role -eq 'Realtime') {
    $Raw=Get-TrainingRow 'M1Raw'
    $Dir=Split-Path -Parent (Resolve-Path -LiteralPath $Log)
    $Hz=[regex]::Match($Launch,' fps=(30|60) ').Groups[1].Value
    $Base="$Dir/Realtime-$Hz-$Run"
    $Proof=(Get-Content -Raw -LiteralPath "$Base.json" | ConvertFrom-Json).bindings
    if (!$Hz -or $Proof.run -ne $Run -or $Proof.build -ne $Record.build -or $Proof.receipt -ne $Record.id -or
        $Proof.hz -ne $Hz -or $Proof.logSHA256 -ne $LogHash -or $Proof.frames -le 0 -or $Proof.first -ne 0 -or
        $Proof.last -ne ($Proof.frames-1) -or $Proof.rawSHA256 -notmatch '^[a-f0-9]{64}$' -or
        $Raw -notmatch " frames=$($Proof.frames) bytes=$([long]$Proof.frames*$Proof.width*$Proof.height*4) sha256=$($Proof.rawSHA256)$" -or
        $Proof.rawSHA256 -ne (Get-FileHash -LiteralPath "$Dir/$Run.raw").Hash -or
        $Proof.mp4SHA256 -ne (Get-FileHash -LiteralPath "$Base.mp4").Hash -or
        $Proof.csvSHA256 -ne (Get-FileHash -LiteralPath "$Base.csv").Hash) { throw 'Capture provenance mismatch' }
    $Proof | Add-Member -NotePropertyName reportSHA256 -NotePropertyValue (Get-FileHash -LiteralPath "$Base.json").Hash
}
if ($Routes) {
    $Role=if ($PlayOnly) { 'PlayOnly' } elseif ($SlateOffscreen) { 'SlateOffscreen' } else { 'Slate' }
    $Plain=$false
}
$Receipt=Join-Path $Out "Receipt-$Target-$Run.json"
[ordered]@{build=$Record.build; receipt=$Record.id; run=$Run; role=$Role; unassisted=$Plain; module=$Name
    md5=$Record.md5; sha256=$Record.sha256; paramsSHA256=$Record.paramsSHA256; files=$Record.files
    logSHA256=$LogHash; origin=$Origin; sources=$Source; bindings=$Proof
    QA02Slate=$SlateId; QA02EndPIE=$SlateEnd; QA02Stopped=$SlateStop; framesSHA256=$FrameHashes
} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $Receipt -Encoding UTF8
Write-Output "M1Receipt run=$Run role=$Role unassisted=$Plain path=$Receipt"
