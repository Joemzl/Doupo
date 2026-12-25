extends Node3D
## 切片 4 主控：完整关卡闭环（出生点 → 异火祭坛 → 山道 → 紫晶翼狮王平台 → 异火核心）+ 战斗系统。

const PARAMS_PATH := "res://data/combat_params.json"
const TEST_SPAWN_POS := Vector3(0, 0, 8.5)
const SPAWN_POS := Vector3(0, 0, 52.0)
const BOSS_GATE_POS := Vector3(0, 0, 15.5)
const SPAWN_YAW_DEG := 0.0
const COLOR_FLAME := Color(0.157, 0.878, 0.627)
const ALTAR_POS := Vector3(0, 0, 39.0)
const CORE_POS := Vector3(0, 0, 0)
const ARENA_CLAMP_R := 13.1
const CORRIDOR_HALF_W := 2.6
const ALTAR_HALF := 6.6
const SPAWN_HALF_X := 4.6
const SPAWN_Z_MIN := 46.0
const SPAWN_Z_MAX := 57.4
const GATE_Z := 32.4
const AIR_WALL_Z := 13.4

var params: Dictionary = {}
var player_params: Dictionary = {}
var boss_params: Dictionary = {}

## 自检用：在 add_child 之前置 true，跳过关卡流程，保留旧版「圆形平台 + 试炼木桩」环境。
var test_mode := false

# 关卡流程：start → altar_lit → boss_intro → boss_fight → boss_defeated → victory / defeat
var flow := "start"
var altar_done := false
var boss_done := false
var run_time := 0.0
var hits_taken := 0
var perfect_dodges := 0
var _intro_t := 0.0
var _altar_light: MeshInstance3D
var _altar_crystal: MeshInstance3D
var _altar_mat: StandardMaterial3D
var _gate_barrier: MeshInstance3D
var _air_wall: MeshInstance3D
var _core: Node3D
var _core_mesh: MeshInstance3D
var _interact_prompt := ""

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
	if not test_mode:
		_build_level()

	cam_rig = preload("res://scripts/camera_rig.gd").new()
	cam_rig.name = "CameraRig"
	add_child(cam_rig)

	if test_mode:
		dummy = preload("res://scripts/training_dummy.gd").new()
		dummy.name = "TrainingDummy"
		dummy.position = Vector3(0, 0, 0)
		add_child(dummy)
		dummy.setup(boss_params, params.get("burn_status", {}))
		dummy.on_burn_tick = _on_burn_tick
	else:
		dummy = preload("res://scripts/boss.gd").new()
		dummy.name = "AmethystLion"
		dummy.position = Vector3(0, 0, 0)
		add_child(dummy)
		dummy.setup(boss_params, null, audio, fx_root, params.get("burn_status", {}))
		dummy.on_burn_tick = _on_burn_tick
		dummy.on_death = _on_boss_dead
		dummy.on_phase2 = _on_boss_phase2
		dummy.on_player_hit = _on_boss_hit_player

	player = preload("res://scripts/player.gd").new()
	player.name = "Player"
	add_child(player)
	player.setup(params, cam_rig, dummy, audio, fx_root)
	player.on_player_hit = _on_player_hit
	player.on_feedback = _on_player_feedback
	player.on_perfect_dodge = _on_perfect_dodge
	if test_mode:
		# 自检沿用旧版行为：视为已共鸣青莲残火，异火槽解锁并从 25 开始。
		player.flame_unlocked = true
	else:
		player.level_clamp = _clamp_level
		if dummy is Node3D:
			dummy.setup_player(player)

	cam_rig.setup(player, {"cam_fov": 68.0})
	cam_rig.snap_behind(TEST_SPAWN_POS if test_mode else SPAWN_POS, player.facing_yaw)

	hud = preload("res://scripts/hud.gd").new()
	add_child(hud)
	_build_lock_marker()
	_reset_run(true)
	if test_mode:
		hud.flash_message("1 吸掌 · 2 八极崩 · 3 焰分噬浪尺 · R 青莲焚身", "异火满 100 按 R 开启；F8 可回满斗气与异火、清空冷却", 3.0)
	else:
		hud.flash_message("魔兽山脉 · 异火祭坛", "向前走到祭坛前，按 E 共鸣青莲地心火", 3.4)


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
	_add_keys("dodge", [KEY_SPACE])
	_add_keys("sprint", [KEY_SHIFT])
	_add_mouse("block", [MOUSE_BUTTON_RIGHT])
	_add_keys("jump", [KEY_CTRL])
	_add_keys("lock_on", [KEY_TAB])
	_add_mouse("lock_on", [MOUSE_BUTTON_MIDDLE])
	_add_keys("reset_run", [KEY_F5])
	_add_keys("ui_release_mouse", [KEY_ESCAPE])
	_add_keys("skill_1", [KEY_1])
	_add_keys("skill_2", [KEY_2])
	_add_keys("skill_3", [KEY_3])
	_add_keys("flame_burst", [KEY_R])
	_add_keys("interact", [KEY_E])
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
		# 正 +Z 方向留出通往山道的入口
		var wrapped := absf(wrapf(a, -PI, PI))
		if wrapped < 0.26:
			continue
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


