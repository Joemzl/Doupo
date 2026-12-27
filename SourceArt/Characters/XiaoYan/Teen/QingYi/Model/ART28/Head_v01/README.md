# ART-28 · 萧炎 · 少年期 · 青衣 · 含发头部首件

[精修头与转视闭眼验证](Edit/README.md)。第一章第一关 1-3 后山，交主美审形、TA-10 评估试绑。仅供项目内部审核。四端口来源为 ART-27 `65a8a89` 的 H01–04。[原始 GLB](Received/original.glb) · [脱敏回执与端口](Received/manifest.json) · [同光六向](Review.png) · [网格读回](Review/mesh.json)

![六机位同光，基础色与灰模交错](Review.png)

## 单次运行记录

2026-12-27 北京时间 21:36 用户确认当前个人积分渠道后，制作人只放行本次头部。已查 11 个工作树，原画布无历史或 pending，提交前与 `6a20b24` 清单同摘要。个人积分已选，未选团队。21:37:54 触发一次，保留 pending，未重复执行，未动全身。运行 `0d77dbe5-62aa-43fe-86aa-4bb214702950`，m_head 的本地和云端均 succeeded，request_id 与 job_id 一致。四路 plan、原件摘要和回执摘要均复验通过。原始回执只留本机。reused=true、history_reused=false、observed_original_request=true。仅能证明本次取回此输出，无法断言全新推理。估价未知，实际用量未列，结算 unknown，不作零消耗判断。

## 空场检查与配准

- Blender 5.3.0 离线空场，单网格 46,521 点、79,770 三角面，单材质、一套 0–1 UV，Color、ORM、NormalGL 三张内嵌 2048² 图。分离索引下有 204 个连通区和 12,864 条边界边。临时副本 1e-6 原始单位按位置合并后 39,883 点，面数不变，非流形边 0。不能把贴图接缝算作可拆发束。未验 UV 重叠、面间自交及游戏端烘焙。
- 原导入脸朝 +X。绕 Z 转 −90° 后朝 −Y，人物左为 +X，H03 侧面鼻尖朝画面左。按颏底和发尖等比乘 0.29767105，脚底参考 0，颈根前后中点对 Y=0。发尖 174 cm、下颌 146.8 cm、颈底 145.32 cm。正面 896 图眼线约 y=535，折算 156.49 cm，比目标 155.9 高约 0.59 cm，接近但略超 ±0.5 cm。颈深暂按截面，待全身验证。未改骨架。
- 基础色和灰模都用相同漫反射与固定三灯，去除法线、金属和粗糙度干扰。原始材质仍在 GLB。正面保留偏分尖发、蓝眼与嘴角。两侧 38° 远眼可见量不对称，人物右侧看远眼受刘海遮挡更多。鼻翼暗坑、鼻梁细线和嘴部浮雕偏重。后发尖低于 148.2 cm 领线，需随头测试俯仰及转头，单张正交图不能判穿插。
- 灰模可见虹膜轮廓烙在表面，眼白、瞳孔均无独立眼球。初步可做整体 head 刚性试转。眼区需按实模拆眼窝，重排双睑环线，分出双侧眼球和虹膜后试 ±15° 水平、±10° 竖直、Blink 0/0.5/1/复开。后发需按发根和颈后真实分界留内面，再与立领联合复测。本件不可直接交正式表情绑定。

## 复验

从 ART-28 工作树根目录，以未占用的新输出目录执行。脚本只读原件，输出正、人物左/右 38°、人物左/右侧和背的两种通道。create-game-assets 的 asset_report 对四图、12 张 896² 和拼版通过，build_preview_sheet 拼版已目视复核。

~~~powershell
$d = 'SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART28'
$rec = "$d/Head_v01/Received"
python -I -B -X utf8 .agents/skills/magiclomix-modeling/scripts/check_tripo.py "$rec/manifest.json" --local
& 'D:/Softwares/blender/blender.exe' --background --factory-startup --offline-mode -t 6 --python-exit-code 1 --python "$d/review.py" -- $rec Saved/ART28/ReviewRepeat
~~~
