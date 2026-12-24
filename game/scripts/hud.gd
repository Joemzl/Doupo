extends CanvasLayer
## 极简 HUD：左下双资源条、底部斗技占位、顶部木桩数据、中央提示与操作说明。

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
var _combo_label: Label
var _time := 0.0
var _msg_timer := 0.0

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
	_build_help()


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
	var name_l := _mk_label("试炼木桩", 17, Color(0.95, 0.9, 0.85)); name_l.position = Vector2(12, 4); _target_box.add_child(name_l)
	_target_state_label = _mk_label("", 14, Color(1.0, 0.85, 0.4)); _target_state_label.position = Vector2(250, 6); _target_box.add_child(_target_state_label)
	var hp_bg := ColorRect.new(); hp_bg.color = Color(0.1, 0.1, 0.12, 0.9); hp_bg.position = Vector2(12, 34); hp_bg.size = Vector2(376, 16); _target_box.add_child(hp_bg)
	_target_hp_fill = ColorRect.new(); _target_hp_fill.color = Color(0.86, 0.24, 0.26); _target_hp_fill.size = Vector2(376, 16); hp_bg.add_child(_target_hp_fill)
	_target_hp_label = _mk_label("", 12, Color.WHITE); _target_hp_label.position = Vector2(300, 33); _target_box.add_child(_target_hp_label)
	var st_bg := ColorRect.new(); st_bg.color = Color(0.1, 0.1, 0.12, 0.9); st_bg.position = Vector2(12, 56); st_bg.size = Vector2(376, 9); _target_box.add_child(st_bg)
	_target_stagger_fill = ColorRect.new(); _target_stagger_fill.color = Color(0.95, 0.88, 0.55); _target_stagger_fill.size = Vector2(376, 9); st_bg.add_child(_target_stagger_fill)
	_combo_label = _mk_label("", 15, Color(1.0, 0.85, 0.5)); _combo_label.position = Vector2(12, 68); _target_box.add_child(_combo_label)


func _build_skill_panel() -> void:
	var names := ["1 吸掌", "2 八极崩", "3 焰分噬浪尺"]
	var hints := ["下一阶段", "下一阶段", "下一阶段"]
	for i in 3:
		var holder := Control.new()
		holder.position = Vector2(520 + i * 86, 628)
		holder.size = Vector2(76, 76)
		holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_root.add_child(holder)
		var bg := ColorRect.new(); bg.color = Color(0.07, 0.08, 0.1, 0.75); bg.size = Vector2(76, 76); holder.add_child(bg)
		var border := ColorRect.new(); border.color = Color(0.4, 0.4, 0.45, 0.8); border.size = Vector2(76, 3); holder.add_child(border)
		var name_l := _mk_label(names[i], 15, Color(0.75, 0.75, 0.78)); name_l.position = Vector2(6, 22); holder.add_child(name_l)
		var hint_l := _mk_label(hints[i], 11, Color(0.55, 0.55, 0.58)); hint_l.position = Vector2(8, 52); holder.add_child(hint_l)
		_skill_boxes.append({"holder": holder, "name": name_l})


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
		"WASD 移动 · 鼠标 视角 · 左键 三段普攻 · Shift 爆步闪避\nTab 锁定木桩 · F5 重置 · Esc 释放鼠标",
		13, Color(0.82, 0.84, 0.88))
	help.position = Vector2(28, 532)
	help.size = Vector2(420, 40)
	_root.add_child(help)
	var tag := _mk_label("手感切片 · Boss 平台", 13, Color(0.6, 0.65, 0.72))
	tag.position = Vector2(24, 18)
	_root.add_child(tag)


func flash_message(text: String, sub: String = "", duration: float = 1.1) -> void:
	_center_msg.text = text
	_center_sub.text = sub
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
	_flame_fill.size.x = BAR_W * clampf(fl / float(s.flame_max), 0.0, 1.0)
	_flame_label.text = "异火 %d" % int(floor(fl))
	if fl >= float(s.flame_max) and s.has("flame_unlocked") and bool(s.flame_unlocked):
		var pulse := 0.5 + 0.5 * sin(_time * 6.0)
		_flame_pulse.color = Color(0.5, 1.0, 0.82, 0.25 + 0.45 * pulse)
		_flame_ready.text = "[R] 青莲焚身"
		_flame_ready.modulate.a = 0.55 + 0.45 * pulse
	else:
		_flame_pulse.color.a = 0.0
		_flame_ready.text = ""
	# 目标
	if s.has("target"):
		var t: Dictionary = s.target
		_target_hp_fill.size.x = 376.0 * clampf(float(t.hp) / float(t.hp_max), 0.0, 1.0)
		_target_hp_label.text = "%d / %d" % [int(ceil(float(t.hp))), int(t.hp_max)]
		_target_stagger_fill.size.x = 376.0 * clampf(float(t.stagger) / float(t.stagger_max), 0.0, 1.0)
		_target_stagger_fill.color = Color(1.0, 0.6, 0.25) if bool(t.broken) else Color(0.95, 0.88, 0.55)
		_target_state_label.text = ("破韧易伤 +30%%  %.1fs" % float(t.stagger_left)) if bool(t.broken) else ("灼烧 x%d" % int(t.burn) if int(t.burn) > 0 else "")
		_combo_label.text = t.get("combo_text", "")
		_target_box.modulate.a = 1.0
	# 动作状态
	var action_name: String = s.get("action", "idle")
	var phase_txt: String = s.get("phase_text", "")
	_center_sub.text = phase_txt if _msg_timer <= 0.0 else _center_sub.text
