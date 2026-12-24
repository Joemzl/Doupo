extends Node3D
## 切片主控：圆形 Boss 平台 + 越肩镜头 + 三段普攻 + 爆步闪避 + 三大斗技 + 青莲焚身 + 试炼木桩。

const PARAMS_PATH := "res://data/combat_params.json"
const SPAWN_POS := Vector3(0, 0, 8.5)
const SPAWN_YAW_DEG := 0.0
const COLOR_FLAME := Color(0.157, 0.878, 0.627)

var params: Dictionary = {}
var player_params: Dictionary = {}
var boss_params: Dictionary = {}

var player
var dummy
var cam_rig
var hud: CanvasLayer
var audio: Node
var fx_root: Node3D
var lock_marker: Node3D

var _hitstop_until_ms := 0
var _pending_time_scale := 1.0
var _last_slowmo_ms := 0
var _time := 0.0
var _debug_throw_cd := 0.0
var _combo_times: Array[float] = []
var _shown_combo := 0
var _attack_pressure := 0.0


func _ready() -> void:
	randomize()
	_load_params()
	_ensure_inputs()
	_build_environment()
	audio = preload("res://scripts/audio_fx.gd").new()
	add_child(audio)
	fx_root = Node3D.new()
	fx_root.name = "Fx"
	add_child(fx_root)
	_build_arena()

	cam_rig = preload("res://scripts/camera_rig.gd").new()
	cam_rig.name = "CameraRig"
	add_child(cam_rig)

	dummy = preload("res://scripts/training_dummy.gd").new()
	dummy.name = "TrainingDummy"
	dummy.position = Vector3(0, 0, 0)
	add_child(dummy)
	dummy.setup(boss_params, params.get("burn_status", {}))
	dummy.on_burn_tick = _on_burn_tick

	player = preload("res://scripts/player.gd").new()
	player.name = "Player"
	add_child(player)
	player.setup(params, cam_rig, dummy, audio, fx_root)
	player.on_player_hit = _on_player_hit
	player.on_feedback = _on_player_feedback
	# 祭坛在后续切片接入；本切片视为已共鸣青莲残火，异火槽解锁并从 25 开始。
	player.flame_unlocked = true

	cam_rig.setup(player, {"cam_fov": 68.0})
	cam_rig.snap_behind(SPAWN_POS, player.facing_yaw)

	hud = preload("res://scripts/hud.gd").new()
	add_child(hud)
	_build_lock_marker()
	_reset_run(true)
	hud.flash_message("1 吸掌 · 2 八极崩 · 3 焰分噬浪尺 · R 青莲焚身", "异火满 100 按 R 开启；F8 可回满斗气与异火、清空冷却", 3.0)


func _load_params() -> void:
	var f := FileAccess.open(PARAMS_PATH, FileAccess.READ)
	if f == null:
		push_error("无法读取 combat_params.json: %s" % PARAMS_PATH)
		return
	var parsed = JSON.parse_string(f.get_as_text())
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("combat_params.json 解析失败")
		return
	params = parsed
	player_params = params.get("player", {})
	boss_params = params.get("boss_amethyst_lion", {})


func _ensure_inputs() -> void:
	# 输入映射用代码注册，避免 project.godot 的事件序列化在不同 Godot 4.x 小版本间不兼容。
	_add_keys("move_forward", [KEY_W])
	_add_keys("move_back", [KEY_S])
	_add_keys("move_left", [KEY_A])
	_add_keys("move_right", [KEY_D])
	_add_mouse("attack", [MOUSE_BUTTON_LEFT])
	_add_keys("dodge", [KEY_SHIFT, KEY_SPACE])
	_add_mouse("dodge", [MOUSE_BUTTON_RIGHT])
	_add_keys("lock_on", [KEY_TAB])
	_add_mouse("lock_on", [MOUSE_BUTTON_MIDDLE])
	_add_keys("reset_run", [KEY_F5])
	_add_keys("ui_release_mouse", [KEY_ESCAPE])
	_add_keys("skill_1", [KEY_1])
	_add_keys("skill_2", [KEY_2])
	_add_keys("skill_3", [KEY_3])
	_add_keys("flame_burst", [KEY_R])
	# 调试：F6 单次模拟受击（16 伤害），F7 长按连续受击（每 0.45 秒一次），用来测闪避无敌帧与极限闪避窗口。
	_add_keys("debug_strike", [KEY_F6])
	_add_keys("debug_strike_spam", [KEY_F7])
	# 调试：F8 回满斗气与异火、清空斗技冷却，方便反复试技能。
	_add_keys("debug_refill", [KEY_F8])


