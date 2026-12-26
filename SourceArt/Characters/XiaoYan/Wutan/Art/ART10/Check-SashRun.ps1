param(
    [ValidateSet('Doupo_ART10_Sash','Doupo_ART12_Sash_H35')]
    [string]$FlowId='Doupo_ART10_Sash'
)
$ErrorActionPreference='Stop'
$art=Join-Path $HOME '.magiclomix/studio/artstudio'
$folder=Join-Path $art "workflows/$FlowId"
$canvas=Get-ChildItem -LiteralPath $folder -Filter '*.artflow.json' -File
if(@($canvas).Count -ne 1){throw 'Ambiguous canvas'}
$j=Get-Content -Raw -LiteralPath $canvas.FullName -Encoding utf8 | ConvertFrom-Json -AsHashtable -Depth 100
$node=$j.bp.nodes | Where-Object {$_.id -eq 'm_sash'}
$ports=@('main_view','back_view','left_view','right_view')
$inputs=@{}
foreach($port in $ports){
 $edge=@($j.bp.edges | Where-Object {$_.to.nodeId -eq 'm_sash' -and $_.to.portId -eq $port})
 if($edge.Count -ne 1){throw "Wrong binding $port"}
 $n=$j.bp.nodes | Where-Object {$_.id -eq $edge[0].from.nodeId}
 if($n.typeId -ne 'input.image'){throw 'Expected direct image input'}
 $a=Get-FileHash -LiteralPath "$PSScriptRoot/Views/$port.png"
 $b=Get-FileHash -LiteralPath (Join-Path "$art/assets" $n.params.path)
 if($a.Hash -ne $b.Hash -or $b.Hash -ne $n.params.sha256){throw "Changed image $port"}
 $inputs[$port]=$a.Hash
}
"Canvas=$($j.flow_id) model=$($node.params.model) matchingViews=$($inputs.Count) recipeHash=$((Get-FileHash -LiteralPath $canvas.FullName).Hash)"
if($j.flow_id -cne $FlowId){throw 'Wrong flow ID'}
$records=@()
if(Test-Path -LiteralPath "$folder/runs"){
    $records=@(Get-ChildItem -LiteralPath "$folder/runs" -Filter '*.json' -File | Where-Object {$_.BaseName -match '^[a-f0-9-]{36}$'} | Sort-Object LastWriteTime)
}
if(!$records.Count){ "No recorded runs for $FlowId" }
foreach($file in $records){
 $r=Get-Content -Raw -LiteralPath $file.FullName -Encoding utf8 | ConvertFrom-Json -AsHashtable -Depth 100
 if($r.flow_id -cne $FlowId){throw "Unexpected run identity $($r.run_id)"}
 $plan=$r.plan|Where-Object {$_.node_id -eq 'm_sash'}
 $rc=$r.receipts|Where-Object {$_.node_id -eq 'm_sash'}
 $end=$r.node_states|Where-Object {$_.node_id -eq 'm_sash'}
 $cloud=$r.cloud_jobs|Where-Object {$_.node_id -eq 'm_sash'}
 $matched=@{}
 foreach($bind in $plan.input_bindings){
   $src=$r.plan|Where-Object {$_.node_id -eq $bind.node_id}
   if($inputs.ContainsKey($bind.target_port) -and $inputs[$bind.target_port] -eq $src.parameters.revision){$matched[$bind.target_port]=$true}
 }
 $verified=$false
 if($rc.output.relative_path -match '^ai-generated/[a-fA-F0-9]{64}/(?:original|consumer)\.glb$'){
   $glb=Join-Path "$art/assets" $rc.output.relative_path
   if(Test-Path -LiteralPath $glb){$verified=((Get-FileHash -LiteralPath $glb).Hash -eq $rc.output.revision)}
 }
 [pscustomobject]@{Run=$r.run_id;Model=$plan.parameters.model;Views=$matched.Count;State=$end.state;Cloud=$cloud.status;ErrorCode=$end.error_code;Reused=$rc.reused;Settlement=$cloud.settlement.state;Triangles=$rc.output.triangles;FileOK=$verified} | ConvertTo-Json -Compress
}
