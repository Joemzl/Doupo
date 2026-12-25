extends CanvasLayer
## 极简 HUD：左下三资源条、底部斗技栏、顶部木桩数据、中央提示与操作说明。

const COLOR_FLAME := Color(0.157, 0.878, 0.627)
const COLOR_GOLD := Color(1.0, 0.596, 0.188)
const MSG_COLOR := Color(0.55, 1.0, 0.82)
const SLOT_W := 100.0
const SLOT_H := 64.0
const SLOT_GAP := 10.0

var _font: SystemFont
var _root: Control
var _hp_fill: ColorRect
var _douqi_fill: ColorRect
var _flame_fill: ColorRect
var _flame_pulse: ColorRect
var _hp_label: Label
var _douqi_label: Label
var _flame_label: Label
var _flame_ready: Label
var _target_box: Control
var _target_hp_fill: ColorRect
var _target_stagger_fill: ColorRect
var _target_hp_label: Label
var _target_state_label: Label
var _center_msg: Label
var _center_sub: Label
var _skill_boxes: Array[Dictionary] = []
var _flame_timer_label: Label
var _combo_label: Label
var _target_name_label: Label
var _prompt_label: Label
var _overlay: Control
var _overlay_title: Label
var _overlay_body: Label
var _time := 0.0
var _msg_timer := 0.0
var _center_hidden := false

const BAR_W := 300.0
const BAR_H := 16.0


