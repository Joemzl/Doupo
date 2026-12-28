# ART-30 · 萧炎／少年期／青衣

本例限第一章第一关后山修炼。用户在 2026-12-28 终审通过 Blender 静态精修。下面的坐标、比例、密度和判据来自这一次已经完成的修改，**不作为新角色的参数或默认容差**。

## 版本和定位

| 用途 | 版本与 SHA-256 前缀 |
| --- | --- |
| 视觉标准 | [青衣 v01](../../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/XiaoYan_Teen_QingYi_Concept_v01.png) `2aec6de5` |
| 制作基础 | MagicLomix ART-29 Full_v01 的 original.glb `c9171868`，保留全身原头 |
| 修前 | `17dc62a` 的 ART-30 眼神光小样 `5f08e374`，已加眼神光，不能当作原始 GLB |
| 修后 | `7b22624` 的同路径 .blend `d351f49f`，同名 PNG `0d74a1a4`。终审记录 `15b41f7`，项目进度锚点 art30-face |

正面看神态，人物左 38° 查内眼角残青和刘海下方假凸起，右 38° 查眉下双线、颊沟及嘴角，双侧和背面查耳上像耳朵的假起伏与发尖肤色。修前小样改善亮点，眉眼边界、角度问题仍在。合样时眉弓下翻的几排面角重复取色，调整局部 UV 和法线后双线消失。保持原斜刘海、压眉、瞳位、少年下颌和微扬浅笑。右 38° 远眼被原发束遮挡，左 38° 远眼睑有小亮面，右侧眉根留小折面。

## 本地复验

在有 ART-30 历史和本地 LFS 对象的工作区运行。以下 PowerShell 只读 Git 元数据与缓存，找不到原件时先取得对应的本地资料，不用另一版代替。先执行[命令说明](../references/checks.md)开头的变量及函数定义，暂不执行检查，再设路径。若已在其他版本上继续精修，把 `$after` 指向下列 SHA 对应的本地文件。

```powershell
$root = 'SourceArt/Characters/XiaoYan/Teen/QingYi'
$after = "$root/Model/ART30/XiaoYan_Teen_QingYi_ART30.blend"
$concept = "$root/Concept/XiaoYan_Teen_QingYi_Concept_v01.png"
$media = ((git lfs env | Select-String '^LocalMediaDir=').Line -replace '^LocalMediaDir=', '')
$oid = '5f08e374901b5172e40686bbf3e719ee3c9306075f669a954e3c28450499e4a2'
$local = Join-Path $media "5f/08/$oid"
if ((Get-FileHash -LiteralPath $local -ErrorAction Stop).Hash -ne $oid) { throw '修前版本不符' }
if ((Get-FileHash -LiteralPath $after -ErrorAction Stop).Hash -notlike 'd351f49f*') { throw '修后版本不符' }
if ((Get-FileHash -LiteralPath $concept -ErrorAction Stop).Hash -notlike '2aec6de5*') { throw '确认稿不符' }
New-Item -ItemType Directory -Path $out -ErrorAction Stop | Out-Null
$before = "$out/before.blend"
Copy-Item -LiteralPath $local -Destination $before -ErrorAction Stop
$pair = @('--before',$before,'--after',$after)
Invoke-CharacterReviewCheck inspect_asset @('--input',$after,'--out',"$out/after.json")
Invoke-CharacterReviewCheck compare_geometry ($pair + @('--out',"$out/delta.json",'--bounds-mm',-28,-113,1476,26,-94,1489,'--max-mm',0.25,'--texture-pair','NormalGL_ff53806d-8533-4fcb-a3e8-e54dbdbb4cf5','ART30 • Local relief corrections','--coverage','QY_HairFinish_8192'))
$eye = @('--input',$after,'--bounds-mm',-76,-125,1508,73,-49,1590)
Invoke-CharacterReviewCheck audit_uv ($eye + @('--size',2048,2048,'--out',"$out/base.json"))
Invoke-CharacterReviewCheck audit_uv ($eye + @('--size',2048,1024,'--uv','QY_EyeDetail','--out',"$out/eye.json"))
Invoke-CharacterReviewCheck render_comparison ($pair + @('--concept',$concept,'--out',"$out/frames",'--size',1080,'--samples',10,'--rear'))
python -I -B -X utf8 "$tools/build_review_board.py" --frames "$out/frames" --concept $concept --out "$out/review.png" --title '萧炎  /  少年期  ·  青衣    ART-30  工具回归' --focus .016 0 .440 .753 --detail 右鬓发尖 front .17 .58 .40 .735 --detail 左颊与耳前 left38 .37 .63 .61 .79 --detail 右颊折痕 right38 .30 .65 .54 .81 --detail 眉眼 right38 .42 .50 .68 .66 --detail 内眼角 left38 .26 .54 .50 .70 --detail 后发 rear .77 .54 .96 .70 --detail 嘴角 front .37 .71 .63 .86
if ($LASTEXITCODE -ne 0) { throw '拼板失败' }
```

## 如何解释结果

- 131,519 点、239,460 三角，主 UV、面序、世界变换不变。唇缘 118 点位移，最大约 0.242 mm。收紧至 0.24 mm 应失败。眉弓与唇缘法线变更需结合灰模。颊沟大多来自贴图，鼻底脏点和下颌假线一并减淡，没有重塑鼻颏。
- 六张贴图内嵌。原底色与 ORM 摘要不变，法线图差异 43,394 纹素。发束修色层非零 Alpha 478,760 纹素，含保护边，约占 8K 图集 0.713%。这些数值无法单独证明衣装未被误涂。
- 同一眼区选中 6,519 个三角。主 UV 等效密度约 1.13 纹素/mm。附加层有 4,151 个有效三角，约 10.16 纹素/mm，另有 2,368 个三角未展开。原制作另测虹膜横向约 30 → 290 纹素，两种数值口径不同。
- 附加层面 148437 的一个角越出 V 下界约 4.95 纹素。实际节点用 CLIP，Alpha 驱动混合，邻域向外扩 16 纹素仍全透明。原分辨率下未见串色，保留告警，换采样方式或重烘后须重查。
- 本次 24 张工具验证帧另含后发，分辨率与排版不同于用户终审板。只在临时目录回归，不覆盖原证据。未验绑定、动作、粗 MIP 与 UE。
