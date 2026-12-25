extends Node3D
## 紫晶翼狮王（试炼化身）：两阶段 Boss。
## 状态机：dormant → intro → chase ⇄ attack → staggered → … → phase2_roar → chase … → dead。
## 数值来自 combat_params.json 的 boss_amethyst_lion；红区预警用 telegraph.gd。
## 对外接口与旧木桩一致（take_hit / add_burn / detonate_burn / reset / is_targetable / get_center），
## 方便玩家侧的锁定、斗技判定与 HUD 直接复用。

const TelegraphScript := preload("res://scripts/telegraph.gd")

const COLOR_PURPLE := Color(0.30, 0.13, 0.46)
const COLOR_CRYSTAL := Color(0.62, 0.25, 1.0)
const COLOR_ENRAGED := Color(0.85, 0.25, 1.0)   # #D840FF 二阶段紫红
const COLOR_FLAME := Color(0.157, 0.878, 0.627)
const ARENA_RADIUS := 13.1
const PLAYER_RADIUS := 0.4
const ROAR_KNOCK_SPEED := 60.0  # 衰减 12/s，初速 60 ≈ 5m 击退
const INTRO_SEC := 1.5

var params: Dictionary = {}
var burn_params: Dictionary = {}
var player: Node3D
var audio: Node
var fx_root: Node3D

var body_radius := 1.7
var lock_height := 3.9

var max_hp := 1200.0
var hp := 1200.0
var max_stagger := 100.0
var stagger := 100.0
var broken := false
var stagger_left := 0.0
var burn_stacks := 0
var burn_left := 0.0
var total_damage := 0.0

var state := "dormant"  # dormant / intro / chase / attack / staggered / phase2_roar / dead
var awakened := false
var enraged := false
var paused := false
## 自检用：为 true 时停止自动选招与追击，但仍允许 force_attack 逐招驱动。
var ai_enabled := true
## 冲锋时关闭对玩家的软碰撞推离，让玩家留在路径上被判定命中。
var block_push := false
var facing_yaw := PI  # 初始面向 +Z（入口方向）

var attack_name := ""
var attack_phase := ""
var attack_t := 0.0
var attack_dir := Vector3(0, 0, 1)
var attack_data: Dictionary = {}
var attack_hit_done := false
var attack_tick_count := 0
var attack_traveled := 0.0
## 冲锋撞到平台边界停下时额外附加的后摇（秒），每次出招前清零。
var attack_recovery_extra := 0.0

var on_burn_tick: Callable
var on_death: Callable
var on_phase2: Callable
var on_player_hit: Callable  # func(result: Dictionary, damage: float)

var _cd: Dictionary = {}
var _intro_t := 0.0
var _flash := 0.0
var _time := 0.0
var _dead_t := 0.0
var _burn_tick_t := 0.0
var _telegraph: Node3D
var _meteors: Array[Dictionary] = []

var _visual: Node3D
var _mat_body: StandardMaterial3D
var _mat_crystal: StandardMaterial3D
var _mat_wing: StandardMaterial3D
var _mat_dark: StandardMaterial3D
var _tilt := 0.0
var _sink := 0.0


func setup(p: Dictionary, p_player: Node3D, p_audio: Node, p_fx_root: Node3D, p_burn: Dictionary = {}) -> void:
	params = p
	burn_params = p_burn
	player = p_player
	audio = p_audio
	fx_root = p_fx_root
	max_hp = float(params.get("max_hp", 1200.0))
	max_stagger = float(params.get("max_stagger", 100.0))
	hp = max_hp
	stagger = max_stagger
	_cd = {"claw_combo": 0.0, "charge": 0.0, "purple_breath": 0.0, "purple_meteor": 0.0}
	_build_visual()
	face_dir(Vector3(0, 0, 1))


func setup_player(p_player: Node3D) -> void:
	player = p_player