func _ready() -> void:
	_font = SystemFont.new()
	_font.font_names = PackedStringArray(["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "PingFang SC", "sans-serif"])
	_font.font_weight = 600
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)
	_build_player_panel()
	_build_target_panel()
	_build_skill_panel()
	_build_center()
	_build_prompt()
	_build_help()
	_build_overlay()


func _mk_label(text: String, size: int, color: Color = Color.WHITE) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_override("font", _font)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	l.add_theme_constant_override("outline_size", 5)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _mk_panel(pos: Vector2, size: Vector2, bg: Color = Color(0.03, 0.04, 0.06, 0.55)) -> ColorRect:
	var c := ColorRect.new()
	c.color = bg
	c.position = pos
	c.size = size
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(c)
	return c


func _mk_bar(parent: Control, pos: Vector2, size: Vector2, color: Color) -> ColorRect:
	var back := ColorRect.new()
	back.color = Color(0.1, 0.1, 0.12, 0.9)
	back.position = pos
	back.size = size
	back.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(back)
	var fill := ColorRect.new()
	fill.color = color
	fill.position = Vector2.ZERO
	fill.size = size
	fill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	back.add_child(fill)
	return fill


func _build_player_panel() -> void:
	var panel := _mk_panel(Vector2(24, 592), Vector2(372, 110), Color(0.03, 0.04, 0.06, 0.5))
	panel.position = Vector2(24, 592)
	panel.size = Vector2(392, 108)
	var name_l := _mk_label("萧炎 · 玄重尺", 16, Color(0.95, 0.9, 0.8))
	name_l.position = Vector2(14, 6)
	panel.add_child(name_l)
	var hp_bg := ColorRect.new(); hp_bg.color = Color(0.1, 0.1, 0.12, 0.9); hp_bg.position = Vector2(14, 34); hp_bg.size = Vector2(BAR_W, BAR_H + 4); panel.add_child(hp_bg)
	_hp_fill = ColorRect.new(); _hp_fill.color = Color(0.86, 0.22, 0.22); _hp_fill.position = Vector2.ZERO; _hp_fill.size = Vector2(BAR_W, BAR_H + 4); hp_bg.add_child(_hp_fill)
	_hp_label = _mk_label("100 / 100", 13, Color.WHITE); _hp_label.position = Vector2(BAR_W + 16, 31); panel.add_child(_hp_label)
	var dq_bg := ColorRect.new(); dq_bg.color = Color(0.1, 0.1, 0.12, 0.9); dq_bg.position = Vector2(14, 58); dq_bg.size = Vector2(BAR_W, BAR_H - 2); panel.add_child(dq_bg)
	_douqi_fill = ColorRect.new(); _douqi_fill.color = Color(1.0, 0.68, 0.22); _douqi_fill.position = Vector2.ZERO; _douqi_fill.size = Vector2(BAR_W, BAR_H - 2); dq_bg.add_child(_douqi_fill)
	_douqi_label = _mk_label("斗气 50 / 100", 13, Color(1.0, 0.8, 0.45)); _douqi_label.position = Vector2(BAR_W + 16, 54); panel.add_child(_douqi_label)
	var fl_bg := ColorRect.new(); fl_bg.color = Color(0.1, 0.1, 0.12, 0.9); fl_bg.position = Vector2(14, 80); fl_bg.size = Vector2(BAR_W, BAR_H - 4); panel.add_child(fl_bg)
	_flame_fill = ColorRect.new(); _flame_fill.color = Color(0.25, 0.55, 0.5); _flame_fill.position = Vector2.ZERO; _flame_fill.size = Vector2(BAR_W, BAR_H - 4); fl_bg.add_child(_flame_fill)
	_flame_pulse = ColorRect.new(); _flame_pulse.color = Color(0.4, 1.0, 0.8, 0.0); _flame_pulse.position = Vector2.ZERO; _flame_pulse.size = Vector2(BAR_W, BAR_H - 4); fl_bg.add_child(_flame_pulse)
	_flame_label = _mk_label("异火 0 / 100", 13, Color(0.55, 0.85, 0.78)); _flame_label.position = Vector2(BAR_W + 16, 76); panel.add_child(_flame_label)
	_flame_ready = _mk_label("", 14, Color(0.5, 1.0, 0.82)); _flame_ready.position = Vector2(300, 6); panel.add_child(_flame_ready)


func _build_target_panel() -> void:
	_target_box = Control.new()
	_target_box.position = Vector2(440, 18)
	_target_box.size = Vector2(400, 96)
	_target_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_target_box)
	var bg := ColorRect.new(); bg.color = Color(0.03, 0.04, 0.06, 0.5); bg.size = Vector2(400, 92); _target_box.add_child(bg)
	_target_name_label = _mk_label("试炼木桩", 17, Color(0.95, 0.9, 0.85)); _target_name_label.position = Vector2(12, 4); _target_box.add_child(_target_name_label)
	_target_state_label = _mk_label("", 14, Color(1.0, 0.85, 0.4)); _target_state_label.position = Vector2(250, 6); _target_box.add_child(_target_state_label)
	var hp_bg := ColorRect.new(); hp_bg.color = Color(0.1, 0.1, 0.12, 0.9); hp_bg.position = Vector2(12, 34); hp_bg.size = Vector2(376, 16); _target_box.add_child(hp_bg)
	_target_hp_fill = ColorRect.new(); _target_hp_fill.color = Color(0.86, 0.24, 0.26); _target_hp_fill.size = Vector2(376, 16); hp_bg.add_child(_target_hp_fill)
	_target_hp_label = _mk_label("", 12, Color.WHITE); _target_hp_label.position = Vector2(300, 33); _target_box.add_child(_target_hp_label)
	var st_bg := ColorRect.new(); st_bg.color = Color(0.1, 0.1, 0.12, 0.9); st_bg.position = Vector2(12, 56); st_bg.size = Vector2(376, 9); _target_box.add_child(st_bg)
	_target_stagger_fill = ColorRect.new(); _target_stagger_fill.color = Color(0.95, 0.88, 0.55); _target_stagger_fill.size = Vector2(376, 9); st_bg.add_child(_target_stagger_fill)
	_combo_label = _mk_label("", 15, Color(1.0, 0.85, 0.5)); _combo_label.position = Vector2(12, 68); _target_box.add_child(_combo_label)


