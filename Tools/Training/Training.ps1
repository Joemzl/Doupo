param(
    [ValidateSet('Play','Tests','Realtime','Motion','Court','MotionMovie','Replay','Shots','Movie','Profile','PIE','Audit','Rocks','Hits','Editor','Checks','Dodge')][string]$Mode = 'Play',
    [string]$Engine = 'D:\Softwares\Epic Game\UE_5.8\Engine',
    [ValidateSet(30,60)][int]$FPS = 30,
    [int]$Width = 1280,
    [int]$Height = 720,
    [ValidateRange(10,200)][double]$Reach = 110,
    [ValidateRange(66,108)][double]$StopCm = 66,
    [ValidateSet(0,180,210)][int]$Orbit = 0,
    [ValidateRange(-140,140)][int]$Shoulder = 45,
    [int]$Arm = 480, [int]$LockArm = 580, [int]$HeightCm = 170, [int]$Pitch = -14,
    [int]$FarAngle = 0, [int]$CloseAngle = 0, [switch]$Legacy,
    [switch]$ClothP2, [switch]$Portrait, [switch]$CL05, [switch]$PalmProof, [switch]$PalmTrial, [switch]$ClothShots, [switch]$FitB03f, [switch]$FitB03, [switch]$Rim, [switch]$PassSide, [switch]$FitB02, [switch]$FitB, [switch]$UE07, [switch]$UE08, [switch]$DodgeView, [switch]$NearTrial, [switch]$Veil, [switch]$ShiftStudy, [switch]$RetryProof, [switch]$FistProof, [switch]$ResetProof, [switch]$OmitProof, [switch]$ResourceProof, [switch]$HoldProof, [switch]$ControlProof, [switch]$CoverShots, [switch]$ContactShots, [ValidateSet(0,60,66,70)][int]$StaticTest=0, [switch]$JumpFollow, [switch]$Wear, [switch]$Circle, [switch]$Footwork, [switch]$Soles, [switch]$Yield66, [switch]$C3, [switch]$Arc, [switch]$ContactTest, [switch]$Fixture, [switch]$Study, [switch]$FitA, [switch]$Short, [ValidateRange(0,1)][double]$ShortBias = 1, [switch]$Feedback, [switch]$EnglishCI, [switch]$AudioProbe, [switch]$Art27Original, [switch]$Build, [switch]$Unlocked, [switch]$NoFX, [switch]$Clean, [switch]$Side, [switch]$NoShake, [switch]$Trace,
    [ValidateRange(1,20)][int]$PIECycles = 1
)
$ErrorActionPreference = 'Stop'
if ($PIECycles -gt 1 -and ($Mode -ne 'Editor' -or $NoFX)) { throw 'Repeated PIE requires Editor mode with effects' }
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root 'Doupo.uproject'
$Out = Join-Path $Root 'Saved/M1'
$RunId = [guid]::NewGuid().ToString('N')
$LatestLog = Join-Path $Out "$Mode-$FPS.log"
$Log = Join-Path $Out "$Mode-$FPS-$RunId.log"
# Only a completed, verified invocation may publish the compatibility path.
# Retain older diagnostics, including those from before per-run filenames.
if ($Mode -ne 'Play' -and (Test-Path -LiteralPath $LatestLog)) {
    Move-Item -LiteralPath $LatestLog -Destination (Join-Path $Out "Previous-$Mode-$FPS-$RunId.log")
}
Write-Output "M1Invocation run=$RunId log=$Log"
$Editor = Join-Path $Engine 'Binaries/Win64/UnrealEditor-Cmd.exe'
New-Item -ItemType Directory -Force -Path $Out | Out-Null
$Check = Join-Path $PSScriptRoot 'Provenance.ps1'
$Proof = & $Check -Inspect -Target Editor -Build:$Build -Engine $Engine
$BuildId = (git -C $Root rev-parse HEAD)
$Branch = (git -C $Root branch --show-current)
if (!$BuildId -or $BuildId -notmatch '^[0-9a-f]{40}$') { throw 'Cannot resolve Git HEAD' }
if ($Proof.build -ne $BuildId) { throw 'Build changed before launch' }
$Tune = @("-M1Receipt=$($Proof.id)","-M1Build=$BuildId","-M1RunId=$RunId","-M1Branch=$Branch")
if ($PSBoundParameters.ContainsKey('Reach')) { $Tune += "-M1Reach=$Reach" }
if ($PSBoundParameters.ContainsKey('StopCm')) { $Tune += "-M1Stop=$StopCm" }
# Include both tracked and new runtime files, and the recorder that selected them.
$Inputs = 'Source','Config','data/combat_params.json','Tools/Training','Tools/VFX/VFX03/TrainingFX.h','Doupo.uproject','Content/Doupo'
$Changes = @(git -C $Root status --porcelain --untracked-files=all -- @Inputs)
if ($LASTEXITCODE -ne 0) { throw 'Cannot determine runtime input status' }
if ($Changes.Count -or $Proof.changes.Count) { $Tune += '-M1Dirty' }
$ParamsPath = Join-Path $Root 'data/combat_params.json'
$ParamsSHA = (Get-FileHash -LiteralPath $ParamsPath -Algorithm SHA256).Hash
$ParamsBytes = (Get-FileHash -LiteralPath $ParamsPath -Algorithm MD5).Hash
$Tune += @("-M1ConfigSHA256=$ParamsSHA","-M1ConfigBytes=$ParamsBytes")
Write-Output "M1Inputs build=$BuildId run=$RunId dirty=$([int]($Changes.Count -gt 0)) sha256=$ParamsSHA"