## 关卡：山道（z 14–32，宽 6）、异火祭坛区（z 32–46，14×14）、出生点石阶（z 46–58，10×12）。
func _build_level() -> void:
	var level := Node3D.new()
	level.name = "Level"
	add_child(level)
	var collision := StaticBody3D.new()
	collision.name = "LevelCollision"
	level.add_child(collision)
	var rock := _mat(Color(0.22, 0.18, 0.16), Color(0, 0, 0), 0.0, 0.95)
	var floor_mat := _mat(Color(0.30, 0.29, 0.33), Color(0, 0, 0), 0.0, 0.92)
	var floor_dark := _mat(Color(0.24, 0.22, 0.26), Color(0, 0, 0), 0.0, 0.92)

	# 山道地面：z 13–32，宽 6
	_slab(level, collision, Vector3(6.0, 1.2, 19.0), Vector3(0, -0.6, 22.5), floor_dark)
	# 祭坛区地面：14×14，z 32–46
	_slab(level, collision, Vector3(14.0, 1.2, 14.0), Vector3(0, -0.6, 39.0), floor_mat)
	# 出生点石阶：10×12，z 46–58
	_slab(level, collision, Vector3(10.0, 1.2, 12.0), Vector3(0, -0.6, 52.0), floor_dark)
	_slab(level, collision, Vector3(10.0, 0.35, 1.2), Vector3(0, 0.175, 46.6), floor_mat)

	# 山道两侧山体（带碰撞，供镜头防穿墙）
	for side in [-1.0, 1.0]:
		_slab(level, collision, Vector3(4.0, 5.0, 19.0), Vector3(side * 5.0, 2.5, 22.5), rock)
	# 祭坛区两侧山体
	for side in [-1.0, 1.0]:
		_slab(level, collision, Vector3(4.0, 5.5, 14.0), Vector3(side * 9.0, 2.75, 39.0), rock)
	# 出生点两侧石壁
	for side in [-1.0, 1.0]:
		_slab(level, collision, Vector3(3.0, 5.0, 12.0), Vector3(side * 6.5, 2.5, 52.0), rock)
	# 出生点后方石壁
	_slab(level, collision, Vector3(10.0, 5.0, 1.5), Vector3(0, 2.5, 58.75), rock)
	# 祭坛区与出生点之间的隔墙（中间留 6m 通道）
	for side in [-1.0, 1.0]:
		_slab(level, collision, Vector3(4.0, 4.5, 1.0), Vector3(side * 5.0, 2.25, 46.0), rock)
	# 山道尽头两侧（祭坛区入口收窄）
	for side in [-1.0, 1.0]:
		_slab(level, collision, Vector3(4.0, 4.5, 1.0), Vector3(side * 5.0, 2.25, 32.0), rock)

	# 异火祭坛：半径 2.5 的石台 + 青绿发光晶体
	var altar_ring := MeshInstance3D.new()
	var am := CylinderMesh.new()
	am.top_radius = 2.5
	am.bottom_radius = 2.7
	am.height = 0.35
	am.radial_segments = 40
	altar_ring.mesh = am
	altar_ring.position = ALTAR_POS + Vector3(0, 0.175, 0)
	altar_ring.material_override = _mat(Color(0.16, 0.2, 0.2), Color(0, 0, 0), 0.0, 0.8)
	level.add_child(altar_ring)
	_altar_mat = _mat(Color(0.2, 0.42, 0.36), COLOR_FLAME, 0.35, 0.3)
	_altar_crystal = MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.02
	cm.bottom_radius = 0.42
	cm.height = 1.9
	cm.radial_segments = 6
	_altar_crystal.mesh = cm
	_altar_crystal.position = ALTAR_POS + Vector3(0, 1.3, 0)
	_altar_crystal.material_override = _altar_mat
	level.add_child(_altar_crystal)
	_altar_light = MeshInstance3D.new()
	var lm := TorusMesh.new()
	lm.inner_radius = 1.6
	lm.outer_radius = 1.72
	lm.rings = 40
	lm.ring_segments = 4
	_altar_light.mesh = lm
	_altar_light.position = ALTAR_POS + Vector3(0, 0.38, 0)
	var lmat := _mat(Color(0.1, 0.3, 0.25), COLOR_FLAME, 0.2, 0.4)
	_altar_light.material_override = lmat
	level.add_child(_altar_light)

	# 山道入口光幕（共鸣祭坛后消失）
	_gate_barrier = MeshInstance3D.new()
	var gb := BoxMesh.new()
	gb.size = Vector3(5.2, 4.0, 0.12)
	_gate_barrier.mesh = gb
	_gate_barrier.position = Vector3(0, 2.0, GATE_Z)
	var gmat := StandardMaterial3D.new()
	gmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	gmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	gmat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	gmat.albedo_color = Color(0.2, 0.75, 0.6, 0.3)
	_gate_barrier.material_override = gmat
	level.add_child(_gate_barrier)

	# Boss 平台入口空气墙（开战后升起，击杀后解除）
	_air_wall = MeshInstance3D.new()
	var aw := BoxMesh.new()
	aw.size = Vector3(7.0, 3.6, 0.12)
	_air_wall.mesh = aw
	_air_wall.position = Vector3(0, 1.8, AIR_WALL_Z)
	var amat := StandardMaterial3D.new()
	amat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	amat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	amat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	amat.albedo_color = Color(0.72, 0.25, 1.0, 0.24)
	_air_wall.material_override = amat
	_air_wall.visible = false
	level.add_child(_air_wall)

	# 异火核心（Boss 死亡后出现在平台中央）
	_core = Node3D.new()
	_core.position = CORE_POS + Vector3(0, 1.2, 0)
	_core.visible = false
	level.add_child(_core)
	_core_mesh = MeshInstance3D.new()
	var ccm := CylinderMesh.new()
	ccm.top_radius = 0.02
	ccm.bottom_radius = 0.32
	ccm.height = 0.9
	ccm.radial_segments = 6
	_core_mesh.mesh = ccm
	_core_mesh.material_override = _mat(Color(0.3, 0.9, 0.7), COLOR_FLAME, 2.4, 0.2)
	_core.add_child(_core_mesh)
	var core_ring := MeshInstance3D.new()
	var crm := TorusMesh.new()
	crm.inner_radius = 0.75
	crm.outer_radius = 0.82
	crm.rings = 32
	crm.ring_segments = 4
	core_ring.mesh = crm
	core_ring.position = Vector3(0, -1.1, 0)
	core_ring.material_override = _mat(Color(0.2, 0.7, 0.55), COLOR_FLAME, 1.6, 0.3)
	_core.add_child(core_ring)