func _add_keys(action: String, keycodes: Array) -> void:
	if not InputMap.has_action(action):
		InputMap.add_action(action, 0.2)
	for kc in keycodes:
		var ev := InputEventKey.new()
		ev.physical_keycode = kc
		if not InputMap.action_has_event(action, ev):
			InputMap.action_add_event(action, ev)


func _add_mouse(action: String, buttons: Array) -> void:
	if not InputMap.has_action(action):
		InputMap.add_action(action, 0.2)
	for b in buttons:
		var ev := InputEventMouseButton.new()
		ev.button_index = b
		InputMap.action_add_event(action, ev)


func _build_environment() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	var sm := ProceduralSkyMaterial.new()
	sm.sky_top_color = Color(0.06, 0.07, 0.16)
	sm.sky_horizon_color = Color(0.32, 0.20, 0.36)
	sm.ground_bottom_color = Color(0.03, 0.03, 0.06)
	sm.ground_horizon_color = Color(0.22, 0.14, 0.28)
	sm.sun_angle_max = 8.0
	sky.sky_material = sm
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.9
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.glow_enabled = true
	env.glow_intensity = 0.55
	env.glow_bloom = 0.12
	env.fog_enabled = true
	env.fog_light_color = Color(0.16, 0.10, 0.24)
	env.fog_density = 0.012
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	var sun := DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.86, 0.78)
	sun.light_energy = 1.15
	sun.rotation_degrees = Vector3(-42, 38, 0)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 60.0
	add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.light_color = Color(0.55, 0.45, 1.0)
	fill.light_energy = 0.35
	fill.rotation_degrees = Vector3(-25, -140, 0)
	add_child(fill)


func _mat(color: Color, emission: Color = Color(0, 0, 0), emission_energy: float = 0.0, roughness: float = 0.85) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = roughness
	if emission_energy > 0.0:
		m.emission_enabled = true
		m.emission = emission
		m.emission_energy_multiplier = emission_energy
	return m


