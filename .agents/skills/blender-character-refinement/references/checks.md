# 本地检查与五向对照

从项目根目录用 PowerShell 7 运行。使用 Blender 5.3、Python 3.11+ 和 Pillow。Blender 自带 bpy 与 NumPy。无需工坊、联网或安装 Blender 插件。只读受信任的本地文件。先把 `$before`、`$after`、`$concept` 设为本次修前、修后 .blend 和确认稿的实际路径。使用未占用的输出目录，失败后重跑换目录，避免误用旧帧。示例中的灯光、精度和裁切均应按本次资产核定。

```powershell
$blender = 'D:/Softwares/blender/blender.exe'
$tools = '.agents/skills/blender-character-refinement/scripts'
$out = 'Saved/FaceReview-' + [guid]::NewGuid().ToString('N')
function Invoke-CharacterReviewCheck([string]$script, [string[]]$options) {
    & $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$tools/$script.py" -- @options
    if ($LASTEXITCODE -ne 0) { throw "检查未完成 $script" }
}
```

通用查件和比较命令如下。

```powershell
Invoke-CharacterReviewCheck inspect_asset @('--input',$before,'--out',"$out/before.json")
Invoke-CharacterReviewCheck inspect_asset @('--input',$after,'--out',"$out/after.json")
$pair = @('--before',$before,'--after',$after)
Invoke-CharacterReviewCheck compare_geometry ($pair + @('--out',"$out/delta.json"))
```

## 先读报告

- `inspect_asset` 统计当前场景基础网格（含隐藏项）、三角、主 UV、材质、相机与图片。核对单位和对象，排查 `unresolved_paths`、`textures` 中的 missing / external / unverified。元数据能读不代表所有图像都解码正常，最终源件要离开临时目录重开并试渲。
- `compare_geometry` 比较同序基础网格。单网格允许改名，多网格按对象名配对。点序需有来源保证。单位、世界矩阵、拓扑、边和面序或主 UV 不兼容会失败，拓扑不同时跳过逐点比较。法线与纹理差异是待审项。新增 UV 要查是否有误切主渲染层。脚本未比较最终节点网络、变形或修改器求值。
- 有明确几何保护区时，在 `compare_geometry` 参数数组中加 `'--bounds-mm',xmin,ymin,zmin,xmax,ymax,zmax` 和可选 `'--max-mm',上限`。单位为世界毫米，检查位移两端。退出码非零先读日志和已写出的 errors。阈值只约束顶点，不约束法线、绘制或材质。
- 可重复加 `'--texture-pair','旧图像名','新图像名'` 检查同尺寸、同色彩空间的单张内嵌图像。比较 Blender 解码的 RGBA，Alpha 解释不同仅在两图全不透明时可比。新增透明层用 `'--coverage','新图像名'` 统计非零 Alpha。名称取自清单的 textures.name。像素框以左下为原点，包含两端。范围包含保护边，不等于涂到了整块网格。稀疏岛跨图时查 UV 和面号。8K 浮点 RGBA 单缓冲约 1 GiB，内存紧张时分次验。

## UV 与纹理

```powershell
# 尺寸要与被查 UV 实际采样的图像一致。未指定 --uv 时用各网格主渲染 UV。
Invoke-CharacterReviewCheck audit_uv @('--input',$after,'--size',2048,2048,'--out',"$out/uv.json")
```

局部检查加 `--uv 图层名`，可复用 `--bounds-mm` 选区。按三角重心落入闭区间选整面，报告的原多边形编号从 0 开始。等效密度为有效三角形的纹素总面积除以世界总面积再开平方。检查有效面积、方向、退化、超界和 `partial_missing_uv`。各层有效面不同就不能直接宣称精度提升倍数。无层、无命中或报告已存在会失败。密度无法证明是否重叠、是否串色或细节是否恢复。

## 出图与拼板

供自包含的静态棚拍副本使用。一个视图层，只放被审的可见静态网格、灯、相机。贴图内嵌。排除父级、实例、动画、约束、修改器、形态键和隐藏渲染集合等干扰。默认使用活动正面正交相机，也可用 `--camera` 指定两件同名机位。相机保持直立、水平、无景深，方形像素，Z 向上。人物朝镜头，正向绕 Z 拍人物左侧。转轴默认世界原点，可传 `--pivot X Y Z`，这里用 **Blender 世界单位**。先用低分辨率核非对称标记、面部占比和侧面是否出框。

```powershell
Invoke-CharacterReviewCheck render_comparison ($pair + @('--concept',$concept,'--out',"$out/frames",'--size',1600,'--samples',16,'--rear'))
```

脚本先对照机位、主要灯光参数、曝光、帧和网格变换。修后网格只在内存中换到修前棚拍场景，两组统一使用修前世界、相机、灯光、色彩管理和正方形 Cycles 原帧，禁用合成和序列编辑。灰模统一中性材质，保留顶点法线。此方法不验证两份原场景所有节点相同。五向共 20 帧，加 `--rear` 共 24 帧。最后写 manifest.json。源或原帧校验不符、缺图或没有清单均不交付。

拼板用外部 Python。下面的归一化坐标仅示范语法，先在本次原帧上选框。坐标顺序为左、上、右、下，左上角为原点。`--focus` 可选，截确认稿重点局部。重复传 `--detail 标签 机位 四个坐标`，五向最多 6 组，加背面最多 7 组，最后一组兼作灰模放大区。机位可用 front、left38、right38、left90、right90 和选拍的 rear。中文字体默认微软雅黑，可用 `--font` 指定可读字体文件。

```powershell
python -I -B -X utf8 "$tools/build_review_board.py" --frames "$out/frames" --concept $concept --out "$out/review.png" --title '角色名 · 时期 · 服装 · 版本' --detail 眉眼 front 0.26 0.50 0.74 0.70 --detail 唇角 front 0.37 0.71 0.63 0.86
if ($LASTEXITCODE -ne 0) { throw '拼板失败' }
```

核对名称、确认稿版本、方向和裁切。PNG 元数据保留三份输入摘要和裁切参数。拼板校验清单中的源图及帧摘要，核验模型来源仍需对照查件报告的 sha256。仅等比缩放和同框裁切，不对原帧修色或补画。

如查看器无法显示大图，可在临时目录做小预览核布局，仍以原帧和高清板判断瑕疵。

```powershell
python -I -B -X utf8 -c 'from PIL import Image; import sys; im=Image.open(sys.argv[1]); im.thumbnail((1680,1200)); im.save(open(sys.argv[2],"xb"),format="PNG")' "$out/review.png" "$out/preview.png"
```
