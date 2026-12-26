# PowerShell 7 on Windows. The default only opens and closes the billing menu.
[CmdletBinding()]
param(
    [ValidatePattern('^Doupo_[A-Za-z0-9_]+$')]
    [string]$FlowId='Doupo_ART12_Sash_H35',
    [ValidatePattern('^[a-fA-F0-9]{64}$')]
    [string]$RecipeHash='B1F5FC24D9FB01A608A35974B17C1A3A89F6F86347277AB953A2972BF0C92D2A',
    [switch]$SubmitOnce
)
$ErrorActionPreference='Stop'
$art=Join-Path $HOME '.magiclomix/studio/artstudio'
$folder=Join-Path $art "workflows/$FlowId"
$recipe=Join-Path $folder "$FlowId.artflow.json"
function Assert-Recipe {
    if((Get-FileHash -LiteralPath $recipe).Hash -ne $RecipeHash){throw 'Recipe changed'}
    $j=Get-Content -Raw -LiteralPath $recipe | ConvertFrom-Json -AsHashtable
    $models=@($j.bp.nodes | Where-Object typeId -eq 'gen3d.image_to_high')
    $inputs=@($j.bp.nodes | Where-Object typeId -eq 'input.image')
    if($j.flow_id -cne $FlowId -or $models.Count -ne 1 -or $models[0].params.model -cne 'tripo-3d-3.5' -or
       $inputs.Count -ne 4 -or $j.bp.nodes.Count -ne 5 -or $j.bp.edges.Count -ne 4){throw 'Expected one H3.5 node with four images'}
    foreach($port in 'main_view','back_view','left_view','right_view'){
        $edge=@($j.bp.edges | Where-Object {$_.to.nodeId -eq $models[0].id -and $_.to.portId -eq $port})
        $src=@($inputs | Where-Object {$_.id -eq $edge[0].from.nodeId})
        if($edge.Count -ne 1 -or $src.Count -ne 1){throw "Missing input $port"}
    }
    if($SubmitOnce){
        foreach($sub in 'runs','tasks'){
            $path=Join-Path $folder $sub
            if((Test-Path -LiteralPath $path) -and (Get-ChildItem -LiteralPath $path -File -Force)){
                throw 'Existing run or task. Use a new workflow for a new job.'
            }
        }
    }
}
Assert-Recipe
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$ae=[Windows.Automation.AutomationElement]
$scope=[Windows.Automation.TreeScope]::Descendants
$all=[Windows.Automation.Condition]::TrueCondition
$select=[Windows.Automation.SelectionItemPattern]::Pattern
function Find-OneControl($list,$kind,$name){
    $found=@($list | Where-Object {$_.Current.ControlType.ProgrammaticName -eq "ControlType.$kind" -and $_.Current.Name -ceq $name})
    if($found.Count -ne 1){throw "Expected one $kind $name, got $($found.Count)"}
    return $found[0]
}
function Get-WorkshopPanel {
    $ids=@(Get-Process -Name MagicLomix | Where-Object Path -eq 'D:\Softwares\MagicLomix\MagicLomix.exe' | ForEach-Object Id)
    $windows=@($ae::RootElement.FindAll([Windows.Automation.TreeScope]::Children,$all) |
        Where-Object {$_.Current.ProcessId -in $ids -and $_.Current.Name -eq '智能体'})
    if($windows.Count -ne 1){throw 'Open exactly one MagicLomix agent window'}
    $controls=$windows[0].FindAll($scope,$all)
    $tab=Find-OneControl $controls TabItem "$FlowId, 编辑器组1"
    if(!$tab.GetCurrentPattern($select).Current.IsSelected){throw 'Wrong active tab'}
    $doc=Find-OneControl $controls Document 'MagicLomix Art Workshop'
    $content=$doc.FindAll($scope,$all)
    $null=Find-OneControl $controls Text $FlowId
    $bill=Find-OneControl $content Button '扣费渠道'
    $walker=[Windows.Automation.TreeWalker]::RawViewWalker
    $footer=$walker.GetParent($walker.GetParent($bill))
    $run=Find-OneControl ($footer.FindAll($scope,$all)) Button '运行'
    $panel=$walker.GetParent($footer).FindAll($scope,$all)
    foreach($label in '模型生成','Tripo H3.5','参考图片 · 4/4'){$null=Find-OneControl $panel Text $label}
    $multi=Find-OneControl $panel Button '多视图 多视图'
    if($multi.GetCurrentPattern([Windows.Automation.TogglePattern]::Pattern).Current.ToggleState -ne 'On'){throw 'Wrong view mode'}
    if($run.Current.IsOffscreen -or !$run.Current.IsEnabled -or $bill.Current.IsOffscreen){throw 'Show enabled Run and billing controls'}
    $menu=$bill.GetCurrentPattern([Windows.Automation.ExpandCollapsePattern]::Pattern)
    if($menu.Current.ExpandCollapseState -ne 'Collapsed'){throw 'Close billing menu first'}
    return @{Menu=$menu;Doc=$doc;Action=$run.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern)}
}
$ui=Get-WorkshopPanel
try {
    $ui.Menu.Expand()
    Start-Sleep -Milliseconds 500
    $options=$ui.Doc.FindAll($scope,$all)
    $personal=Find-OneControl $options RadioButton '个人积分'
    $team=Find-OneControl $options RadioButton '团队积分'
    if(!$personal.GetCurrentPattern($select).Current.IsSelected -or $team.GetCurrentPattern($select).Current.IsSelected){
        throw 'Personal points not selected'
    }
} finally {
    if($ui.Menu.Current.ExpandCollapseState -eq 'Expanded'){$ui.Menu.Collapse()}
    Start-Sleep -Milliseconds 400
}
Assert-Recipe
$ui=Get-WorkshopPanel
"Verified $FlowId | Tripo H3.5 | 4/4 | personal points | panel Run supports Invoke"
if(!$SubmitOnce){'Preflight only. No job submitted.';return}
# Never retry, even if Invoke times out or the app shows a confirmation.
$locks=Join-Path $PSScriptRoot '../../../../../../Saved/ART12'
$null=[IO.Directory]::CreateDirectory($locks)
$marker=Join-Path $locks "$FlowId.pending"
[IO.File]::Open($marker,[IO.FileMode]::CreateNew).Dispose()
$ui.Action.Invoke()
"Sent one Run action. Verify a new run receipt before treating it as submitted. Marker: $marker"
$deadline=[DateTime]::UtcNow.AddSeconds(30)
do {
    Start-Sleep -Milliseconds 750
    $runs=Join-Path $folder 'runs'
    if(!(Test-Path -LiteralPath $runs)){continue}
    $records=@(Get-ChildItem -LiteralPath $runs -File -Filter '*.json' | Where-Object BaseName -match '^[a-f0-9-]{36}$')
    if(!$records.Count){continue}
    if($records.Count -ne 1){throw 'Ambiguous run history. Check the workshop.'}
    try {$r=Get-Content -Raw -LiteralPath $records[0].FullName | ConvertFrom-Json -AsHashtable}
    catch {continue} # The app may still be writing the receipt.
    if($r.flow_id -cne $FlowId -or $r.run_id -ne $records[0].BaseName){throw 'Unexpected run identity'}
    $plan=@($r.plan | Where-Object {$_.parameters.model -ceq 'tripo-3d-3.5'})
    if($plan.Count -ne 1){continue}
    $id=$plan[0].node_id
    $local=$r.node_states | Where-Object node_id -eq $id
    $cloud=$r.cloud_jobs | Where-Object node_id -eq $id
    "Workshop run=$($r.run_id) node=$id local=$($local.state) cloud=$($cloud.status)"
    return
} while([DateTime]::UtcNow -lt $deadline)
throw 'No matching workshop receipt within 30s. Inspect the UI and history. Do not retry.'