func _build_arena() -> void:
	var arena := Node3D.new()
	arena.name = "Arena"
	add_child(arena)
	var radius := float(params.get("level_dimensions_m", {}).get("boss_arena_diameter", 28.0)) * 0.5
	# 场景碰撞只给镜头弹簧臂用（防穿墙），角色移动仍由平台半径约束。
	var collision := StaticBody3D.new()
	collision.name = "CameraCollision"
	arena.add_child(collision)

	# 地面：灰岩圆盘
	var floor_mi := MeshInstance3D.new()
	var floor_mesh := CylinderMesh.new()
	floor_mesh.top_radius = radius
	floor_mesh.bottom_radius = radius + 1.5
	floor_mesh.height = 1.2
	floor_mesh.radial_segments = 64
	floor_mi.mesh = floor_mesh
	floor_mi.position = Vector3(0, -0.6, 0)
	floor_mi.material_override = _mat(Color(0.30, 0.30, 0.34), Color(0, 0, 0), 0.0, 0.92)
	arena.add_child(floor_mi)
	var floor_shape := CylinderShape3D.new()
	floor_shape.radius = radius + 1.5
	floor_shape.height = 1.2
	_add_collider(collision, floor_shape, Transform3D(Basis(), Vector3(0, -0.6, 0)))

	# 平台石纹环
	for ring_r in [3.6, 7.2, 10.8]:
		var ring := MeshInstance3D.new()
		var torus := TorusMesh.new()
		torus.inner_radius = ring_r - 0.06
		torus.outer_radius = ring_r + 0.06
		torus.rings = 64
		torus.ring_segments = 4
		ring.mesh = torus
		ring.position = Vector3(0, 0.012, 0)
		ring.material_override = _mat(Color(0.20, 0.20, 0.24), Color(0.5, 0.4, 0.7), 0.15, 0.8)
		ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		arena.add_child(ring)

	# 外圈矮墙：深褐岩石 + 紫晶柱
	var rim_count := 26
	var rim_mat := _mat(Color(0.22, 0.16, 0.13), Color(0, 0, 0), 0.0, 0.95)
	var rock_mat := _mat(Color(0.18, 0.15, 0.17), Color(0, 0, 0), 0.0, 0.95)
	for i in rim_count:
		var a := TAU * float(i) / rim_count
		var rr := radius + 0.9
		var h := 1.3 + 0.5 * sin(i * 2.3) + 0.35 * cos(i * 1.7)
		var wall := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(3.5, h, 1.8)
		wall.mesh = bm
		wall.position = Vector3(sin(a) * rr, h * 0.5 - 0.1, cos(a) * rr)
		wall.rotation.y = a
		wall.material_override = rim_mat if i % 3 != 0 else rock_mat
		arena.add_child(wall)
		var wall_shape := BoxShape3D.new()
		wall_shape.size = bm.size
		_add_collider(collision, wall_shape, Transform3D(Basis(Vector3.UP, a), wall.position))

	# 外圈紫晶簇
	var crystal_mat := _mat(Color(0.55, 0.20, 0.85), Color(0.62, 0.25, 1.0), 2.2, 0.35)
	for i in 10:
		var a := TAU * float(i) / 10.0 + 0.3
		var rr := radius + 2.4
		var cluster := Node3D.new()
		cluster.position = Vector3(sin(a) * rr, 0.0, cos(a) * rr)
		for j in 3:
			var c := MeshInstance3D.new()
			var cm := CylinderMesh.new()
			cm.top_radius = 0.02
			cm.bottom_radius = 0.32 - j * 0.06
			cm.height = 2.6 - j * 0.7
			cm.radial_segments = 6
			c.mesh = cm
			c.position = Vector3((j - 1) * 0.45, cm.height * 0.5, (j % 2) * 0.3)
			c.rotation.z = (j - 1) * 0.25
			c.rotation.x = 0.12 * (j - 1)
			c.material_override = crystal_mat
			cluster.add_child(c)
		arena.add_child(cluster)

	# 中央试炼印记（淡紫）
	var sigil := MeshInstance3D.new()
	var sig_mesh := CylinderMesh.new()
	sig_mesh.top_radius = 1.25
	sig_mesh.bottom_radius = 1.25
	sig_mesh.height = 0.02
	sig_mesh.radial_segments = 40
	sigil.mesh = sig_mesh
	sigil.position = Vector3(0, 0.02, 0)
	sigil.material_override = _mat(Color(0.24, 0.16, 0.3), Color(0.45, 0.22, 0.75), 0.6, 0.6)
	arena.add_child(sigil)

	# 四根残柱增加空间参照
	for i in 4:
		var a := TAU * i / 4.0 + PI * 0.25
		var pillar := MeshInstance3D.new()
		var pm := BoxMesh.new()
		pm.size = Vector3(1.1, 4.2 + (i % 2) * 1.1, 1.1)
		pillar.mesh = pm
		pillar.position = Vector3(sin(a) * (radius - 0.6), pm.size.y * 0.5, cos(a) * (radius - 0.6))
		pillar.rotation.y = a
		pillar.material_override = rock_mat
		arena.add_child(pillar)
		var pillar_shape := BoxShape3D.new()
		pillar_shape.size = pm.size
		_add_collider(collision, pillar_shape, Transform3D(Basis(Vector3.UP, a), pillar.position))


func _add_collider(body: StaticBody3D, shape: Shape3D, xform: Transform3D) -> void:
	var cs := CollisionShape3D.new()
	cs.shape = shape
	cs.transform = xform
	body.add_child(cs)