func _build_skill_panel() -> void:
	var total_w := SLOT_W * 3.0 + SLOT_GAP * 2.0
	var start_x := 640.0 - total_w * 0.5
	for i in 3:
		var holder := Control.new()
		holder.position = Vector2(start_x + i * (SLOT_W + SLOT_GAP), 634)
		holder.size = Vector2(SLOT_W, SLOT_H)
		holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_root.add_child(holder)
		var bg := ColorRect.new(); bg.color = Color(0.07, 0.08, 0.1, 0.8); bg.size = Vector2(SLOT_W, SLOT_H); bg.mouse_filter = Control.MOUSE_FILTER_IGNORE; holder.add_child(bg)
		# 冷却遮罩：从上往下按剩余冷却比例覆盖
		var cd_mask := ColorRect.new(); cd_mask.color = Color(0, 0, 0, 0.62); cd_mask.size = Vector2(SLOT_W, 0); cd_mask.mouse_filter = Control.MOUSE_FILTER_IGNORE; holder.add_child(cd_mask)
		var border := ColorRect.new(); border.color = COLOR_GOLD; border.size = Vector2(SLOT_W, 3); border.mouse_filter = Control.MOUSE_FILTER_IGNORE; holder.add_child(border)
		var key_l := _mk_label(str(i + 1), 13, Color(0.85, 0.85, 0.88)); key_l.position = Vector2(6, 4); holder.add_child(key_l)
		var name_l := _mk_label("", 15, Color.WHITE); name_l.position = Vector2(0, 18); name_l.size = Vector2(SLOT_W, 22); name_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; holder.add_child(name_l)
		var cost_l := _mk_label("", 11, Color(1.0, 0.8, 0.45)); cost_l.position = Vector2(0, 42); cost_l.size = Vector2(SLOT_W, 18); cost_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; holder.add_child(cost_l)
		var cd_l := _mk_label("", 22, Color.WHITE); cd_l.position = Vector2(SLOT_W - 46, 0); cd_l.size = Vector2(42, 26); cd_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT; holder.add_child(cd_l)
		_skill_boxes.append({"holder": holder, "bg": bg, "mask": cd_mask, "border": border, "name": name_l, "cost": cost_l, "cd": cd_l})
	_flame_timer_label = _mk_label("", 16, COLOR_FLAME)
	_flame_timer_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_flame_timer_label.position = Vector2(start_x, 606)
	_flame_timer_label.size = Vector2(total_w, 24)
	_root.add_child(_flame_timer_label)


func _build_center() -> void:
	_center_msg = _mk_label("", 30, Color(0.55, 1.0, 0.82))
	_center_msg.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_center_msg.position = Vector2(340, 436)
	_center_msg.size = Vector2(600, 44)
	_root.add_child(_center_msg)
	_center_sub = _mk_label("", 16, Color(0.9, 0.9, 0.9))
	_center_sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_center_sub.position = Vector2(340, 482)
	_center_sub.size = Vector2(600, 26)
	_root.add_child(_center_sub)


func _build_help() -> void:
	var help := _mk_label(
		"WASD 移动 · 鼠标 视角 · 左键 普攻 · 空格 闪避 · Tab 锁定 · E 交互\nShift 加速跑 · 右键 格挡 · Ctrl 跳跃 · 1/2/3 斗技 · R 青莲焚身 · F5 重置 · Esc 释放鼠标",
		13, Color(0.82, 0.84, 0.88))
	help.position = Vector2(28, 548)
	help.size = Vector2(440, 40)
	_root.add_child(help)
	var tag := _mk_label("切片 4 · 紫晶翼狮王", 13, Color(0.6, 0.65, 0.72))
	tag.position = Vector2(24, 18)
	_root.add_child(tag)


func _build_prompt() -> void:
	_prompt_label = _mk_label("", 20, Color(0.55, 1.0, 0.82))
	_prompt_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt_label.position = Vector2(340, 512)
	_prompt_label.size = Vector2(600, 30)
	_root.add_child(_prompt_label)