func _slab(parent: Node3D, body: StaticBody3D, size: Vector3, pos: Vector3, mat: Material) -> void:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.position = pos
	mi.material_override = mat
	parent.add_child(mi)
	var shape := BoxShape3D.new()
	shape.size = size
	_add_collider(body, shape, Transform3D(Basis(), pos))


## 行走区域：圆形平台 + 山道 + 祭坛区 + 出生点，取离当前位置最近的合法点。
func _clamp_level(p: Vector3) -> Vector3:
	var best := Vector3.ZERO
	var best_d := INF
	# 圆形平台
	var flat := Vector2(p.x, p.z)
	var clamped_flat := flat
	if flat.length() > ARENA_CLAMP_R:
		clamped_flat = flat.normalized() * ARENA_CLAMP_R
	var arena_pt := Vector3(clamped_flat.x, 0.0, clamped_flat.y)
	var d := Vector2(arena_pt.x - p.x, arena_pt.z - p.z).length()
	if d < best_d:
		best_d = d
		best = arena_pt
	# 矩形区域（山道在 Boss 战/击败期间不可离开平台）
	var allow_corridor := flow == "altar_lit"
	var rects: Array = []
	if allow_corridor:
		rects.append([-CORRIDOR_HALF_W, CORRIDOR_HALF_W, 13.0, GATE_Z - 0.1])
	rects.append([-ALTAR_HALF, ALTAR_HALF, 32.0, 46.0])
	rects.append([-SPAWN_HALF_X, SPAWN_HALF_X, SPAWN_Z_MIN, SPAWN_Z_MAX])
	for r in rects:
		var rx: float = clampf(p.x, r[0], r[1])
		var rz: float = clampf(p.z, r[2], r[3])
		var dd := Vector2(rx - p.x, rz - p.z).length()
		if dd < best_d:
			best_d = dd
			best = Vector3(rx, 0.0, rz)
	return best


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
	flow = "start"
	altar_done = false
	boss_done = false
	run_time = 0.0
	hits_taken = 0
	perfect_dodges = 0
	_intro_t = 0.0
	_debug_strike_spam = false
	_interact_prompt = ""
	player.flame_unlocked = test_mode
	if not test_mode:
		player.reset(SPAWN_POS, SPAWN_YAW_DEG)
	else:
		player.reset(TEST_SPAWN_POS, SPAWN_YAW_DEG)
	dummy.reset()
	if not test_mode:
		_set_altar_lit(false)
		if _gate_barrier:
			_gate_barrier.visible = true
		if _air_wall:
			_air_wall.visible = false
		if _core:
			_core.visible = false
	cam_rig.locked = false
	cam_rig.lock_target = null
	cam_rig.snap_behind(player.global_position, player.facing_yaw)
	lock_marker.visible = false
	if hud:
		hud.hide_overlay()
	if not silent:
		hud.flash_message("已重置", "", 0.7)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("reset_run"):
		if not test_mode and flow == "defeat":
			_respawn_at_gate()
		else:
			_reset_run(false)
	elif event.is_action_pressed("interact"):
		_try_interact()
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