func _build_lock_marker() -> void:
	lock_marker = Node3D.new()
	lock_marker.name = "LockMarker"
	add_child(lock_marker)
	var core := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.11
	sm.height = 0.22
	core.mesh = sm
	var mat := _mat(Color(1.0, 0.35, 0.3), Color(1.0, 0.25, 0.2), 2.0, 0.3)
	core.material_override = mat
	lock_marker.add_child(core)
	var ring := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = 0.24
	tm.outer_radius = 0.30
	tm.rings = 20
	tm.ring_segments = 6
	ring.mesh = tm
	ring.rotation.x = PI * 0.5
	ring.material_override = mat
	lock_marker.add_child(ring)
	lock_marker.visible = false


func _reset_run(silent: bool = false) -> void:
	Engine.time_scale = 1.0
	_hitstop_until_ms = 0
	_combo_times.clear()
	_shown_combo = 0
	for c in fx_root.get_children():
		c.queue_free()
	player.reset(SPAWN_POS, SPAWN_YAW_DEG)
	dummy.reset()
	cam_rig.locked = false
	cam_rig.lock_target = null
	cam_rig.snap_behind(SPAWN_POS, player.facing_yaw)
	lock_marker.visible = false
	if not silent:
		hud.flash_message("已重置", "", 0.7)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("reset_run"):
		_reset_run(false)
	elif event.is_action_pressed("ui_release_mouse"):
		cam_rig.toggle_mouse_capture()
	elif event.is_action_pressed("debug_strike_spam"):
		_debug_strike_spam = true
	elif event.is_action_pressed("debug_strike"):
		_debug_strike_once()
	elif event.is_action_pressed("debug_refill"):
		_debug_refill()


func _debug_refill() -> void:
	player.add_douqi(player.douqi_max)
	if not player.flame_active:
		player.flame = player.flame_max
	for i in 3:
		player.skill_cd[i] = 0.0
	hud.flash_message("调试：斗气、异火回满，冷却清零", "", 0.9)


var _debug_strike_spam := false


func _debug_strike_once() -> void:
	if not is_instance_valid(player) or player.state == "hurt":
		return
	var from_pos: Vector3 = (player.global_position as Vector3) + (player._dir_from_yaw(player.facing_yaw) as Vector3) * -2.5
	var res: Dictionary = player.take_hit(16.0, from_pos)
	if res.get("result") == "dodged":
		hud.flash_message("闪避成功", "爆步无敌帧躲过了这次砸击", 0.8)
	elif res.get("result") == "armored":
		hud.flash_message("霸体无敌", "青莲焚身开启瞬间不受伤害", 0.8)
	elif res.get("result") == "hit":
		audio.play("hit_3", 0.1)
		cam_rig.add_trauma(0.35)
		if player.hp <= 0.0:
			hud.flash_message("木桩一击测试：HP 归零", "F5 重置本局", 1.6)