func _build_visual() -> void:
	_visual = Node3D.new()
	add_child(_visual)
	_mat_body = StandardMaterial3D.new()
	_mat_body.albedo_color = COLOR_PURPLE
	_mat_body.roughness = 0.6
	_mat_body.emission_enabled = true
	_mat_body.emission = Color(0, 0, 0)
	_mat_crystal = StandardMaterial3D.new()
	_mat_crystal.albedo_color = COLOR_CRYSTAL
	_mat_crystal.roughness = 0.25
	_mat_crystal.emission_enabled = true
	_mat_crystal.emission = COLOR_CRYSTAL
	_mat_crystal.emission_energy_multiplier = 1.7
	_mat_wing = StandardMaterial3D.new()
	_mat_wing.albedo_color = Color(0.44, 0.17, 0.74)
	_mat_wing.roughness = 0.35
	_mat_wing.emission_enabled = true
	_mat_wing.emission = COLOR_CRYSTAL * 0.8
	_mat_wing.emission_energy_multiplier = 1.2
	_mat_dark = StandardMaterial3D.new()
	_mat_dark.albedo_color = Color(0.17, 0.08, 0.24)
	_mat_dark.roughness = 0.8

	# 躯干与肩胸
	_box(_visual, Vector3(1.8, 1.4, 2.6), Vector3(0, 1.35, 0.0), _mat_body)
	_box(_visual, Vector3(2.1, 1.15, 1.2), Vector3(0, 1.5, -0.8), _mat_body)
	# 头、吻、下颌
	_box(_visual, Vector3(1.05, 0.95, 1.0), Vector3(0, 1.95, -1.45), _mat_body)
	_box(_visual, Vector3(0.62, 0.42, 0.5), Vector3(0, 1.72, -1.92), _mat_dark)
	_box(_visual, Vector3(0.5, 0.16, 0.4), Vector3(0, 1.48, -1.9), _mat_dark)
	# 眼睛（发光）
	_box(_visual, Vector3(0.15, 0.1, 0.06), Vector3(-0.3, 2.06, -1.96), _mat_crystal)
	_box(_visual, Vector3(0.15, 0.1, 0.06), Vector3(0.3, 2.06, -1.96), _mat_crystal)
	# 紫晶角
	_cone(_visual, 0.16, 0.95, Vector3(-0.32, 2.68, -1.5), Vector3(-0.35, 0.0, 0.28), _mat_crystal)
	_cone(_visual, 0.16, 0.95, Vector3(0.32, 2.68, -1.5), Vector3(-0.35, 0.0, -0.28), _mat_crystal)
	# 背部紫晶
	_cone(_visual, 0.24, 1.0, Vector3(0, 2.45, 0.15), Vector3(0.28, 0.0, 0.0), _mat_crystal)
	# 双翼（向后上方展开）
	_box(_visual, Vector3(0.12, 1.5, 2.1), Vector3(-1.25, 2.15, 0.45), _mat_wing, Vector3(0.0, 0.35, 0.55))
	_box(_visual, Vector3(0.12, 1.5, 2.1), Vector3(1.25, 2.15, 0.45), _mat_wing, Vector3(0.0, -0.35, -0.55))
	# 四肢
	for z in [-0.85, 0.85]:
		_box(_visual, Vector3(0.44, 0.95, 0.52), Vector3(-0.72, 0.48, z), _mat_body)
		_box(_visual, Vector3(0.44, 0.95, 0.52), Vector3(0.72, 0.48, z), _mat_body)
	# 尾
	_box(_visual, Vector3(0.24, 0.24, 1.5), Vector3(0, 1.18, 1.75), _mat_body, Vector3(0.3, 0.0, 0.0))
	_cone(_visual, 0.18, 0.6, Vector3(0, 1.42, 2.45), Vector3(1.15, 0.0, 0.0), _mat_crystal)