func _on_perfect_dodge(_info: Dictionary) -> void:
	pass


func _on_boss_hit_player(res: Dictionary, dmg: float) -> void:
	var r := String(res.get("result", ""))
	if r == "dodged" and bool(res.get("perfect", false)):
		perfect_dodges += 1
		audio.play("perfect", 0.0)
		cam_rig.add_trauma(0.2)
		# 慢放：0.35x 持续 0.15 秒（用真实时间计时）
		var d_params: Dictionary = player_params.get("dodge", {})
		Engine.time_scale = float(d_params.get("perfect_slowmo_scale", 0.35))
		_last_slowmo_ms = Time.get_ticks_msec() + int(float(d_params.get("perfect_slowmo_sec", 0.15)) * 1000.0)
		hud.flash_message("极限闪避！", "斗气 +25 · 异火 +15", 1.0, Color(0.55, 1.0, 0.82))
	elif r == "hit":
		hits_taken += 1
		cam_rig.add_trauma(0.45)
		hud.flash_message("受击 -%d" % int(round(dmg)), "生命 %d / %d" % [int(ceil(player.hp)), int(player.max_hp)], 0.9, Color(1.0, 0.5, 0.45))
	elif r == "blocked":
		var bdmg := float(res.get("damage", 0.0))
		cam_rig.add_trauma(0.16)
		hud.flash_message("格挡 -%d" % int(round(bdmg)), "生命 %d / %d" % [int(ceil(player.hp)), int(player.max_hp)], 0.7, Color(0.7, 0.9, 1.0))
	elif r == "dodged":
		hud.flash_message("闪避成功", "", 0.7)