func _on_player_hit(info: Dictionary) -> void:
	var kind: String = info.get("kind", "normal")
	var result: Dictionary = dummy.take_hit(float(info.get("damage", 0.0)), float(info.get("stagger", 0.0)))
	var dmg := float(result.get("damage", 0.0))
	var broken_now := bool(result.get("broken_now", false))
	var num_kind := kind
	if bool(result.get("crit", false)) and kind != "burn":
		num_kind = "crit"
	_add_fx(_make_number(dmg, _hit_pos(), num_kind))
	var showed_message := false

	# 八极焚心崩：引爆并清空全部灼烧，每层追加一段爆发伤害
	if bool(info.get("detonate", false)):
		var stacks: int = dummy.detonate_burn()
		if stacks > 0:
			var det: Dictionary = dummy.take_hit(float(info.get("detonate_damage_per_stack", 20.0)) * stacks, 0.0)
			broken_now = broken_now or bool(det.get("broken_now", false))
			var det_dmg := float(det.get("damage", 0.0))
			# 引爆数字放在最上层，与基础伤害、破韧提示按高度错开
			_add_fx(_make_number(det_dmg, dummy.get_center() + Vector3(0, 1.0, 0.3), "detonate", "引爆×%d " % stacks))
			_add_fx(_make_flash(dummy.get_center(), 1.5, Color(0.75, 1.0, 0.6)))
			audio.play("detonate", 0.03)
			cam_rig.add_trauma(0.5)
			hud.flash_message("八极焚心崩 · 引爆 %d 层灼烧" % stacks, "额外 %d 伤害" % int(round(det_dmg)), 1.3)
			showed_message = true

	var burn := int(info.get("burn_stacks", 0))
	if burn > 0:
		dummy.add_burn(burn)

	if broken_now:
		_add_fx(_make_number(0.0, dummy.get_center() + Vector3(0, -0.7, 0.3), "stagger"))
		audio.play("dummy_break", 0.05)
		if not showed_message:
			hud.flash_message("破韧！", "木桩倒地 2.5 秒，期间受伤 +30%", 1.3)

	# 资源回复（青莲焚身期间 add_flame 不生效）
	player.add_douqi(float(info.get("douqi_gain", 0.0)))
	player.add_flame(float(info.get("flame_gain", 0.0)))

	# 打击反馈
	var sound: String = info.get("sound", "")
	if sound != "":
		audio.play(sound, 0.07)
	var shake := float(info.get("shake", 0.0))
	if shake > 0.0:
		cam_rig.add_trauma(shake)
	var flash_r := float(info.get("flash_radius", 0.0))
	if flash_r > 0.0:
		var fc: Color = info.get("flash_color", Color(1.0, 0.72, 0.3))
		_add_fx(_make_flash(dummy.get_center(), flash_r, fc))
	_apply_hitstop(float(info.get("hitstop", 0.0)))
	if kind != "burn":
		_combo_times.append(_time)
		_attack_pressure = 1.4


func _on_burn_tick(res: Dictionary) -> void:
	_add_fx(_make_number(float(res.get("damage", 0.0)), _hit_pos(), "burn"))
	audio.play("burn_tick", 0.15)


func _on_player_feedback(text: String, sub: String, deny: bool) -> void:
	if deny:
		hud.flash_message(text, sub, 0.8, Color(1.0, 0.55, 0.45))
		audio.play("deny", 0.0)
	else:
		hud.flash_message(text, sub, 1.4)


func _hit_pos() -> Vector3:
	return dummy.get_center() + Vector3(randf_range(-0.3, 0.3), randf_range(-0.15, 0.3), 0.3)


func _make_number(amount: float, pos: Vector3, kind: String, prefix: String = "") -> Label3D:
	if kind == "stagger":
		var l := Label3D.new()
		l.text = "破韧！"
		l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		l.no_depth_test = true
		l.fixed_size = true
		l.pixel_size = 0.0013
		l.font_size = 74
		l.outline_size = 16
		l.modulate = Color(1.0, 0.92, 0.6)
		l.outline_modulate = Color(0.1, 0.06, 0.02)
		l.position = pos
		_animate_number(l, 1.1, 0.9)
		return l
	var label := Label3D.new()
	label.text = prefix + str(int(round(amount)))
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	label.fixed_size = true
	label.pixel_size = 0.0011
	label.outline_size = 14
	label.outline_modulate = Color(0.05, 0.04, 0.04, 0.95)
	label.font_size = 58
	var col := Color(1, 1, 1)
	match kind:
		"skill":
			col = Color(1.0, 0.72, 0.22)
			label.font_size = 68
		"crit":
			col = Color(1.0, 0.86, 0.25)
			label.font_size = 86
		"burn":
			col = Color(0.4, 1.0, 0.75)
			label.font_size = 50
		"detonate":
			col = Color(0.75, 1.0, 0.55)
			label.font_size = 80
	label.modulate = col
	label.position = pos
	_animate_number(label, 1.25, 0.75)
	return label