func _box(parent: Node3D, size: Vector3, pos: Vector3, mat: Material, rot: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.position = pos
	mi.rotation = rot
	mi.material_override = mat
	parent.add_child(mi)
	return mi


func _cone(parent: Node3D, radius: float, height: float, pos: Vector3, rot: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.02
	cm.bottom_radius = radius
	cm.height = height
	cm.radial_segments = 6
	mi.mesh = cm
	mi.position = pos
	mi.rotation = rot
	mi.material_override = mat
	parent.add_child(mi)
	return mi


func get_center() -> Vector3:
	return global_position + Vector3(0, 1.5, 0)


func is_targetable() -> bool:
	return hp > 0.0 and state != "dead"


func _dir_from_yaw(yaw: float) -> Vector3:
	return Vector3(-sin(yaw), 0.0, -cos(yaw))


func face_dir(dir: Vector3) -> void:
	if dir.length() < 0.001:
		return
	facing_yaw = atan2(-dir.x, -dir.z)
	rotation.y = facing_yaw


func _flat_to_player() -> Vector3:
	if not is_instance_valid(player):
		return _dir_from_yaw(facing_yaw)
	var d: Vector3 = player.global_position - global_position
	d.y = 0.0
	if d.length() < 0.01:
		return _dir_from_yaw(facing_yaw)
	return d.normalized()


func _dist_to_player() -> float:
	if not is_instance_valid(player):
		return 999.0
	var d: Vector3 = player.global_position - global_position
	d.y = 0.0
	return d.length()


func _clamp_arena_pos(p: Vector3, margin: float = -1.0) -> Vector3:
	var m := body_radius if margin < 0.0 else margin
	var flat := Vector2(p.x, p.z)
	var lim := ARENA_RADIUS - m
	if flat.length() > lim:
		flat = flat.normalized() * lim
	return Vector3(flat.x, 0.0, flat.y)


func _wm() -> float:
	# 二阶段全招式前摇缩短 15%
	return 0.85 if enraged else 1.0


# ---------------------------------------------------------------- 流程

func start_intro() -> void:
	awakened = true
	state = "intro"
	_intro_t = 0.0
	paused = false
	global_position = Vector3.ZERO
	face_dir(Vector3(0, 0, 1))
	_clear_telegraph()
	_clear_meteors()


func reset() -> void:
	hp = max_hp
	stagger = max_stagger
	broken = false
	stagger_left = 0.0
	burn_stacks = 0
	burn_left = 0.0
	_burn_tick_t = 0.0
	total_damage = 0.0
	enraged = false
	awakened = false
	paused = false
	ai_enabled = true
	state = "dormant"
	attack_name = ""
	attack_phase = ""
	attack_t = 0.0
	attack_hit_done = false
	attack_tick_count = 0
	attack_traveled = 0.0
	attack_recovery_extra = 0.0
	block_push = false
	_cd = {"claw_combo": 0.0, "charge": 0.0, "purple_breath": 0.0, "purple_meteor": 0.0}
	_clear_telegraph()
	_clear_meteors()
	global_position = Vector3.ZERO
	face_dir(Vector3(0, 0, 1))
	_flash = 0.0
	_dead_t = 0.0
	_tilt = 0.0
	_sink = 0.0
	if _visual:
		_visual.visible = true
		_visual.position = Vector3.ZERO
		_visual.rotation = Vector3.ZERO


func pause_ai(p: bool) -> void:
	paused = p
	if p:
		_clear_telegraph()
		_clear_meteors()


## 测试 / 调试：直接指定下一招（不检查距离与冷却）。
func force_attack(name: String) -> bool:
	var a: Dictionary = params.get("attacks", {})
	if not a.has(name):
		return false
	awakened = true
	_clear_telegraph()
	_start_attack(name)
	return true


# ---------------------------------------------------------------- 受击

func take_hit(damage: float, stagger_damage: float) -> Dictionary:
	if state == "dead":
		return {"damage": 0.0, "crit": false, "broken_now": false, "dead_now": false}
	var was_broken := broken
	var mult := float(params.get("stagger_damage_taken_mult", 1.3)) if broken else 1.0
	var dmg := damage * mult
	hp = maxf(0.0, hp - dmg)
	total_damage += dmg
	_flash = 0.10
	var broken_now := false
	if not broken and stagger_damage > 0.0 and state != "phase2_roar":
		stagger = maxf(0.0, stagger - stagger_damage)
		if stagger <= 0.0:
			_enter_stagger()
			broken_now = true
	var dead_now := false
	if hp <= 0.0:
		_die()
		dead_now = true
	elif awakened and not enraged and hp <= max_hp * float(params.get("phase2_hp_ratio", 0.5)):
		_begin_phase2_roar()
	return {"damage": dmg, "crit": was_broken, "broken_now": broken_now, "dead_now": dead_now}


## 叠加灼烧：上限 max_stacks，每次叠层把总持续时间刷新为 duration_sec。
func add_burn(n: int) -> void:
	if hp <= 0.0 or n <= 0:
		return
	if burn_stacks == 0:
		_burn_tick_t = float(burn_params.get("tick_sec", 1.0))
	burn_stacks = mini(int(burn_params.get("max_stacks", 5)), burn_stacks + n)
	burn_left = float(burn_params.get("duration_sec", 5.0))


func detonate_burn() -> int:
	var n := burn_stacks
	burn_stacks = 0
	burn_left = 0.0
	return n


func _tick_burn(delta: float) -> void:
	if burn_stacks <= 0:
		return
	burn_left -= delta
	_burn_tick_t -= delta
	var tick := float(burn_params.get("tick_sec", 1.0))
	if _burn_tick_t <= 0.0:
		_burn_tick_t += tick
		var dmg := float(burn_params.get("dps_per_stack", 6.0)) * burn_stacks * tick
		var res := take_hit(dmg, 0.0)
		res["stacks"] = burn_stacks
		_flash = 0.0
		if on_burn_tick.is_valid():
			on_burn_tick.call(res)
	if burn_left <= 0.0:
		burn_stacks = 0
		burn_left = 0.0


func _enter_stagger() -> void:
	block_push = false
	_clear_telegraph()
	attack_name = ""
	attack_phase = ""
	attack_t = 0.0
	state = "staggered"
	broken = true
	stagger_left = float(params.get("stagger_duration_sec", 2.5))
	if audio:
		audio.play("boss_stagger", 0.05)


func _die() -> void:
	state = "dead"
	block_push = false
	_dead_t = 0.0
	broken = false
	_clear_telegraph()
	_clear_meteors()
	attack_name = ""
	attack_phase = ""
	if audio:
		audio.play("boss_death", 0.0)
	if on_death.is_valid():
		on_death.call()


func _begin_phase2_roar() -> void:
	enraged = true
	attack_name = "phase2_roar"
	attack_data = params.get("attacks", {}).get("phase2_roar", {})
	attack_phase = "windup"
	attack_t = 0.0
	state = "phase2_roar"
	_clear_telegraph()
	_telegraph = _make_circle_at(Vector3(global_position.x, 0.0, global_position.z), float(attack_data.get("radius_m", 7.5)))
	if audio:
		audio.play("boss_roar", 0.0)
	if on_phase2.is_valid():
		on_phase2.call()


# ---------------------------------------------------------------- 预警

func _make_sector(r: float, arc_deg: float) -> Node3D:
	var t = TelegraphScript.new()
	fx_root.add_child(t)
	t.global_position = Vector3(global_position.x, 0.0, global_position.z)
	t.rotation.y = facing_yaw
	t.setup_sector(r, arc_deg)
	return t


func _make_rect(w: float, l: float) -> Node3D:
	var t = TelegraphScript.new()
	fx_root.add_child(t)
	t.global_position = Vector3(global_position.x, 0.0, global_position.z)
	t.rotation.y = facing_yaw
	t.setup_rect(w, l)
	return t


func _make_circle_at(pos: Vector3, r: float, shrink: bool = false) -> Node3D:
	var t = TelegraphScript.new()
	fx_root.add_child(t)
	t.global_position = Vector3(pos.x, 0.0, pos.z)
	t.setup_circle(r, shrink)
	return t


func _finish_telegraph(fade: float = 0.18) -> void:
	if is_instance_valid(_telegraph):
		_telegraph.fade_out(fade)
	_telegraph = null


func _clear_telegraph() -> void:
	if is_instance_valid(_telegraph):
		_telegraph.queue_free()
	_telegraph = null


func _clear_meteors() -> void:
	for m in _meteors:
		var tg = m.get("telegraph")
		if is_instance_valid(tg):
			tg.queue_free()
	_meteors.clear()


# ---------------------------------------------------------------- AI 主循环

func _physics_process(delta: float) -> void:
	_time += delta
	for k in _cd.keys():
		_cd[k] = maxf(0.0, float(_cd[k]) - delta)
	if paused:
		return
	_tick_burn(delta)
	_tick_meteors(delta)
	match state:
		"intro":
			_intro_t += delta
			if _intro_t >= INTRO_SEC:
				state = "chase"
		"chase":
			if ai_enabled:
				_tick_chase(delta)
		"attack":
			_tick_attack(delta)
		"staggered":
			stagger_left -= delta
			if stagger_left <= 0.0:
				broken = false
				stagger = max_stagger
				stagger_left = 0.0
				state = "chase" if awakened else "dormant"
		"phase2_roar":
			attack_t += delta
			_tick_roar()
		"dead":
			_dead_t += delta
	if state == "attack" or state == "chase":
		global_position = _clamp_arena_pos(global_position)


func _cd_ready(name: String) -> bool:
	return float(_cd.get(name, 0.0)) <= 0.0


func _pick_attack(dist: float) -> String:
	var a: Dictionary = params.get("attacks", {})
	var opts: Array[String] = []
	if enraged and _cd_ready("purple_meteor"):
		opts.append("purple_meteor")
	var claw: Dictionary = a.get("claw_combo", {})
	if dist < float(claw.get("trigger_max_m", 4.5)) and _cd_ready("claw_combo"):
		opts.append("claw_combo")
	var ch: Dictionary = a.get("charge", {})
	if dist >= float(ch.get("trigger_min_m", 6.0)) and dist <= float(ch.get("trigger_max_m", 16.0)) and _cd_ready("charge"):
		opts.append("charge")
	var br: Dictionary = a.get("purple_breath", {})
	if dist >= float(br.get("trigger_min_m", 4.5)) and dist <= float(br.get("trigger_max_m", 11.0)) and _cd_ready("purple_breath"):
		opts.append("purple_breath")
	if opts.is_empty():
		return ""
	return opts[randi() % opts.size()]


func _tick_chase(delta: float) -> void:
	var d := _flat_to_player()
	var dist := _dist_to_player()
	if d.length() > 0.01:
		var want := atan2(-d.x, -d.z)
		facing_yaw = lerp_angle(facing_yaw, want, 1.0 - exp(-8.0 * delta))
		rotation.y = facing_yaw
	var speed := float(params.get("move_speed_phase2", 5.3)) if enraged else float(params.get("move_speed_phase1", 4.6))
	if dist > 3.8:
		global_position += d * speed * delta
	var pick := _pick_attack(dist)
	if pick != "":
		_start_attack(pick)


func _start_attack(name: String) -> void:
	var a: Dictionary = params.get("attacks", {})
	attack_data = a.get(name, {})
	attack_name = name
	attack_t = 0.0
	attack_hit_done = false
	attack_tick_count = 0
	attack_traveled = 0.0
	attack_recovery_extra = 0.0
	attack_dir = _flat_to_player()
	state = "attack"
	block_push = (name == "charge")
	_cd[name] = float(attack_data.get("cooldown_sec", 0.0))
	face_dir(attack_dir)
	match name:
		"claw_combo":
			attack_phase = "windup1"
			_telegraph = _make_sector(float(attack_data.get("range_m", 4.2)), float(attack_data.get("arc_deg", 120.0)))
			if audio:
				audio.play("boss_swing", 0.06)
		"charge":
			attack_phase = "windup"
			_telegraph = _make_rect(float(attack_data.get("width_m", 3.2)), float(attack_data.get("distance_m", 14.0)))
			if audio:
				audio.play("boss_charge", 0.04)
		"purple_breath":
			attack_phase = "windup"
			_telegraph = _make_sector(float(attack_data.get("range_m", 10.5)), float(attack_data.get("arc_deg", 60.0)))
			if audio:
				audio.play("boss_charge", 0.06)
		"purple_meteor":
			attack_phase = "windup"
			_telegraph = _make_circle_at(Vector3(global_position.x, 0.0, global_position.z), float(attack_data.get("inner_ring_radius_m", 6.0)))
			if audio:
				audio.play("boss_charge", 0.02)


func _end_attack() -> void:
	block_push = false
	_clear_telegraph()
	attack_name = ""
	attack_phase = ""
	attack_t = 0.0
	state = "chase" if awakened else "dormant"


func _tick_attack(delta: float) -> void:
	attack_t += delta
	match attack_name:
		"claw_combo":
			_tick_claw()
		"charge":
			_tick_charge(delta)
		"purple_breath":
			_tick_breath()
		"purple_meteor":
			_tick_meteor_attack()
		_:
			_end_attack()


func _player_in_sector(rng: float, arc_deg: float) -> bool:
	if not is_instance_valid(player):
		return false
	var d: Vector3 = player.global_position - global_position
	d.y = 0.0
	var dist := d.length()
	if dist > rng + PLAYER_RADIUS:
		return false
	if dist > 0.01:
		var ang := attack_dir.angle_to(d.normalized())
		if ang > deg_to_rad(arc_deg) * 0.5:
			return false
	return true


func _hit_player(dmg: float, knock_speed: float, blockable: bool = false) -> void:
	if not is_instance_valid(player):
		return
	var res: Dictionary = player.take_hit_knock(dmg, global_position, knock_speed, blockable)
	if on_player_hit.is_valid():
		on_player_hit.call(res, dmg)


func _tick_claw() -> void:
	var w1 := float(attack_data.get("windup1_sec", 0.6)) * _wm()
	var gap := float(attack_data.get("gap_sec", 0.35))
	var rec := float(attack_data.get("recovery_sec", 1.1))
	var rng := float(attack_data.get("range_m", 4.2))
	var arc := float(attack_data.get("arc_deg", 120.0))
	match attack_phase:
		"windup1":
			if is_instance_valid(_telegraph):
				_telegraph.set_progress(attack_t / w1)
			if attack_t >= w1:
				attack_t = 0.0
				_finish_telegraph()
				if _player_in_sector(rng, arc):
					_hit_player(float(attack_data.get("damage_hit1", 16.0)), 9.0, bool(attack_data.get("blockable", false)))
				attack_phase = "gap"
				attack_dir = _flat_to_player()
				face_dir(attack_dir)
				_telegraph = _make_sector(rng, arc)
				if audio:
					audio.play("boss_swing", 0.06)
		"gap":
			if is_instance_valid(_telegraph):
				_telegraph.set_progress(attack_t / gap)
			if attack_t >= gap:
				attack_t = 0.0
				_finish_telegraph()
				if _player_in_sector(rng, arc):
					_hit_player(float(attack_data.get("damage_hit2", 20.0)), 9.0, bool(attack_data.get("blockable", false)))
				attack_phase = "recovery"
		"recovery":
			if attack_t >= rec:
				_end_attack()


func _tick_charge(delta: float) -> void:
	var w := float(attack_data.get("windup_sec", 0.85)) * _wm()
	var rec := float(attack_data.get("recovery_sec", 1.5))
	match attack_phase:
		"windup":
			if is_instance_valid(_telegraph):
				_telegraph.set_progress(attack_t / w)
			if attack_t >= w:
				attack_t = 0.0
				attack_phase = "dash"
				attack_traveled = 0.0
				if is_instance_valid(_telegraph):
					_telegraph.complete()
		"dash":
			var speed := float(attack_data.get("speed_mps", 22.0))
			var dist_max := float(attack_data.get("distance_m", 14.0))
			var step := minf(speed * delta, dist_max - attack_traveled)
			var prev := global_position
			var next := prev + attack_dir * step
			var clamped := _clamp_arena_pos(next)
			var blocked := clamped.distance_to(next) > 0.01
			if not attack_hit_done and is_instance_valid(player):
				var rel: Vector3 = player.global_position - prev
				rel.y = 0.0
				var along := rel.dot(attack_dir)
				var lateral := (rel - attack_dir * along).length()
				if along >= -0.3 and along <= step + PLAYER_RADIUS and lateral <= float(attack_data.get("width_m", 3.2)) * 0.5 + PLAYER_RADIUS:
					attack_hit_done = true
					_hit_player(float(attack_data.get("damage", 26.0)), 12.0)
			global_position = clamped
			attack_traveled += step
			if blocked or attack_traveled >= dist_max - 0.001:
				block_push = false
				if blocked:
					attack_recovery_extra = float(attack_data.get("wall_stop_extra_recovery_sec", 0.5))
				_finish_telegraph()
				attack_phase = "recovery"
				attack_t = 0.0
		"recovery":
			if attack_t >= rec + attack_recovery_extra:
				attack_recovery_extra = 0.0
				_end_attack()


func _tick_breath() -> void:
	var w := float(attack_data.get("windup_sec", 0.75)) * _wm()
	var dur := float(attack_data.get("duration_sec", 1.2))
	var tick := float(attack_data.get("tick_sec", 0.3))
	var rec := float(attack_data.get("recovery_sec", 1.2))
	var max_ticks := int(round(dur / maxf(tick, 0.001)))
	match attack_phase:
		"windup":
			if is_instance_valid(_telegraph):
				_telegraph.set_progress(attack_t / w)
			if attack_t >= w:
				attack_t = 0.0
				attack_phase = "active"
				attack_tick_count = 0
				if is_instance_valid(_telegraph):
					_telegraph.complete()
				if audio:
					audio.play("boss_breath", 0.05)
		"active":
			while attack_tick_count < max_ticks and attack_t >= tick * float(attack_tick_count + 1):
				attack_tick_count += 1
				if _player_in_sector(float(attack_data.get("range_m", 10.5)), float(attack_data.get("arc_deg", 60.0))):
					_hit_player(float(attack_data.get("damage_per_tick", 10.0)), 6.0, bool(attack_data.get("blockable", false)))
			if attack_t >= dur:
				attack_t = 0.0
				_finish_telegraph()
				attack_phase = "recovery"
		"recovery":
			if attack_t >= rec:
				_end_attack()


func _tick_meteor_attack() -> void:
	var w := float(attack_data.get("windup_sec", 0.9)) * _wm()
	var rec := float(attack_data.get("recovery_sec", 1.6))
	match attack_phase:
		"windup":
			if is_instance_valid(_telegraph):
				_telegraph.set_progress(attack_t / w)
			if attack_t >= w:
				attack_t = 0.0
				_finish_telegraph()
				if _dist_to_player() <= float(attack_data.get("inner_ring_radius_m", 6.0)) + PLAYER_RADIUS:
					_hit_player(float(attack_data.get("inner_ring_damage", 18.0)), 8.0)
				_spawn_meteors()
				attack_phase = "recovery"
		"recovery":
			if attack_t >= rec:
				_end_attack()


func _spawn_meteors() -> void:
	if not is_instance_valid(player):
		return
	var count := int(attack_data.get("meteor_count", 3))
	var r := float(attack_data.get("meteor_radius_m", 3.0))
	var delay := float(attack_data.get("meteor_delay_sec", 1.1))
	var dmg := float(attack_data.get("meteor_damage", 24.0))
	var base: Vector3 = player.global_position
	base.y = 0.0
	for i in count:
		var pos := base
		if i > 0:
			var ang := randf() * TAU
			var dist := randf_range(2.8, 5.6)
			pos = base + Vector3(cos(ang) * dist, 0.0, sin(ang) * dist)
		pos = _clamp_arena_pos(pos, r)
		# 陨石落点：先出现完整红圈，再随延迟向中心收拢
		var tg = _make_circle_at(pos, r, true)
		_meteors.append({"t": 0.0, "delay": delay, "radius": r, "damage": dmg, "pos": pos, "telegraph": tg, "done": false})
	if audio:
		audio.play("meteor_warn", 0.05)


func _tick_meteors(delta: float) -> void:
	var keep: Array[Dictionary] = []
	for m in _meteors:
		if bool(m["done"]):
			continue
		m["t"] = float(m["t"]) + delta
		var tg = m["telegraph"]
		if is_instance_valid(tg):
			tg.set_progress(float(m["t"]) / maxf(float(m["delay"]), 0.001))
		if float(m["t"]) >= float(m["delay"]):
			m["done"] = true
			if is_instance_valid(tg):
				tg.complete()
				tg.fade_out(0.22)
			if is_instance_valid(player):
				var pp: Vector3 = player.global_position
				var mp: Vector3 = m["pos"]
				var flat := Vector2(pp.x - mp.x, pp.z - mp.z).length()
				if flat <= float(m["radius"]) + PLAYER_RADIUS:
					_hit_player(float(m["damage"]), 10.0)
			if audio:
				audio.play("meteor", 0.05)
			continue
		keep.append(m)
	_meteors = keep


func _tick_roar() -> void:
	var w := float(attack_data.get("windup_sec", 1.0))
	if is_instance_valid(_telegraph):
		_telegraph.set_progress(attack_t / w)
	if attack_t >= w:
		attack_t = 0.0
		_finish_telegraph()
		if _dist_to_player() <= float(attack_data.get("radius_m", 7.5)) + PLAYER_RADIUS:
			_hit_player(float(attack_data.get("damage", 15.0)), ROAR_KNOCK_SPEED)
		state = "chase"
		attack_name = ""
		attack_phase = ""


# ---------------------------------------------------------------- 外观

func _process(delta: float) -> void:
	_time += delta * 0.0  # _time 已在物理帧累加
	if _flash > 0.0:
		_flash -= delta
	# 二阶段：轮廓与紫晶整体泛紫红
	var k_flash := clampf(_flash / 0.10, 0.0, 1.0)
	if k_flash > 0.0:
		_mat_body.emission = Color(1, 1, 1) * k_flash * 0.9
		_mat_body.albedo_color = COLOR_PURPLE.lerp(Color(1, 1, 1), k_flash * 0.8)
	elif enraged:
		_mat_body.emission = COLOR_ENRAGED * (0.30 + 0.10 * sin(_time * 5.0))
		_mat_body.albedo_color = COLOR_PURPLE.lerp(COLOR_ENRAGED, 0.35)
	else:
		_mat_body.emission = Color(0, 0, 0)
		_mat_body.albedo_color = COLOR_PURPLE
	var crystal_energy := 2.4 if enraged else 1.7
	_mat_crystal.emission_energy_multiplier = crystal_energy
	_mat_crystal.emission = COLOR_ENRAGED if enraged else COLOR_CRYSTAL
	_mat_wing.emission = COLOR_ENRAGED * 0.8 if enraged else COLOR_CRYSTAL * 0.8
	# 姿态
	var target_tilt := 0.0
	var target_sink := 0.0
	if state == "staggered":
		target_tilt = -0.30
		target_sink = -0.35
	elif state == "phase2_roar":
		target_tilt = 0.22
	elif state == "dead":
		target_tilt = -0.5
		target_sink = -1.2
	elif state == "attack":
		if attack_name == "charge" and attack_phase == "windup":
			target_sink = -0.22
			target_tilt = 0.10
		elif attack_name == "charge" and attack_phase == "dash":
			target_tilt = 0.16
		elif attack_name == "purple_breath" and attack_phase == "active":
			target_tilt = 0.12
		elif attack_name == "claw_combo" and attack_phase != "recovery":
			target_tilt = 0.10
		elif attack_name == "purple_meteor" and attack_phase == "windup":
			target_tilt = 0.16
	_tilt = lerpf(_tilt, target_tilt, 1.0 - exp(-10.0 * delta))
	_sink = lerpf(_sink, target_sink, 1.0 - exp(-10.0 * delta))
	if _visual:
		_visual.rotation.x = _tilt
		_visual.position.y = _sink
		if state == "dead":
			_visual.visible = _dead_t < 2.4