func _build_overlay() -> void:
	_overlay = Control.new()
	_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_overlay.visible = false
	_root.add_child(_overlay)
	var dim := ColorRect.new()
	dim.color = Color(0.02, 0.02, 0.04, 0.72)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_overlay.add_child(dim)
	_overlay_title = _mk_label("", 46, Color(0.55, 1.0, 0.82))
	_overlay_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_overlay_title.position = Vector2(240, 230)
	_overlay_title.size = Vector2(800, 64)
	_overlay.add_child(_overlay_title)
	_overlay_body = _mk_label("", 20, Color(0.92, 0.92, 0.95))
	_overlay_body.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_overlay_body.position = Vector2(240, 320)
	_overlay_body.size = Vector2(800, 140)
	_overlay.add_child(_overlay_body)


func hide_overlay() -> void:
	if _overlay:
		_overlay.visible = false
	_center_hidden = false


func _clear_center() -> void:
	_center_hidden = true
	_msg_timer = 0.0
	_center_msg.text = ""
	_center_sub.text = ""
	_center_msg.modulate.a = 0.0
	_center_sub.modulate.a = 0.0
	_prompt_label.text = ""
	_target_box.visible = false


func show_victory(stats: Dictionary) -> void:
	_clear_center()
	_overlay_title.text = "试炼通过 · 异火核心已炼化"
	_overlay_title.add_theme_color_override("font_color", Color(0.55, 1.0, 0.82))
	_overlay_body.text = "用时  %.1f 秒\n受伤  %d 次  ·  极限闪避  %d 次\n\n按 F5 再来一局" % [float(stats.get("time", 0.0)), int(stats.get("hits", 0)), int(stats.get("perfect", 0))]
	_overlay.visible = true


func show_defeat(stats: Dictionary) -> void:
	_clear_center()
	_overlay_title.text = "试炼失败"
	_overlay_title.add_theme_color_override("font_color", Color(1.0, 0.55, 0.45))
	_overlay_body.text = "坚持 %.1f 秒  ·  极限闪避 %d 次\n\n按 F5 从平台入口重新挑战" % [float(stats.get("time", 0.0)), int(stats.get("perfect", 0))]
	_overlay.visible = true


func flash_message(text: String, sub: String = "", duration: float = 1.1, color: Color = MSG_COLOR) -> void:
	_center_msg.text = text
	_center_sub.text = sub
	_center_hidden = false
	_center_msg.add_theme_color_override("font_color", color)
	_center_msg.modulate.a = 1.0
	_center_sub.modulate.a = 1.0
	_msg_timer = duration


func _process(delta: float) -> void:
	_time += delta
	if _msg_timer > 0.0:
		_msg_timer -= delta
		if _msg_timer < 0.35:
			_center_msg.modulate.a = maxf(0.0, _msg_timer / 0.35)
			_center_sub.modulate.a = _center_msg.modulate.a