if ($ClothP2) { $CL05=$true; $Tune += '-M1ClothP2' }
if ($Portrait) {
    if (!$CL05 -or $Mode -ne 'Court' -or $Study -or $Feedback -or $FPS -ne 30) { throw 'Portrait requires a separate CL05 Court at 30 Hz' }
    $Tune += '-M1Portrait'
}
if ($CL05) {
    if ($Mode -notin 'Shots','Court','Hits','Dodge','Motion','Replay','Realtime' -or $FitA -or $FitB -or $FitB02 -or $FitB03 -or $FitB03f -or $Fixture -or $UE07 -or ($NoFX -and !$FistProof) -or (Test-Path "$Root/Content/Doupo/Characters/XiaoYan/Teen/QingYi")) { throw 'CL05 is an isolated offscreen trial only' }
    $UE08=$true
    $PalmTrial=$true
    $Tune += '-M1CL05'
    foreach ($Entry in @(
        @{Name='CL05'; Folder='CL05'; Count=74; Hash='17f3ef32838ab6b6d13f26b0b8ad08ea820faf35e19e94be11a9a49b667862bb'},
        @{Name='Moonlit'; Folder='UE08'; Count=36; Hash='de3f070829eb17c3fb50d48a014295c1fed49c72d8fb3f40ce0eb96f572a0c65'}
    )) {
        $List="$Root/Saved/CL12/CL05/$($Entry.Name).sha256"
        if ($ClothP2 -and $Entry.Name -eq 'CL05') {
            $Entry.Name=$Entry.Folder='CL05P2'
            $Entry.Hash='22688c0feb500a8c120c747c437400cf2857658a00c5caee5875db4c0f0b710d'
            $List="$Root/Saved/CL12/CL05P2/CL05P2.sha256"
        }
        if ((Get-FileHash -LiteralPath $List).Hash -ne $Entry.Hash) { throw 'CL05 source list mismatch' }
        $Lines=Get-Content -LiteralPath $List
        if ($Lines.Count -ne $Entry.Count) { throw 'CL05 incomplete' }
        foreach ($Line in $Lines) {
            $Hash,$Rel=$Line -split '  ',2
            if ((Get-FileHash -LiteralPath "$Root/Saved/CL12/$($Entry.Folder)/$Rel").Hash -ne $Hash) { throw "CL05 mismatch $Rel" }
        }
        Write-Output "M1TrialPackages run=$RunId name=$($Entry.Name) count=$($Entry.Count) sha256=$($Entry.Hash)"
    }
}