func _on_boss_phase2() -> void:
	cam_rig.add_trauma(0.6)
	hud.flash_message("紫晶狂化！", "震地吼叫 · 全招式前摇缩短 15%", 1.8, Color(0.85, 0.45, 1.0))
	_apply_hitstop(0.08)


func _on_boss_dead() -> void:
	if test_mode:
		return
	boss_done = true
	flow = "boss_defeated"
	_intro_t = 0.0
	cam_rig.add_trauma(0.7)
	if _air_wall:
		_air_wall.visible = false
	if _core:
		_core.visible = true
	player.release_lock()
	hud.flash_message("紫晶翼狮王 已被击败", "走近平台中央的异火核心，按 E 炼化", 3.0, Color(0.55, 1.0, 0.82))


func _set_altar_lit(lit: bool) -> void:
	if _altar_mat == null:
		return
	_altar_mat.emission_energy_multiplier = 2.6 if lit else 0.35
	_altar_mat.albedo_color = Color(0.35, 0.9, 0.72) if lit else Color(0.2, 0.42, 0.36)
	if _altar_light and _altar_light.material_override is StandardMaterial3D:
		(_altar_light.material_override as StandardMaterial3D).emission_energy_multiplier = 1.8 if lit else 0.2


func _try_interact() -> void:
	if test_mode or player.dead:
		return
	if flow == "start" and not altar_done:
		var d: float = Vector2(player.global_position.x - ALTAR_POS.x, player.global_position.z - ALTAR_POS.z).length()
		if d <= 3.6:
			altar_done = true
			flow = "altar_lit"
			_set_altar_lit(true)
			if _gate_barrier:
				_gate_barrier.visible = false
			player.flame_unlocked = true
			player.flame = float(player_params.get("flame_init_after_altar", 25.0))
			player.douqi = maxf(player.douqi, float(player_params.get("douqi_init_after_altar", 50.0)))
			audio.play("ignite", 0.0)
			cam_rig.add_trauma(0.25)
			hud.flash_message("青莲地心火 · 共鸣", "异火槽已解锁，山道已开启；沿山道前往紫晶翼狮王平台", 3.0, Color(0.55, 1.0, 0.82))
	elif flow == "boss_defeated" and boss_done:
		var dc: float = Vector2(player.global_position.x - CORE_POS.x, player.global_position.z - CORE_POS.z).length()
		if dc <= 2.8:
			flow = "victory"
			if _core:
				_core.visible = false
			audio.play("ignite", 0.0)
			hud.show_victory({"time": run_time, "hits": hits_taken, "perfect": perfect_dodges})