func update_state(s: Dictionary) -> void:
	var hp := float(s.hp)
	var hp_max := float(s.hp_max)
	_hp_fill.size.x = BAR_W * clampf(hp / hp_max, 0.0, 1.0)
	_hp_label.text = "%d / %d" % [int(ceil(hp)), int(hp_max)]
	var dq := float(s.douqi)
	_douqi_fill.size.x = BAR_W * clampf(dq / float(s.douqi_max), 0.0, 1.0)
	_douqi_label.text = "斗气 %d" % int(floor(dq))
	var fl := float(s.flame)
	var flame_active := bool(s.get("flame_active", false))
	_flame_fill.size.x = BAR_W * clampf(fl / float(s.flame_max), 0.0, 1.0)
	var flame_unlocked := bool(s.get("flame_unlocked", false))
	if not flame_unlocked:
		_flame_label.text = "异火 未解锁"
	elif flame_active:
		_flame_label.text = "青莲 %.1fs" % float(s.get("flame_time_left", 0.0))
	else:
		_flame_label.text = "异火 %d" % int(floor(fl))
	_flame_fill.color = COLOR_FLAME if (flame_active or fl >= float(s.flame_max)) else Color(0.25, 0.55, 0.5)
	if flame_active:
		_flame_pulse.color.a = 0.0
		_flame_ready.text = ""
	elif fl >= float(s.flame_max) and bool(s.get("flame_unlocked", false)):
		var pulse := 0.5 + 0.5 * sin(_time * 6.0)
		_flame_pulse.color = Color(0.5, 1.0, 0.82, 0.25 + 0.45 * pulse)
		_flame_ready.text = "[R] 青莲焚身"
		_flame_ready.modulate.a = 0.55 + 0.45 * pulse
	else:
		_flame_pulse.color.a = 0.0
		_flame_ready.text = ""
	# 斗技栏
	var skills: Array = s.get("skills", [])
	for i in mini(skills.size(), _skill_boxes.size()):
		var sk: Dictionary = skills[i]
		var box: Dictionary = _skill_boxes[i]
		var cd := float(sk.cd)
		var usable := cd <= 0.0 and bool(sk.affordable)
		(box.name as Label).text = String(sk.name)
		(box.cost as Label).text = "%d 斗气" % int(sk.cost)
		(box.cost as Label).add_theme_color_override("font_color", Color(1.0, 0.8, 0.45) if bool(sk.affordable) else Color(1.0, 0.4, 0.35))
		(box.cd as Label).text = ("%.1f" % cd) if cd > 0.0 else ""
		(box.mask as ColorRect).size.y = SLOT_H * clampf(cd / maxf(float(sk.cd_max), 0.001), 0.0, 1.0)
		(box.border as ColorRect).color = COLOR_FLAME if flame_active else COLOR_GOLD
		(box.border as ColorRect).size.y = 4.0 if flame_active else 3.0
		(box.name as Label).modulate = Color(1, 1, 1, 1.0 if usable else 0.45)
		(box.bg as ColorRect).color = Color(0.05, 0.16, 0.13, 0.85) if flame_active else Color(0.07, 0.08, 0.1, 0.8)
	if flame_active:
		var left := float(s.get("flame_time_left", 0.0))
		_flame_timer_label.text = "青莲焚身  %.1f 秒" % left
		_flame_timer_label.modulate.a = 1.0 if left > 2.0 else (0.5 + 0.5 * sin(_time * 14.0))
	else:
		_flame_timer_label.text = ""
	# 目标
	if s.has("target"):
		var t: Dictionary = s.target
		_target_box.visible = bool(t.get("show", true)) and not _overlay.visible
		if t.has("name"):
			_target_name_label.text = String(t.name)
		_target_hp_fill.size.x = 376.0 * clampf(float(t.hp) / float(t.hp_max), 0.0, 1.0)
		_target_hp_label.text = "%d / %d" % [int(ceil(float(t.hp))), int(t.hp_max)]
		_target_stagger_fill.size.x = 376.0 * clampf(float(t.stagger) / float(t.stagger_max), 0.0, 1.0)
		_target_stagger_fill.color = Color(1.0, 0.6, 0.25) if bool(t.broken) else Color(0.95, 0.88, 0.55)
		if bool(t.broken):
			_target_state_label.text = "破韧易伤 +30%%  %.1fs" % float(t.stagger_left)
		elif bool(t.get("enraged", false)):
			_target_state_label.text = "紫晶狂化" + ("  ·  灼烧 x%d" % int(t.burn) if int(t.burn) > 0 else "")
		else:
			_target_state_label.text = ("灼烧 x%d" % int(t.burn) if int(t.burn) > 0 else "")
		_combo_label.text = t.get("combo_text", "")
		_target_box.modulate.a = 1.0
	_prompt_label.text = "" if _overlay.visible else String(s.get("prompt", ""))
	# 动作状态
	var phase_txt: String = s.get("phase_text", "")
	if _center_hidden:
		_center_msg.text = ""
		_center_sub.text = ""
	elif _msg_timer <= 0.0:
		_center_msg.text = ""
		_center_sub.text = phase_txt
		_center_sub.modulate.a = 1.0