if ($Rim) {
    if (!$PassSide -or !$Circle) { throw 'Rim requires PassSide and Circle.' }
    $Tune += '-M1Rim'
}
if ($ClothShots) {
    if ($Mode -ne 'Court' -or !$Study -or !($Wear -or $JumpFollow -or $Footwork)) { throw 'Use a clothing study in Court' }
    $Tune += '-M1ClothShots'
}
if ($FitB03f) { $FitB03=$true }
if ($FitB03 -or $PassSide) {
    $FitB02 = $true
    $Sub = 'Content/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitB_v03'
    if (Test-Path "$Root/$Sub") { throw 'FitB03 mount conflict' }
    if ($FitB03f) {
        if ((Get-FileHash -LiteralPath "$Root/Saved/FitA/$Sub/SK_QY_FitB03f.uasset").Hash -ne 'da75e2a8a6d93e3f8207974ca68aaa592a270b99af65d999cd4d9b2da661aa05') { throw 'B03f mismatch' }
        $Tune += '-M1FitB03','-M1FitB03f'
    } elseif ($FitB03) {
        $Card = Get-Content -LiteralPath "$Root/Saved/FitA/ue_wear03.json" -Raw | ConvertFrom-Json
        if ((Get-FileHash -LiteralPath "$Root/Saved/FitA/$Sub/SK_QY_FitB03b.uasset").Hash -ne $Card.mesh.sha) { throw 'B03b mismatch' }
        $Tune += '-M1FitB03'
    }
    if ($PassSide) {
        $Card = Get-Content -LiteralPath "$Root/Saved/FitA/ue_pass.json" -Raw | ConvertFrom-Json
        foreach ($Name in 'A_QY_PassSideL','A_QY_PassSideR') {
            if ((Get-FileHash -LiteralPath "$Root/Saved/FitA/$Sub/$Name.uasset").Hash -ne $Card.packages.$Name) { throw "PassSide mismatch $Name" }
        }
        $Tune += '-M1PassSide'
    }
}
if ($FitB02) {
    $FitB = $true
    $Cards = Get-Content -LiteralPath "$Root/Saved/FitA/ue_wear02.json" -Raw | ConvertFrom-Json
    $Sub = 'Content/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitB_v02'
    if (Test-Path "$Root/$Sub") { throw 'FitB02 mount conflict' }
    foreach ($Name in 'SK_QY_FitB02','A_QY_Run','A_QY_RunStop') {
        if ((Get-FileHash -LiteralPath "$Root/Saved/FitA/$Sub/$Name.uasset").Hash -ne $Cards.take.packages.$Name) {
            throw "Wear02 package mismatch $Name"
        }
    }
    $Tune += '-M1FitB02'
}
if ($FitB) {
    $FitA = $Arc = $C3 = $Yield66 = $true
    $Cards = Get-Content -LiteralPath "$Root/Saved/FitA/ue_wear.json" -Raw | ConvertFrom-Json
    $Sub = 'Content/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitB_v01'
    foreach ($Name in 'SK_QY_FitB','A_QY_RunStart','A_QY_Run') {
        if ((Get-FileHash -LiteralPath "$Root/Saved/FitA/$Sub/$Name.uasset").Hash -ne $Cards.packages.$Name) {
            throw "Wear package mismatch $Name"
        }
    }
    $Tune += '-M1FitB'
}
if ($DodgeView) {
    if (!$FitB -or !$Study -or !$Wear -or $StaticTest) { throw 'DodgeView requires -FitB -Study -Wear' }
    $Tune += '-M1DodgeView'
}
if ($NearTrial) {
    if (!$Study -or !$FitB -or $StaticTest) { throw 'NearTrial requires a moving B study.' }
    $Tune += '-M1NearTrial'
}
if ($Veil) {
    if (!$UE08 -or !$FitB03f -or !$HoldProof) { throw 'Veil is restricted to the UE08 B03f HoldProof study.' }
    $Path="$Root/Saved/CL12/UE08/Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/M_TrainingTarget_Veil.uasset"
    $VeilHash=(Get-FileHash -LiteralPath $Path).Hash
    if ($VeilHash -ne 'c91c3ae45d3615a058f7c0463458d4ef4b66fac0f0da6ef5b6b2c8f4db8f9433') { throw 'VeilD mismatch' }
    Write-Output "M1VeilProof run=$RunId variant=D sha256=$VeilHash"
    $Tune += '-M1Veil'
}
if ($ShiftStudy) {
    if (!$Rim -or !$Study -or !$JumpFollow) { throw 'ShiftStudy requires the separate Rim JumpFollow study.' }
    Write-Verbose 'Shift02 is active on normal PassSide starts. ShiftStudy is a compatibility alias.'
}
# Authored inputs run as assisted Motion only. Do not mount Trials or
# override the shipping camera, contact data or wardrobe for these takes.
$ReleaseStudy = $Study -and !$FitA -and !$FitB -and !$Fixture
if ($ReleaseStudy) {
    $Selected = [int]$ResetProof.IsPresent + [int]$OmitProof.IsPresent + [int]$RetryProof.IsPresent + [int]$JumpFollow.IsPresent + [int]$ResourceProof.IsPresent + [int]$PalmProof.IsPresent
    if ($Selected -ne 1 -or $ControlProof -or $HoldProof -or $ContactShots -or $NearTrial -or $DodgeView -or ($Wear -and !$PalmProof) -or $Footwork) {
        throw 'Select one isolated release study. No trial lens or body.'
    }
}
if ($FistProof) {
    if ($Study -or $Fixture -or $Feedback -or $Mode -ne 'Court' -or !$NoFX -or !$Clean) {
        throw 'Use -Mode Court -FistProof -NoFX -Clean, separately with and without -Side.'
    }
    $Tune += '-M1FistProof'
}
if ($ResetProof) {
    if (!$ReleaseStudy -or $Mode -notin 'Motion','Court','MotionMovie') { throw 'Use a separate -Study -ResetProof session.' }
    $Tune += '-M1ResetProof'
}
if ($OmitProof) {
    if (!$ReleaseStudy -or $Mode -notin 'Motion','Court','MotionMovie') { throw 'Use a separate -Study -OmitProof session.' }
    $Tune += '-M1OmitProof'
}
if ($ResourceProof) {
    if (!$Study -or $Mode -notin 'Motion','Court','MotionMovie' -or $RetryProof -or $Wear -or $ControlProof -or $Footwork -or $JumpFollow -or $HoldProof) {
        throw 'Use a separate resource study.'
    }
    $Tune += '-M1ResourceProof'
}
if ($RetryProof) {
    if (!$Study -or $Mode -notin 'Motion','Court','MotionMovie' -or $Wear -or $ControlProof -or $Footwork -or $JumpFollow -or $HoldProof) { throw 'Use a separate -Study -RetryProof session.' }
    $Tune += '-M1RetryProof'
}
if ($HoldProof) { $ControlProof=$true; $Tune += '-M1HoldProof' }
if ($ControlProof) {
    $CoverShots = $true
    $Tune += '-M1ControlProof'
}
if ($CoverShots) {
    if ((!$FitB -and !$ReleaseStudy) -or !$Study -or (!$NearTrial -and !$ControlProof) -or $ContactShots -or $Wear -or $Footwork -or $JumpFollow -or $Mode -notin 'Court','Motion') {
        throw 'CoverShots requires a separate -FitB -Study -NearTrial Court or Motion test.'
    }
    $Tune += '-M1CoverShots'
}
if ($ContactShots) {
    if (!$FitB -or !$Study -or $Wear -or $Footwork -or $Mode -notin 'Court','Motion') { throw 'ContactShots requires -Study -FitB and Court or Motion.' }
    $Tune += '-M1ContactShots'
}
if ($StaticTest) {
    if (!$ContactShots) { throw 'StaticTest requires ContactShots.' }
    $Tune += "-M1StaticTest=$StaticTest"
}
if ($UE07 -or $UE08) {
    if ($UE07 -and $UE08) { throw 'Select only one court.' }
    $Version = if ($UE08) { 'UE08' } else { 'UE07' }
    if ((!$FitA -and !$CL05) -or $Mode -in 'Editor','Tests','PIE','Play') { throw 'Court sample is a game-only trial.' }
    $Sample = "$Root/Saved/CL12/$Version"
    $Files = Get-Content -LiteralPath "$Sample/packages.json" -Raw | ConvertFrom-Json
    $Sub = 'Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit'
    if (@($Files.psobject.Properties).Count -ne 35) { throw 'Court package count' }
    foreach ($File in $Files.psobject.Properties) {
        if ((Get-FileHash -LiteralPath "$Sample/$Sub/$($File.Name)").Hash -ne $File.Value) { throw "$Version mismatch $($File.Name)" }
    }
    $Tune += "-M1$Version"
}
if ($JumpFollow) {
    if ((!$FitB -and !$ReleaseStudy) -or !$Study -or $Footwork -or $Wear -or $ContactShots) { throw 'JumpFollow requires a separate motion study.' }
    $Tune += @('-M1JumpFollow','-M1TravelTrace')
}
if ($Wear) {
    if ((!$FitB -and !$ReleaseStudy) -or !$Study -or $Footwork) { throw 'Wear requires a separate study.' }
    $Tune += '-M1Wear'
}
if ($PalmProof) {
    if (!$Wear -or $Mode -ne 'Court' -or $DodgeView) { throw 'PalmProof requires -Mode Court -Study -Wear' }
    $Tune += '-M1PalmProof'
}
if ($PalmTrial) {
    if ((!$FitB -and !$CL05) -or $Mode -notin 'Court','Motion','Replay','Shots','Hits','Dodge','MotionMovie','Realtime') { throw 'PalmTrial requires an isolated FitB run.' }
    $Sub = 'Content/Doupo/FX/VFX03'
    if ((Get-FileHash -LiteralPath "$Root/Saved/CL12/B4/$Sub/M_BurstPalm.uasset").Hash -ne 'e7b75a9c32098cf00f5c955abe362e75773a876dec76422f2586d89a0f55e2be') { throw 'Unexpected trial stroke' }
    foreach ($Package in Get-ChildItem -LiteralPath "$Root/$Sub" -Filter '*.uasset') {
        if ((Get-FileHash -LiteralPath "$Root/Saved/CL12/B4/$Sub/$($Package.Name)").Hash -ne (Get-FileHash -LiteralPath $Package.FullName).Hash) { throw "Trial mirror mismatch $Package" }
    }
    $Tune += '-M1PalmTrial'
}
if ($Feedback) {
    if ($Mode -ne 'Court') { throw 'Feedback is only valid for Court' }
    $Tune += '-M1Feedback'
}
if ($PSBoundParameters.ContainsKey('Orbit')) { $Tune += "-M1Orbit=$Orbit" }
# The clothed build requires real contact. Generic fixtures only test the sector.
if ($Mode -eq 'Tests' -and ($FitB -or (!$Fixture -and !$FitA))) { $ContactTest=$true }
if ($ContactTest) {
    if ($Fixture -or $Mode -ne 'Tests') { throw 'C3 readback requires a real character in Tests.' }
    $Tune += '-M1ContactTest'
}
if ($Fixture) {
    if ($FitA -or $Mode -eq 'Play') { throw 'Development body is restricted to diagnostic runs.' }
    $Tune += '-M1Fixture'
}
if ($Study) {
    if ((!$FitA -and !$ReleaseStudy) -or $Mode -notin 'Motion','Court','MotionMovie') { throw 'Study requires a Motion/Court mode.' }
    $Tune += '-M1Study'
}
if ($Short -and !$FitA) { throw 'Short studies require the FitA skeleton.' }
if ($Circle) {
    if (!$FitB) { throw 'Circle requires FitB.' }
    $Steps = Get-Content -LiteralPath "$Root/Saved/FitA/ue_circle.json" -Raw | ConvertFrom-Json
    $Sub = 'Content/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitB_v01'
    foreach ($Clip in 'R066','L066','R108','L108') {
        $Name = "A_QY_Circle$Clip"
        if ((Get-FileHash -LiteralPath "$Root/Saved/FitA/$Sub/$Name.uasset").Hash -ne $Steps.packages.$Name) {
            throw "Circle package mismatch $Name"
        }
    }
    $Tune += '-M1Circle'
}
if ($Footwork) {
    if (!$Study -or !$Arc) { throw 'Footwork requires -Study -Arc.' }
    $Tune += @('-M1Footwork','-M1TravelTrace')
}
if ($Soles) {
    if (!$Study -or !$Arc) { throw 'Boot geometry trace requires -Study -Arc.' }
    $Tune += '-M1Soles'
}
if ($Yield66) {
    if (!$C3 -or !$Arc) { throw 'Yield66 requires -C3 -Arc for both pose and geometry.' }
    $Cards = Get-Content -LiteralPath "$Root/Saved/FitA/ue_yield.json" -Raw | ConvertFrom-Json
    $Sub = 'Content/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitB_v01'
    foreach ($Name in 'A_QY_Arc1_066','A_QY_Arc2_066','A_QY_Arc3_066') {
        if ((Get-FileHash -LiteralPath "$Root/Saved/FitA/$Sub/$Name.uasset").Hash -ne $Cards.packages.$Name) {
            throw "Yield package mismatch $Name"
        }
    }
    $Tune += '-M1Yield66'
}
if ($C3) {
    if (!$FitA) { throw 'C3 motion requires -FitA' }
    $Cards = Get-Content -LiteralPath "$Root/Saved/FitA/ue_c3.json" -Raw | ConvertFrom-Json
    $Sub = 'Content/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitB_v01'
    if ((Test-Path "$Root/$Sub") -or @($Cards.packages.psobject.Properties).Count -ne 3) { throw 'FitB mount conflict' }
    foreach ($Name in 'A_QY_Jump','A_QY_DodgeBack','A_QY_DodgeBackSettle') {
        if ((Get-FileHash -LiteralPath "$Root/Saved/FitA/$Sub/$Name.uasset").Hash -ne $Cards.packages.$Name) {
            throw "FitB package mismatch $Name"
        }
    }
    $Tune += '-M1C3'
}
if ($Arc) {
    if (!$FitA -or $Short -or $Reach -ne 110 -or $StopCm -ne 66) { throw 'Arc requires -FitA and standard 110/66, without -Short.' }
    $Tune += '-M1Arc'
}
if ($FitA) {
    $Pack = Join-Path $Root 'Saved/FitA'
    $File = if ($Arc) { 'ue_arc.json' } elseif ($Short) { 'ue_short.json' } else { 'ue_fit.json' }
    $Count = if ($Arc) { 79 } elseif ($Short) { 52 } else { 37 }
    $Manifest = Get-Content -LiteralPath "$Pack/$File" -Raw | ConvertFrom-Json
    $Folder = 'Content/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitA_v01'
    if ((Test-Path "$Root/$Folder") -or @($Manifest.packages.psobject.Properties).Count -ne $Count) { throw 'FitA conflict or manifest mismatch' }
    foreach ($Entry in $Manifest.packages.psobject.Properties) {
        if ($Entry.Name -notmatch '^\w+$' -or (Get-FileHash -LiteralPath "$Pack/$Folder/$($Entry.Name).uasset").Hash -ne $Entry.Value) {
            throw "FitA package mismatch $($Entry.Name)"
        }
    }
    $Tune += '-M1FitA'
    if ($Short) { $Tune += @('-M1CloseStudy',"-M1ShortBias=$ShortBias") }
}
if ($Trace) { $Tune += '-M1Trace' }
if ($Art27Original) { $Tune += '-M1Art27Original' }
if ($Mode -in 'Motion','MotionMovie','Court') { $Tune += '-M1Motion' }
if ($Legacy) { $Tune += '-M1Legacy' }
else {
    $Lens = @{Shoulder='Shoulder'; Arm='Arm'; LockArm='LockArm'; HeightCm='Height'; Pitch='Pitch'; FarAngle='Far'; CloseAngle='Close'}
    foreach ($Key in $Lens.Keys) {
        if ($PSBoundParameters.ContainsKey($Key)) { $Tune += "-M1$($Lens[$Key])=$($PSBoundParameters[$Key])" }
    }
}
if ($Unlocked) { $Tune += '-M1Unlocked' }
if ($NoFX) { $Tune += '-M1NoFX' }
if ($Clean) { $Tune += '-M1Clean' }
if ($Side) { $Tune += '-M1Side' }
if ($NoShake) { $Tune += '-M1NoShake' }
$View = @('-windowed',"-ResX=$Width","-ResY=$Height",'-NoScreenMessages')
if ($Mode -eq 'Play') {
    & (Join-Path $Engine 'Binaries/Win64/UnrealEditor.exe') $Project -game -nosplash @Tune @View
    return
}
$Flags = @('-ForceRes','-unattended','-NoSplash','-NoLiveCoding','-nosound','-nop4','-stdout','-NoRestoreOpenAssets',"-abslog=$Log")
if ($EnglishCI) {
    if ($Mode -ne 'Tests') { throw 'EnglishCI is limited to automation control runs.' }
    $Flags += '-language=en'
}
if ($AudioProbe) {
    $Flags = @($Flags | Where-Object { $_ -ne '-nosound' }) + @('-M1Volume=0','-LogCmds=LogTemp Verbose')
}
if ($Mode -in 'Tests','PIE','Editor') {
    $Flags += '-RenderOffscreen'
    if ($Mode -eq 'Editor') {
        # RenderOffscreen has no desktop metrics on a fresh checkout. Give
        # the host window explicit bounds; the docked viewport will be smaller.
        $Flags += @('-windowed',"-ResX=$Width","-ResY=$Height",'-M1EditorShot','-M1PIEShots',"-M1PIECycles=$PIECycles")
    }
    else { $Flags = @('/Game/Doupo/Maps/L_Training','-nullrhi') + $Flags }
    $Filter = if ($Mode -eq 'Editor') { 'Doupo.M1.Editor+Doupo.M1.PIE' } elseif ($Mode -eq 'PIE') { 'Doupo.M1.PIE' } else { 'Doupo.' }
    $Flags += @("-ExecCmds=Automation RunTests $Filter",'-TestExit=Automation Test Queue Empty')
} else {
    if ($Mode -eq 'Realtime') {
        $Flags += @('-game','-M1Replay','-M1Realtime','-M1Trace','-M1Profile',"-fps=$FPS",'-NoVSync',"-ExecCmds=r.VSync 0,t.MaxFPS $FPS")
    } else {
        $Flags += @('-game','-M1Replay','-usefixedtimestep',"-fps=$FPS",'-NoVSync','-ExecCmds=r.VSync 0,t.MaxFPS 0')
    }
    if ($Mode -in 'Replay','Motion') { $Flags += '-nullrhi' }
    else {
        $Flags += @('-RenderOffscreen') + $View
        if ($Mode -eq 'Dodge') { $Flags += '-M1Dodge' }
        if ($Mode -eq 'Checks') { $Flags += @('-M1Audit','-M1Checks') }
        if ($Mode -eq 'Rocks') { $Flags += @('-M1Audit','-M1Rocks') }
        if ($Mode -eq 'Audit') { $Flags += '-M1Audit' }
        if ($Mode -eq 'Hits') { $Flags += '-M1Hits' }
        if ($Mode -in 'Shots','Court') { $Flags += '-M1Shots' }
        if ($Mode -eq 'Profile') { $Flags += '-M1Profile' }
        if ($Mode -in 'Movie','MotionMovie') { $Flags += '-M1Movie' }
    }
}
if (Test-Path -LiteralPath $Log) { throw "Refusing reused invocation $Log" }
$Start = Get-Date
& $Editor $Project @Flags @Tune | Select-String 'M1Assets|M1Start|M1Lesson|M1Result|Test Completed|Fatal error'
$EngineResult = $LASTEXITCODE
Write-Output "M1EngineExit mode=$Mode code=$EngineResult"
if ($EngineResult -ne 0) { throw "Engine failed, see $Log" }
$CurrentLog = Get-Item -LiteralPath $Log
if ($CurrentLog.LastWriteTime -lt $Start -or $CurrentLog.Length -eq 0) { throw "Missing current log: $Log" }
$LaunchRows = @(Select-String -LiteralPath $Log -SimpleMatch 'LogInit: Command Line:')
if ($LaunchRows.Count -ne 1 -or $LaunchRows[0].Line -notmatch " -M1RunId=$RunId( |$)" -or
    $LaunchRows[0].Line -notmatch " -M1Receipt=$($Proof.id)( |$)") { throw "Wrong invocation: $Log" }