func _animate_number(label: Label3D, rise: float, dur: float) -> void:
	var start := label.position
	label.scale = Vector3.ONE * 0.45
	var tw := label.create_tween()
	tw.set_parallel(true)
	tw.tween_property(label, "position:y", start.y + rise, dur).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	tw.tween_property(label, "modulate:a", 0.0, 0.28).set_delay(dur - 0.28)
	tw.tween_property(label, "scale", Vector3.ONE * 1.18, 0.07).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.chain().tween_property(label, "scale", Vector3.ONE, 0.08)
	tw.chain().tween_callback(label.queue_free)


func _make_flash(pos: Vector3, radius: float, color: Color) -> MeshInstance3D:
	var sphere := SphereMesh.new()
	sphere.radius = radius
	sphere.height = radius * 2.0
	sphere.radial_segments = 16
	sphere.rings = 8
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.albedo_color = Color(color.r, color.g, color.b, 0.55)
	var mi := MeshInstance3D.new()
	mi.mesh = sphere
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.position = pos
	mi.scale = Vector3.ONE * 0.55
	var tw := mi.create_tween()
	tw.set_parallel(true)
	tw.tween_property(mi, "scale", Vector3.ONE * 1.35, 0.12).set_ease(Tween.EASE_OUT)
	tw.tween_property(mat, "albedo_color:a", 0.0, 0.13)
	tw.chain().tween_callback(mi.queue_free)
	return mi


func _apply_hitstop(seconds: float) -> void:
	if seconds <= 0.0:
		return
	var dur_ms := int(seconds * 1000.0)
	var now := Time.get_ticks_msec()
	var cand := now + dur_ms
	if cand > _hitstop_until_ms:
		_hitstop_until_ms = cand
	_pending_time_scale = 1.0
	Engine.time_scale = 0.05


func _process(delta: float) -> void:
	var real_dt := delta / maxf(Engine.time_scale, 0.001)
	real_dt = clampf(real_dt, 0.0, 0.05)
	_time += real_dt
	# 顿帧/慢放恢复
	var now := Time.get_ticks_msec()
	if Engine.time_scale != 1.0:
		if now >= _hitstop_until_ms and now >= _last_slowmo_ms:
			Engine.time_scale = 1.0
	# 调试：连击砸击
	_debug_throw_cd -= real_dt
	if _debug_strike_spam and _debug_throw_cd <= 0.0:
		_debug_throw_cd = 0.45
		_debug_strike_once()
	if not Input.is_action_pressed("debug_strike_spam"):
		_debug_strike_spam = false
	# 连段计时
	while _combo_times.size() > 0 and _time - _combo_times[0] > 2.0:
		_combo_times.pop_front()
	_attack_pressure = maxf(0.0, _attack_pressure - real_dt)
	if _attack_pressure <= 0.0 and _combo_times.size() > 0:
		_combo_times.clear()
	# 锁定标记
	lock_marker.visible = player.lock_active and is_instance_valid(dummy) and dummy.is_targetable()
	if lock_marker.visible:
		var bob := sin(_time * 4.0) * 0.06
		lock_marker.global_position = dummy.global_position + Vector3(0, 3.15 + bob, 0)
		lock_marker.rotation.y = _time * 1.8
	# 玩家受击闪屏反馈 (木桩调试 F6)
	if _debug_strike_spam and player.hp <= 0.0:
		_debug_strike_spam = false
		hud.flash_message("HP 归零 · 按 F5 重置", "只用 F8/F6 调试木桩时可用", 2.0)
	# HUD
	var s: Dictionary = player.get_hud_state()
	s["target"] = {
		"hp": dummy.hp, "hp_max": dummy.max_hp,
		"stagger": dummy.stagger, "stagger_max": dummy.max_stagger,
		"broken": dummy.broken, "stagger_left": dummy.stagger_left,
		"burn": dummy.burn_stacks,
		"combo_text": ("连击 %d  ·  累计伤害 %d" % [_combo_times.size(), int(dummy.total_damage)]) if _combo_times.size() > 1 else "",
	}
	hud.update_state(s)
func _add_fx(node: Node3D) -> void:
	fx_root.add_child(node)