func _respawn_at_gate() -> void:
	# 死亡后按 F5：保留祭坛进度，从 Boss 平台入口前重生
	Engine.time_scale = 1.0
	_hitstop_until_ms = 0
	_last_slowmo_ms = 0
	_combo_times.clear()
	for c in fx_root.get_children():
		c.queue_free()
	dummy.reset()
	flow = "altar_lit"
	run_time = 0.0
	hits_taken = 0
	perfect_dodges = 0
	player.reset(BOSS_GATE_POS, SPAWN_YAW_DEG)
	player.flame_unlocked = true
	player.flame = float(player_params.get("flame_init_after_altar", 25.0))
	player.douqi = float(player_params.get("douqi_init_after_altar", 50.0))
	cam_rig.locked = false
	cam_rig.lock_target = null
	cam_rig.snap_behind(player.global_position, player.facing_yaw)
	lock_marker.visible = false
	if _air_wall:
		_air_wall.visible = false
	hud.hide_overlay()
	hud.flash_message("重新挑战紫晶翼狮王", "走入平台即刻开战", 1.6)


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
		var lh: float = dummy.lock_height if "lock_height" in dummy else 3.15
		lock_marker.global_position = dummy.global_position + Vector3(0, lh + bob, 0)
		lock_marker.rotation.y = _time * 1.8
	# 玩家受击闪屏反馈 (木桩调试 F6)
	if _debug_strike_spam and player.hp <= 0.0:
		_debug_strike_spam = false
		hud.flash_message("HP 归零 · 按 F5 重置", "只用 F8/F6 调试木桩时可用", 2.0)
	if not test_mode:
		_tick_flow(real_dt)
	# HUD
	var s: Dictionary = player.get_hud_state()
	s["target"] = {
		"hp": dummy.hp, "hp_max": dummy.max_hp,
		"stagger": dummy.stagger, "stagger_max": dummy.max_stagger,
		"broken": dummy.broken, "stagger_left": dummy.stagger_left,
		"burn": dummy.burn_stacks,
		"name": "试炼木桩" if test_mode else "紫晶翼狮王（试炼化身）",
		"enraged": bool(dummy.get("enraged")) if not test_mode else false,
		"show": true if test_mode else (flow == "boss_intro" or flow == "boss_fight" or flow == "boss_defeated"),
		"combo_text": ("连击 %d  ·  累计伤害 %d" % [_combo_times.size(), int(dummy.total_damage)]) if _combo_times.size() > 1 else "",
	}
	s["prompt"] = _interact_prompt
	hud.update_state(s)


func _tick_flow(real_dt: float) -> void:
	_interact_prompt = ""
	if flow == "start" or flow == "altar_lit" or flow == "boss_fight":
		run_time += real_dt
	# 祭坛交互提示
	if flow == "start" and not altar_done:
		var d: float = Vector2(player.global_position.x - ALTAR_POS.x, player.global_position.z - ALTAR_POS.z).length()
		if d <= 3.6:
			_interact_prompt = "[E] 共鸣青莲地心火"
	# 进入平台触发 Boss 登场
	if flow == "altar_lit" and not boss_done and not player.dead:
		var flat: float = Vector2(player.global_position.x, player.global_position.z).length()
		if flat <= 12.4 and player.global_position.z < 13.4:
			_start_boss_intro()
	if flow == "boss_intro":
		_intro_t += real_dt
		if _intro_t >= 1.5:
			flow = "boss_fight"
			hud.flash_message("试炼开始", "紫晶翼狮王（试炼化身）", 1.2, Color(0.85, 0.6, 1.0))
	if flow == "boss_fight" and player.dead:
		flow = "defeat"
		if dummy.has_method("pause_ai"):
			dummy.pause_ai(true)
		hud.show_defeat({"time": run_time, "hits": hits_taken, "perfect": perfect_dodges})
	if flow == "boss_defeated":
		var dc: float = Vector2(player.global_position.x - CORE_POS.x, player.global_position.z - CORE_POS.z).length()
		if dc <= 2.8:
			_interact_prompt = "[E] 炼化异火核心"
	if _core and _core.visible:
		_core.rotation.y += real_dt * 1.6
		_core.position.y = 1.2 + sin(_time * 2.4) * 0.12
	if _altar_crystal and altar_done:
		_altar_crystal.rotation.y += real_dt * 0.9


func _start_boss_intro() -> void:
	flow = "boss_intro"
	_intro_t = 0.0
	if _air_wall:
		_air_wall.visible = true
	dummy.start_intro()
	audio.play("boss_roar", 0.0)
	cam_rig.add_trauma(0.55)
	hud.flash_message("紫晶翼狮王 · 试炼化身", "震耳的低吼回荡在平台上", 1.5, Color(0.85, 0.55, 1.0))
func _add_fx(node: Node3D) -> void:
	fx_root.add_child(node)