if (($UE07 -or $UE08) -and (Select-String -LiteralPath $Log -Pattern 'Error opening file|Failed to compile Material|Failed to load package')) {
    throw "$Version package or material failed to load, see $Log"
}
if ($ClothP2 -and !(Select-String -LiteralPath $Log -SimpleMatch 'release=0 clothP2=1')) { throw 'Wrong P2 material trial' }
if ($CL05 -and (!(Select-String -LiteralPath $Log -SimpleMatch 'core=30 arc=27 pass=2 circle=4 official=0') -or !(Select-String -LiteralPath $Log -SimpleMatch 'variant=CL05 ta=066fb1e release=0'))) { throw "CL05 incomplete, see $Log" }
if ($PalmTrial -and !$NoFX -and !(Select-String -LiteralPath $Log -SimpleMatch 'M1StrokeTrial ready=1')) {
    throw 'Requested BurstPalm trial missing. Normal effects remain available.'
}
if ($PalmProof -and $PalmTrial -and !$NoFX) {
    $Shown = @(Select-String -LiteralPath $Log -SimpleMatch 'M1Stroke frame=')
    if (!$Shown.Count -or !($Shown.Line -like "*visible=0 reason=clear*")) { throw 'No active F5 stroke proof' }
}
if ($FitB -and !(Select-String -LiteralPath $Log -SimpleMatch 'M1Garment afterPose=1 driver=307af89')) {
    throw "Missing B garment driver, see $Log"
}
if ($Short -and !(Select-String -LiteralPath $Log -SimpleMatch 'M1CloseStudy valid=15 enabled=1')) { throw "Missing short clips, see $Log" }
if ($FitA -and !(Select-String -LiteralPath $Log -SimpleMatch 'M1Takes total=30 edges=8 backPair=1')) {
    throw "FitA missing paired moves, see $Log"
}
if ((Get-FileHash -LiteralPath $ParamsPath -Algorithm SHA256).Hash -ne $ParamsSHA) {
    throw 'combat_params.json changed during recording'
}
$AfterRun = & $Check -Inspect -Target Editor
if ($AfterRun.id -ne $Proof.id) { throw 'Build replaced during capture' }
if ($Mode -notin 'Tests','PIE','Editor') {
    if (!(Select-String -LiteralPath $Log -SimpleMatch "M1HillCourt source=json sha256=$ParamsSHA bytesMatch=1")) {
        throw "Runtime did not consume the measured configuration, see $Log"
    }
    $ExpectedRun = "M1Run build=$BuildId run=$RunId fps=$FPS "
    $Runs = @(Select-String -LiteralPath $Log -SimpleMatch $ExpectedRun)
    if (!(Select-String -LiteralPath $Log -SimpleMatch "M1Binary run=$RunId md5=$($Proof.md5) ") -or
        !(Select-String -LiteralPath $Log -SimpleMatch "M1Origin run=$RunId receipt=$($Proof.id) ") -or
        !(Select-String -LiteralPath $Log -SimpleMatch "md5=$($Proof.paramsMD5) run=$RunId")) { throw 'Run, binary or parameter proof missing' }
    if ($Runs.Count -ne 1) { throw "Run mismatch, expected $ExpectedRun in $Log" }
    Write-Output $ExpectedRun
    Write-Output "M1BuildProof run=$RunId receipt=$($Proof.id) binary=$($Proof.sha256) inputs=$($Proof.digest)"
}
if ($Mode -in 'Tests','PIE','Editor') {
    $Results = @(Select-String -LiteralPath $Log -SimpleMatch 'Test Completed. Result=')
    $Required = if ($Mode -eq 'Editor') { 'Doupo.M1.Editor','Doupo.M1.PIE' } elseif ($Mode -eq 'PIE') { 'Doupo.M1.PIE' } else {
        'Doupo.Core.CombatRules','Doupo.M1.Boundaries','Doupo.M1.Flight','Doupo.M1.Media','Doupo.M1.Editor','Doupo.M1.PIE','Doupo.M1.Practice','Doupo.M1.Prompts','Doupo.M1.Recovery','Doupo.M1.Training'
    }
    if ($Mode -eq 'Tests') {
        $Required += 'Doupo.M1.CloseOrbit'
        if (!$Fixture -and !$FitA) {
            if (!(Select-String -LiteralPath $Log -Pattern 'TravelStep .+ fix=1 stance=[1-9]') -or
                !(Select-String -LiteralPath $Log -Pattern 'M1KeyEdge case=missing-step-recovered .* pass=1')) {
                throw 'Missing dressed travel or viewport input evidence'
            }
        }
        if ($ContactTest) {
            $Required += 'Doupo.M1.Contact'
            foreach ($Hz in 30,60,120) {
                foreach ($Locked in 0,1) {
                    if (!(Select-String -LiteralPath $Log -SimpleMatch "M1C3Combo hz=$Hz lock=$Locked hits=3 damage=100")) { throw "Missing contact proof at $Hz Hz lock=$Locked" }
                }
            }
            if (($Arc -or !$FitA) -and !(Select-String -LiteralPath $Log -Pattern 'M1C3Compressed count=[1-9]')) { throw 'No compressed contact samples' }
        } else {
            Write-Warning 'C3 unverified. Use -Mode Tests -FitB for the trial contact matrix.'
        }
    }
    foreach ($Test in $Required) {
        if (!($Results.Line -like "*Result={Success}*Path={$Test}*")) { throw "$Test missing or failed, see $Log" }
    }
    if ($Results.Line -notmatch 'Result=\{Success\}') { throw "Failed tests, see $Log" }
    if ($Mode -eq 'Editor') {
        if ($PIECycles -gt 1) {
            $Done = @(Select-String -LiteralPath $Log -Pattern 'M1Cycle session=\d+ index=\d+ round=\d+ resets=\d+')
            if ($Done.Count -ne 2 * $PIECycles) { throw "Incomplete PIE cycles, see $Log" }
        }
        foreach ($File in 'Editor.bmp','PIE/PIE_1_Spawn.png','PIE/PIE_1_Complete.png','PIE/PIE_2_Spawn.png','PIE/PIE_2_Complete.png') {
            $Image = Get-Item -LiteralPath (Join-Path $Out $File)
            if ($Image.LastWriteTime -lt $Start -or $Image.Length -le 54) { throw "Missing editor capture: $File" }
        }
    }
} elseif (!(Select-String -LiteralPath $Log -SimpleMatch 'M1Result PASS')) {
    throw "Replay failed, see $Log"
}
if ($ResetProof) {
    $Samples=@(Select-String -LiteralPath $Log -Pattern "Display: M1ResetProof run=$RunId .* posts=1 .* errors=0")
    if ($Samples.Count -ne 27) { throw 'Missing reset and recast samples' }
}
if ($OmitProof) {
    $Edges=@(Select-String -LiteralPath $Log -Pattern 'Display: M1OmitResult frame=(\d+) denied=(\d) started=(\d) ')
    if ($Edges.Count -ne 3 -or $Edges[0].Line -notmatch 'denied=1 started=0' -or $Edges[1].Line -notmatch 'denied=0 started=1' -or
        [int]$Edges[0].Matches[0].Groups[1].Value+1 -ne [int]$Edges[1].Matches[0].Groups[1].Value) { throw 'Missing adjacent dodge edges' }
}
if ($Mode -in 'Court','Shots','Movie','MotionMovie','Audit','Rocks','Hits','Checks','Dodge') {
    $Dir = if ($Mode -in 'Movie','MotionMovie') { 'Frames' } elseif ($Mode -eq 'Dodge') { if ($Unlocked) { 'FreeDodge' } else { 'Dodge' } } elseif ($Mode -eq 'Checks') { 'Audit' } elseif ($Mode -in 'Audit','Rocks','Hits') { $Mode } else { 'Shots' }
    $Frames = @(Get-ChildItem (Join-Path $Out $Dir) -Filter 'M1_*.png' | Where-Object { $_.LastWriteTime -ge $Start -and $_.Length -gt 0 })
    $Expected = if ($Mode -eq 'Court') { 6 } elseif ($Mode -eq 'MotionMovie') { 78*$FPS } elseif ($Mode -in 'Movie','MotionMovie') { [int](15.2*$FPS) } elseif ($Mode -eq 'Dodge') { [int](.6*$FPS) } elseif ($Mode -eq 'Checks') { 9 } elseif ($Mode -eq 'Hits') { 33 } elseif ($Mode -eq 'Rocks') { 27 } elseif ($Mode -eq 'Audit') { 20 } else { 18 }
    if ($Study -and $Mode -eq 'MotionMovie') {
        $Expected = if ($ResetProof) { 20*$FPS } elseif ($OmitProof) { 16*$FPS } elseif ($ResourceProof) { 46*$FPS } elseif ($RetryProof) { 26*$FPS } elseif ($JumpFollow) { 12*$FPS } elseif ($Wear) { 32*$FPS } elseif ($Footwork) { (8+4*[int]$Circle.IsPresent)*$FPS } elseif ($C3) { 54*$FPS } else { 30*$FPS }
    }
    if ($FistProof) {
        $Expected=4*(1+[int](.3*$FPS))
        foreach ($Slot in 16..19) {
            $Gap=@(Select-String -LiteralPath $Log -Pattern "Display: M1FistGap run=$RunId frame=([0-9]+) slot=$Slot .* noFX=1")
            if ($Gap.Count -ne 1) { throw "Missing first contact measurement for slot $Slot" }
            $Name='M1_{0:00000}.png' -f [int]$Gap[0].Matches[0].Groups[1].Value
            if ($Frames.Name -notcontains $Name) { throw "No paired contact frame $Name" }
        }
    }
    if ($Study -and $Mode -eq 'Court') {
        $Expected = @(Select-String -LiteralPath $Log -Pattern 'Display: M1Shot frame=').Count
        if ($Expected -lt 30) { throw 'Incomplete study' }
        if ($ResetProof -or $OmitProof) {
            $Markers=if ($ResetProof) { $Samples } else { $Edges }
            foreach ($Point in $Markers) {
                if ($Point.Line -notmatch ' frame=([0-9]+) ') { throw 'Missing sample index' }
                $Index=[int]$Matches[1]
                if ($OmitProof -and $Point.Line -match 'denied=0 started=0') { continue }
                foreach ($Number in $(if ($ResetProof) { $Index } else { ($Index-1),$Index })) {
                    if ($Frames.Name -notcontains ('M1_{0:00000}.png' -f $Number)) { throw "Missing frame $Number" }
                }
            }
        }
    }
    elseif ($Feedback) {
        $Events = @(Select-String -LiteralPath $Log -Pattern 'Display: M1Shot frame=')
        $Expected = $Events.Count
        if ($Expected -lt 20) { throw "Incomplete feedback checks: $Expected" }
        $Land = @(Select-String -LiteralPath $Log -Pattern 'Display: M1Event .* event=Land .* frame=(\d+)')
        if (!$Land.Count) { throw 'No landing events to inspect' }
        $RequiredFrames = @($Land | ForEach-Object { [int]$_.Matches[0].Groups[1].Value })
        $Cancel = [int](76.9*$FPS)
        $RequiredFrames += @(($Cancel-1),$Cancel,($Cancel+1))
        foreach ($Index in $RequiredFrames) {
            if (('M1_{0:D5}.png' -f $Index) -notin $Frames.Name) { throw "Missing feedback frame $Index" }
        }
    }
    if ($Portrait) { $Expected=22 }
    if ($CL05 -and $Mode -eq 'Shots') {
        $Expected = @(Select-String -LiteralPath $Log -Pattern 'Display: M1Shot frame=').Count
        if ($Expected -lt 21 -or ($FPS -eq 30 -and $Expected -ne 23)) { throw 'Missing CL05 startup samples' }
    }
    if ($Frames.Count -ne $Expected) { throw "Expected $Expected captures, got $($Frames.Count). See $Log" }
    foreach ($Frame in $Frames) {
        $Reader = [System.IO.File]::OpenRead($Frame.FullName)
        try {
            $Header = New-Object byte[] 24
            if ($Reader.Read($Header,0,24) -ne 24) { throw 'Invalid PNG' }
            [array]::Reverse($Header,16,4)
            [array]::Reverse($Header,20,4)
            if ([BitConverter]::ToInt32($Header,16) -ne $Width -or [BitConverter]::ToInt32($Header,20) -ne $Height) {
                throw "Wrong screenshot resolution, expected ${Width}x${Height}"
            }
        } finally { $Reader.Dispose() }
    }
    if ($Mode -in 'Movie','MotionMovie') {
        $Video = Join-Path $Out "$Mode-$FPS-$RunId.mp4"
        & ffmpeg -v error -y -framerate $FPS -i "$Out/Frames/M1_%05d.png" -frames:v $Expected -c:v libx264 -threads 4 -preset fast -crf 18 -pix_fmt yuv420p -movflags +faststart $Video
        if ($LASTEXITCODE -ne 0) { throw 'ffmpeg failed. Frames retained.' }
        Write-Output $Video
    }
}
if ($Mode -eq 'Realtime') {
    python -I "$PSScriptRoot/realtime.py" $Log
    if ($LASTEXITCODE) { throw "Real-time collection incomplete: $Log" }
}
Copy-Item -LiteralPath $Log -Destination $LatestLog
Write-Output $Log
