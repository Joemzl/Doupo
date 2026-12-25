extends Node3D
## 萧炎：移动、越肩朝向、玄重尺三段普攻、爆步闪避、受击、三大斗技与青莲焚身。
## 所有数值来自 data/combat_params.json。
##
## 出招朝向规则：未锁定时朝镜头正前方，锁定时朝锁定目标（普攻与斗技一致）。
## 取消规则：普攻/斗技后摇可被闪避取消；普攻命中后可立即派生斗技或青莲焚身。

const ARENA_RADIUS := 13.1
const DUMMY_RADIUS := 0.55
const HURT_IFRAME := 0.5
const KNOCKBACK_SPEED := 9.0
## 输入缓冲时长：提前按下的键在这段时间内有效，过期作废，避免很早以前的按键突然出招。
const INPUT_BUFFER_SEC := 0.4
const COLOR_GOLD := Color(1.0, 0.596, 0.188)   # #FF9830 常态赤金
const COLOR_FLAME := Color(0.157, 0.878, 0.627) # #28E0A0 青莲青绿
const SKILL_KEYS := ["skill_1_xizhang", "skill_2_bajibeng", "skill_3_yanfen"]
const BURST := 3  # skill_idx 为 3 表示青莲焚身的开启动作

const WaveScript := preload("res://scripts/skill_wave.gd")

var params: Dictionary
var p_params: Dictionary
var combo_table: Array = []
var skill_cfg: Array = []
var burst_cfg: Dictionary = {}
var burn_cfg: Dictionary = {}
var cam_rig: Node3D
var dummy: Node3D
var audio: Node
var fx_parent: Node3D
var on_player_hit: Callable  # func(info: Dictionary)
var on_feedback: Callable    # func(text: String, sub: String, deny: bool)
var on_perfect_dodge: Callable  # func(info: Dictionary)
## 关卡行走区域约束：func(pos: Vector3) -> Vector3。为空时退回到圆形平台约束。
var level_clamp: Callable

var max_hp := 100.0
var hp := 100.0
var atk := 25.0
var move_speed := 6.0
var flame_move_mult := 1.15
var douqi_max := 100.0
var douqi := 50.0
var douqi_regen := 3.0
var flame_max := 100.0
var flame := 0.0
var flame_unlocked := false
var flame_duration := 10.0

var state := "idle" # idle, attack, skill, dodge, hurt, block
var facing_yaw := 0.0
var lock_active := false
var lock_target: Node3D

# 输入缓冲："attack" / "skill1" / "skill2" / "skill3" / "burst"，后按的覆盖先按的
var buffered_action := ""
var buffer_t := 0.0

# 普攻
var combo_step := 0          # 0 表示没有进行中的连段
var atk_windup := 0.0
var atk_active := 0.0
var atk_recovery := 0.0
var atk_t := 0.0
var atk_phase := ""          # windup / active / recovery
var atk_did_hit := false
## 后摇进行到这个比例后，缓冲的下一段普攻（或未命中时的斗技）才能打断剩余后摇。
var chain_recovery_ratio := 0.5
var combo_grace := 0.0

# 斗技 / 青莲焚身开启动作
var skill_idx := -1          # 0 吸掌 / 1 八极崩 / 2 焰分噬浪尺 / 3 青莲焚身
var skill_phase := ""        # windup / dash / active / recovery
var skill_t := 0.0
var skill_flame := false     # 释放时是否处于青莲态（决定用强化版）
var skill_cd := [0.0, 0.0, 0.0]
var dash_target := Vector3.ZERO
var _dash_afterimage_t := 0.0

# 青莲焚身
var flame_active := false
var flame_time_left := 0.0
var burst_invuln := 0.0

# 闪避
var dodge_cd := 0.0
var dodge_t := 0.0
var dodge_dir := Vector3.FORWARD
var dodge_iframe_left := 0.0
var _afterimage_t := 0.0

# 受击
var hurt_t := 0.0
var hurt_iframe := 0.0
var knock_vel := Vector3.ZERO
var _hurt_flash := 0.0
var dead := false
var dodge_elapsed := 0.0

# 加速跑 / 格挡 / 跳跃
var sprint_mult := 1.35
var block_params: Dictionary = {}
var block_move_mult := 0.5
var block_damage_mult := 0.4
var block_facing_half := 0.0
var guard_iframe := 0.0
var on_ground := true
var vel_y := 0.0
var jump_speed := 6.5
var jump_gravity := 23.8

var _visual: Node3D
var _capsule_mesh: CapsuleMesh
var _mat_body: StandardMaterial3D
var _mat_ruler: StandardMaterial3D
var _mat_stripe: StandardMaterial3D
var _mat_ring: StandardMaterial3D
var _ruler_pivot: Node3D
var _ruler_yaw := 0.0
var _ruler_pitch := 0.0
var _body_tilt := 0.0
var _time := 0.0
var _step_lunge_done := false


func setup(p_params_data: Dictionary, p_cam: Node3D, p_dummy: Node3D, p_audio: Node, p_fx_parent: Node3D) -> void:
	params = p_params_data
	p_params = p_params_data.get("player", {})
	cam_rig = p_cam
	dummy = p_dummy
	audio = p_audio
	fx_parent = p_fx_parent
	var skills: Dictionary = params.get("skills", {})
	combo_table = skills.get("basic_combo", [])
	skill_cfg.clear()
	for key in SKILL_KEYS:
		skill_cfg.append(skills.get(key, {}))
	burst_cfg = skills.get("flame_burst_r", {})
	burn_cfg = params.get("burn_status", {})
	max_hp = float(p_params.get("max_hp", 100.0))
	hp = max_hp
	atk = float(p_params.get("base_atk", 25.0))
	move_speed = float(p_params.get("move_speed", 6.0))
	flame_move_mult = float(p_params.get("flame_move_speed_mult", 1.15))
	douqi_max = float(p_params.get("douqi_max", 100.0))
	douqi = float(p_params.get("douqi_init_after_altar", 50.0))
	douqi_regen = float(p_params.get("douqi_regen_per_sec", 3.0))
	flame_max = float(p_params.get("flame_max", 100.0))
	flame_duration = float(p_params.get("flame_duration_sec", 10.0))
	flame = 0.0
	chain_recovery_ratio = float(p_params.get("combo_chain_recovery_ratio", 0.5))
	sprint_mult = float(p_params.get("sprint", {}).get("speed_mult", 1.35))
	block_params = p_params.get("block", {})
	block_move_mult = float(block_params.get("move_speed_mult", 0.5))
	block_damage_mult = float(block_params.get("damage_mult", 0.4))
	block_facing_half = deg_to_rad(float(block_params.get("facing_half_angle_deg", 90.0)))
	var jp: Dictionary = p_params.get("jump", {})
	var jh := float(jp.get("height_m", 0.9))
	var jt := float(jp.get("air_time_sec", 0.55))
	jump_speed = 4.0 * jh / maxf(jt, 0.001)
	jump_gravity = 8.0 * jh / maxf(jt * jt, 0.0001)
	_build_visual()


func _build_visual() -> void:
	_visual = Node3D.new()
	add_child(_visual)
	_capsule_mesh = CapsuleMesh.new()
	_capsule_mesh.radius = float(p_params.get("radius_m", 0.4))
	_capsule_mesh.height = float(p_params.get("height_m", 1.8))
	_capsule_mesh.radial_segments = 20
	_capsule_mesh.rings = 6
	_mat_body = StandardMaterial3D.new()
	_mat_body.albedo_color = Color(0.23, 0.25, 0.29)
	_mat_body.roughness = 0.55
	_mat_body.emission_enabled = true
	_mat_body.emission = Color(0, 0, 0)
	_capsule_mesh.material = _mat_body
	var body := MeshInstance3D.new()
	body.mesh = _capsule_mesh
	body.position = Vector3(0, 0.9, 0)
	_visual.add_child(body)

	# 头部方向标记（正前方 -Z 的小鼻尖）
	var nose := MeshInstance3D.new()
	var nose_mesh := BoxMesh.new()
	nose_mesh.size = Vector3(0.16, 0.10, 0.22)
	nose.mesh = nose_mesh
	nose.position = Vector3(0, 1.62, -0.36)
	var nose_mat := StandardMaterial3D.new()
	nose_mat.albedo_color = Color(0.95, 0.62, 0.22)
	nose_mat.emission_enabled = true
	nose_mat.emission = Color(0.35, 0.18, 0.03)
	nose.material_override = nose_mat
	_visual.add_child(nose)

	# 玄重尺
	_ruler_pivot = Node3D.new()
	_ruler_pivot.position = Vector3(0.34, 1.25, -0.05)
	_visual.add_child(_ruler_pivot)
	_mat_ruler = StandardMaterial3D.new()
	_mat_ruler.albedo_color = Color(0.07, 0.07, 0.09)
	_mat_ruler.roughness = 0.4
	_mat_ruler.metallic = 0.35
	_mat_ruler.emission_enabled = true
	_mat_ruler.emission = COLOR_GOLD * 0.2
	var ruler := MeshInstance3D.new()
	var ruler_mesh := BoxMesh.new()
	ruler_mesh.size = Vector3(0.24, 1.55, 0.075)
	ruler.mesh = ruler_mesh
	ruler.position = Vector3(0, -0.72, 0)
	ruler.material_override = _mat_ruler
	_ruler_pivot.add_child(ruler)
	# 尺身纹路：常态赤金，青莲态青绿
	var stripe := MeshInstance3D.new()
	var stripe_mesh := BoxMesh.new()
	stripe_mesh.size = Vector3(0.06, 1.3, 0.085)
	stripe.mesh = stripe_mesh
	stripe.position = Vector3(0, -0.72, 0)
	_mat_stripe = StandardMaterial3D.new()
	_mat_stripe.albedo_color = COLOR_GOLD
	_mat_stripe.emission_enabled = true
	_mat_stripe.emission = COLOR_GOLD * 0.6
	stripe.material_override = _mat_stripe
	_ruler_pivot.add_child(stripe)
	_ruler_pivot.rotation = Vector3(-0.18, 0.35, 0.25)
	_ruler_pitch = -0.18
	_ruler_yaw = 0.35

	# 脚下朝向指示环
	var ring := MeshInstance3D.new()
	var ring_mesh := TorusMesh.new()
	ring_mesh.inner_radius = 0.52
	ring_mesh.outer_radius = 0.58
	ring_mesh.rings = 24
	ring_mesh.ring_segments = 6
	ring.mesh = ring_mesh
	ring.position = Vector3(0, 0.03, 0)
	_mat_ring = StandardMaterial3D.new()
	_mat_ring.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_mat_ring.albedo_color = Color(COLOR_GOLD.r, COLOR_GOLD.g, COLOR_GOLD.b, 0.55)
	_mat_ring.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ring.material_override = _mat_ring
	ring.name = "FeetRing"
	_visual.add_child(ring)


func reset(pos: Vector3, yaw_deg: float) -> void:
	global_position = pos
	facing_yaw = deg_to_rad(yaw_deg)
	rotation.y = facing_yaw
	hp = max_hp
	douqi = float(p_params.get("douqi_init_after_altar", 50.0))
	flame = float(p_params.get("flame_init_after_altar", 25.0)) if flame_unlocked else 0.0
	flame_active = false
	flame_time_left = 0.0
	burst_invuln = 0.0
	state = "idle"
	combo_step = 0
	atk_phase = ""
	atk_windup = 0.0
	atk_active = 0.0
	atk_recovery = 0.0
	skill_idx = -1
	skill_phase = ""
	skill_cd = [0.0, 0.0, 0.0]
	buffered_action = ""
	buffer_t = 0.0
	combo_grace = 0.0
	dodge_cd = 0.0
	dodge_t = 0.0
	dodge_iframe_left = 0.0
	hurt_t = 0.0
	hurt_iframe = 0.0
	knock_vel = Vector3.ZERO
	lock_active = false
	lock_target = null
	_hurt_flash = 0.0
	dead = false
	dodge_elapsed = 0.0
	on_ground = true
	vel_y = 0.0
	guard_iframe = 0.0


# ---------------------------------------------------------------- 输入

func _unhandled_input(event: InputEvent) -> void:
	if dead:
		return
	if event.is_action_pressed("attack"):
		if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED and event is InputEventMouseButton:
			# 鼠标被 Esc 释放后，点击窗口只重新捕获鼠标，不出招。
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
			return
		queue_attack()
	elif event.is_action_pressed("dodge"):
		_try_dodge()
	elif event.is_action_pressed("block"):
		if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED and event is InputEventMouseButton:
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
			return
		_try_block()
	elif event.is_action_pressed("jump"):
		_try_jump()
	elif event.is_action_pressed("lock_on"):
		toggle_lock()
	elif event.is_action_pressed("skill_1"):
		request_skill(0)
	elif event.is_action_pressed("skill_2"):
		request_skill(1)
	elif event.is_action_pressed("skill_3"):
		request_skill(2)
	elif event.is_action_pressed("flame_burst"):
		request_burst()


func _queue(action: String) -> void:
	buffered_action = action
	buffer_t = INPUT_BUFFER_SEC


func queue_attack() -> void:
	if not on_ground:
		return
	_queue("attack")


## 按下斗技键：冷却中或斗气不足时直接拒绝并提示，不进入缓冲。
func request_skill(i: int) -> bool:
	if not on_ground:
		_feedback("空中不能出招", "", true)
		return false
	var reason := _skill_block_reason(i)
	if reason != "":
		_feedback(reason, _skill_name(i), true)
		return false
	_queue("skill%d" % (i + 1))
	return true


func request_burst() -> bool:
	if not on_ground:
		_feedback("空中不能出招", "", true)
		return false
	var reason := _burst_block_reason()
	if reason != "":
		_feedback(reason, "", true)
		return false
	_queue("burst")
	return true


func _skill_block_reason(i: int) -> String:
	var cfg: Dictionary = skill_cfg[i]
	if skill_cd[i] > 0.0:
		return "冷却中 %.1f 秒" % skill_cd[i]
	if douqi < float(cfg.get("douqi_cost", 0.0)):
		return "斗气不足（需要 %d）" % int(cfg.get("douqi_cost", 0))
	return ""


func _burst_block_reason() -> String:
	if flame_active:
		return "青莲焚身持续中"
	if not flame_unlocked or flame < flame_max:
		return "异火未满 100"
	return ""


func _skill_name(i: int, flame_version: bool = false) -> String:
	var cfg: Dictionary = skill_cfg[i]
	return String(cfg.get("flame_name" if flame_version else "name", ""))


func _feedback(text: String, sub: String = "", deny: bool = false) -> void:
	if on_feedback.is_valid():
		on_feedback.call(text, sub, deny)


func toggle_lock() -> void:
	if not is_instance_valid(dummy) or not dummy.is_targetable():
		release_lock()
		return
	lock_active = not lock_active
	lock_target = dummy if lock_active else null
	cam_rig.locked = lock_active
	cam_rig.lock_target = dummy if lock_active else null


func release_lock() -> void:
	lock_active = false
	lock_target = null
	cam_rig.locked = false
	cam_rig.lock_target = null


func _get_move_input() -> Vector2:
	var v := Vector2.ZERO
	if Input.is_action_pressed("move_forward"):
		v.y += 1.0
	if Input.is_action_pressed("move_back"):
		v.y -= 1.0
	if Input.is_action_pressed("move_left"):
		v.x -= 1.0
	if Input.is_action_pressed("move_right"):
		v.x += 1.0
	return v.limit_length(1.0)


func _get_move_dir_world() -> Vector3:
	var v := _get_move_input()
	if v.length() < 0.01:
		return Vector3.ZERO
	var f: Vector3 = cam_rig.get_flat_forward()
	var r: Vector3 = cam_rig.get_flat_right()
	return (f * v.y + r * v.x).normalized()


func current_move_speed() -> float:
	var m := move_speed * (flame_move_mult if flame_active else 1.0)
	if _is_sprinting():
		m *= sprint_mult
	elif state == "block":
		m *= block_move_mult
	return m


func _is_sprinting() -> bool:
	return state == "idle" and on_ground and Input.is_action_pressed("sprint")


func is_invulnerable() -> bool:
	return dodge_iframe_left > 0.0 or hurt_iframe > 0.0 or burst_invuln > 0.0


func _face_dir(dir: Vector3) -> void:
	if dir.length() < 0.001:
		return
	facing_yaw = atan2(-dir.x, -dir.z)
	rotation.y = facing_yaw


func _dir_from_yaw(yaw: float) -> Vector3:
	return Vector3(-sin(yaw), 0.0, -cos(yaw))


func _lock_dir() -> Vector3:
	if lock_active and is_instance_valid(lock_target) and lock_target.is_targetable():
		var d: Vector3 = lock_target.global_position - global_position
		d.y = 0.0
		if d.length() > 0.01:
			return d.normalized()
	return Vector3.ZERO


## 出招朝向：锁定时朝目标，否则朝镜头正前方。
func _face_aim() -> void:
	var lock_dir := _lock_dir()
	if lock_dir.length() > 0.01:
		_face_dir(lock_dir)
	else:
		_face_dir(cam_rig.get_flat_forward())


func _accent() -> Color:
	return COLOR_FLAME if flame_active else COLOR_GOLD


## 资源回复入口：青莲焚身期间不再获得异火值。
func add_flame(amount: float) -> void:
	if not flame_unlocked or flame_active or amount <= 0.0:
		return
	flame = minf(flame_max, flame + amount)


func add_douqi(amount: float) -> void:
	douqi = clampf(douqi + amount, 0.0, douqi_max)


func _try_block() -> void:
	if state != "idle" or not on_ground or dead:
		return
	state = "block"
	combo_step = 0
	atk_phase = ""
	skill_idx = -1
	skill_phase = ""
	buffered_action = ""


func _try_jump() -> void:
	if not on_ground:
		return
	if state == "attack" or state == "skill" or state == "dodge" or state == "hurt":
		return
	on_ground = false
	vel_y = jump_speed
	combo_step = 0
	atk_phase = ""
	skill_idx = -1
	skill_phase = ""
	buffered_action = ""
	if state == "block":
		state = "idle"
	if audio:
		audio.play("dodge", 0.05)


# ---------------------------------------------------------------- 闪避

func _try_dodge() -> void:
	if state == "dodge" or dodge_cd > 0.0 or state == "hurt" or not on_ground:
		return
	if state == "attack" and atk_phase != "recovery":
		return
	if state == "skill" and (skill_phase != "recovery" or skill_idx == BURST):
		return
	# 闪避方向：WASD 相对镜头；无输入则朝角色当前朝向
	var dir := _get_move_dir_world()
	if dir.length() < 0.01:
		dir = _dir_from_yaw(facing_yaw)
	dodge_dir = dir
	state = "dodge"
	combo_step = 0
	atk_phase = ""
	skill_idx = -1
	skill_phase = ""
	buffered_action = ""
	var d_params: Dictionary = p_params.get("dodge", {})
	dodge_t = float(d_params.get("duration_sec", 0.28))
	dodge_cd = float(d_params.get("cooldown_sec", 0.8))
	dodge_iframe_left = float(d_params.get("iframe_sec", 0.25))
	_afterimage_t = 0.0
	_face_dir(dir)
	dodge_elapsed = 0.0
	if audio:
		audio.play("dodge")
	_spawn_afterimage()


func _spawn_afterimage() -> void:
	var mi := MeshInstance3D.new()
	var cap := CapsuleMesh.new()
	cap.radius = float(p_params.get("radius_m", 0.4))
	cap.height = float(p_params.get("height_m", 1.8))
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	var c := _accent()
	mat.albedo_color = Color(c.r, c.g, c.b, 0.45)
	mi.mesh = cap
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fx_parent.add_child(mi)
	mi.position = global_position + Vector3(0, 0.9, 0)
	mi.rotation.y = facing_yaw
	var tw := mi.create_tween()
	tw.tween_property(mat, "albedo_color:a", 0.0, 0.28)
	tw.tween_callback(mi.queue_free)


# ---------------------------------------------------------------- 普攻

func _start_attack(step: int) -> void:
	combo_step = step
	var c: Dictionary = combo_table[step - 1]
	state = "attack"
	atk_phase = "windup"
	atk_t = 0.0
	atk_windup = float(c.get("windup_sec", 0.2))
	atk_active = float(c.get("active_sec", 0.12))
	atk_recovery = float(c.get("recovery_sec", 0.3))
	atk_did_hit = false
	combo_grace = 0.0
	_step_lunge_done = false
	_face_aim()
	if audio:
		audio.play("swing_%d" % step)


func _do_hit_check(step: int) -> void:
	if atk_did_hit:
		return
	var c: Dictionary = combo_table[step - 1]
	if not _target_in_sector(float(c.get("range_m", 2.8)), float(c.get("arc_deg", 110.0))):
		return
	atk_did_hit = true
	_emit_hit({
		"source": "basic",
		"step": step,
		"damage": atk * float(c.get("atk_mult", 1.0)),
		"stagger": float(c.get("stagger", 0.0)),
		"hitstop": float(c.get("hitstop_sec", 0.04)),
		"douqi_gain": float(c.get("douqi_gain", 0.0)),
		"flame_gain": float(c.get("flame_gain", 0.0)),
		"burn_stacks": int(c.get("flame_burn_stacks", 1)) if flame_active else 0,
		"shake": [0.10, 0.14, 0.24][step - 1],
		"kind": "normal",
		"sound": "hit_%d" % step,
		"flash_radius": 0.78 if step == 3 else 0.6,
		"flash_color": _accent(),
	})


func _target_in_sector(rng: float, arc_deg: float) -> bool:
	if not is_instance_valid(dummy) or not dummy.is_targetable():
		return false
	var to: Vector3 = dummy.global_position - global_position
	to.y = 0.0
	var dist := to.length()
	if dist > rng + _target_radius():
		return false
	if dist > 0.25:
		var ang := _dir_from_yaw(facing_yaw).angle_to(to.normalized())
		if ang > deg_to_rad(arc_deg) * 0.5:
			return false
	return true


func _emit_hit(info: Dictionary) -> void:
	if on_player_hit.is_valid():
		on_player_hit.call(info)


func _tick_attack(delta: float) -> void:
	atk_t += delta
	if atk_phase == "windup":
		if atk_t >= atk_windup:
			atk_t -= atk_windup
			atk_phase = "active"
			# 主动帧开始时给一次小前冲，增加重量感
			if not _step_lunge_done:
				_step_lunge_done = true
				var lunge: float = [0.32, 0.26, 0.42][combo_step - 1]
				global_position += _dir_from_yaw(facing_yaw) * lunge
			var c: Dictionary = combo_table[combo_step - 1]
			var radius := float(c.get("range_m", 2.8)) + 0.25
			_make_slash(radius, float(c.get("arc_deg", 110.0)), _accent(), combo_step == 2)
			_do_hit_check(combo_step)
	if atk_phase == "active" or atk_phase == "recovery":
		# 命中后可立即派生斗技；未命中时要等后摇过半
		if _buffered_is_skill() and (atk_did_hit or (atk_phase == "recovery" and atk_t >= atk_recovery * chain_recovery_ratio)):
			var a := buffered_action
			buffered_action = ""
			if _execute_action(a):
				return
	if atk_phase == "active":
		if atk_t >= atk_active:
			atk_t -= atk_active
			atk_phase = "recovery"
	if atk_phase == "recovery":
		# 后摇可被闪避取消；也允许慢速移动
		var mv := _get_move_dir_world()
		if mv.length() > 0.01:
			global_position += mv * current_move_speed() * 0.35 * delta
		if buffered_action == "attack" and atk_t >= atk_recovery * chain_recovery_ratio:
			buffered_action = ""
			_start_attack(combo_step % 3 + 1)
			return
		if atk_t >= atk_recovery:
			state = "idle"
			atk_phase = ""
			combo_grace = 0.55
			atk_t = 0.0


func _buffered_is_skill() -> bool:
	return buffered_action.begins_with("skill") or buffered_action == "burst"


## 执行一个缓冲动作；资源条件在执行时再检查一次（缓冲期间可能变化）。
func _execute_action(a: String) -> bool:
	if a == "attack":
		var next_step := 1
		if combo_grace > 0.0 and combo_step > 0:
			next_step = combo_step % 3 + 1
		_start_attack(next_step)
		return true
	if a == "burst":
		return _start_burst()
	if a.begins_with("skill"):
		return _start_skill(int(a.substr(5)) - 1)
	return false


func _make_slash(radius: float, arc_deg: float, color: Color, reverse: bool) -> void:
	var mesh := ImmediateMesh.new()
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.vertex_color_use_as_albedo = true
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.albedo_color = Color.WHITE
	var segs := 26
	var half := deg_to_rad(arc_deg) * 0.5
	var inner := radius * 0.3
	# 光弧中心对齐角色朝向：前向 (-sin(yaw), -cos(yaw)) 对应 sin/cos 参数角 yaw + PI
	var base_angle := facing_yaw + PI
	mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i in segs + 1:
		var t := float(i) / segs
		var a_off := lerpf(-half, half, t)
		if reverse:
			a_off = -a_off
		var a := base_angle + a_off
		var edge := pow(sin(t * PI), 0.55)
		mesh.surface_set_color(Color(color.r, color.g, color.b, 0.10 * edge))
		mesh.surface_add_vertex(Vector3(sin(a) * inner, 0, cos(a) * inner))
		mesh.surface_set_color(Color(color.r, color.g, color.b, 0.95 * edge))
		mesh.surface_add_vertex(Vector3(sin(a) * radius, 0, cos(a) * radius))
	mesh.surface_end()
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fx_parent.add_child(mi)
	mi.position = global_position + Vector3(0, 1.05 + (0.1 if reverse else 0.0), 0)
	var tw := mi.create_tween()
	tw.set_parallel(true)
	tw.tween_property(mi, "scale", Vector3(1.16, 1.0, 1.16), 0.16).set_ease(Tween.EASE_OUT)
	tw.tween_property(mat, "albedo_color:a", 0.0, 0.17)
	tw.chain().tween_callback(mi.queue_free)


# ---------------------------------------------------------------- 斗技

func _start_skill(i: int) -> bool:
	var reason := _skill_block_reason(i)
	if reason != "":
		_feedback(reason, _skill_name(i), true)
		return false
	var cfg: Dictionary = skill_cfg[i]
	douqi -= float(cfg.get("douqi_cost", 0.0))
	skill_cd[i] = float(cfg.get("cooldown_sec", 0.0))
	state = "skill"
	skill_idx = i
	skill_phase = "windup"
	skill_t = 0.0
	skill_flame = flame_active
	combo_step = 0
	combo_grace = 0.0
	atk_phase = ""
	_face_aim()
	if audio:
		audio.play(["xizhang_cast", "charge_short", "charge"][i])
	return true


func _skill_variant(i: int) -> Dictionary:
	var cfg: Dictionary = skill_cfg[i]
	return cfg.get("flame" if skill_flame else "normal", {})


func _tick_skill(delta: float) -> void:
	skill_t += delta
	match skill_idx:
		0:
			_tick_xizhang(delta)
		1:
			_tick_bajibeng(delta)
		2:
			_tick_yanfen(delta)
		BURST:
			_tick_burst(delta)
		_:
			state = "idle"


func _tick_skill_recovery(delta: float, recovery: float) -> void:
	var mv := _get_move_dir_world()
	if mv.length() > 0.01:
		global_position += mv * current_move_speed() * 0.35 * delta
	if skill_t >= recovery:
		_end_skill()


func _end_skill() -> void:
	state = "idle"
	skill_idx = -1
	skill_phase = ""
	skill_t = 0.0


# 斗技 1 · 吸掌：前摇后放出吸扯光束，指向/锁定范围内的目标时突进到目标身前拍掌。
func _tick_xizhang(delta: float) -> void:
	var cfg: Dictionary = skill_cfg[0]
	if skill_phase == "windup":
		var windup := float(cfg.get("windup_sec", 0.18))
		if skill_t < windup:
			return
		skill_t -= windup
		_face_aim()
		var found := _find_xizhang_target(cfg)
		var beam_end: Vector3 = (dummy.global_position if found else global_position + _dir_from_yaw(facing_yaw) * float(cfg.get("range_m", 8.0)))
		_spawn_beam(beam_end)
		if found:
			skill_phase = "dash"
			_dash_afterimage_t = 0.0
		else:
			skill_phase = "recovery"
			_feedback("吸掌落空", "范围 %.0f 米内没有指向的目标" % float(cfg.get("range_m", 8.0)))
	if skill_phase == "dash":
		var to := dash_target - global_position
		to.y = 0.0
		var step := float(cfg.get("dash_speed_mps", 32.0)) * delta
		_dash_afterimage_t -= delta
		if _dash_afterimage_t <= 0.0:
			_dash_afterimage_t = 0.035
			_spawn_afterimage()
		if to.length() <= step:
			global_position = Vector3(dash_target.x, 0.0, dash_target.z)
			skill_phase = "active"
			skill_t = 0.0
			_xizhang_palm(cfg)
		else:
			global_position += to.normalized() * step
		return
	if skill_phase == "active":
		if skill_t >= float(cfg.get("active_sec", 0.1)):
			skill_t -= float(cfg.get("active_sec", 0.1))
			skill_phase = "recovery"
	if skill_phase == "recovery":
		_tick_skill_recovery(delta, float(cfg.get("recovery_sec", 0.35)))


func _find_xizhang_target(cfg: Dictionary) -> bool:
	if not is_instance_valid(dummy) or not dummy.is_targetable():
		return false
	var to: Vector3 = dummy.global_position - global_position
	to.y = 0.0
	var dist := to.length()
	if dist > float(cfg.get("range_m", 8.0)) + _target_radius():
		return false
	var locked_on_dummy := lock_active and lock_target == dummy
	if not locked_on_dummy and dist > 0.25:
		var ang := _dir_from_yaw(facing_yaw).angle_to(to.normalized())
		if ang > deg_to_rad(float(cfg.get("aim_half_angle_deg", 25.0))):
			return false
	if dist > 0.01:
		_face_dir(to.normalized())
	var stop := float(cfg.get("stop_distance_m", 2.2))
	if dist <= stop:
		dash_target = global_position
	else:
		dash_target = dummy.global_position - to.normalized() * stop
	dash_target.y = 0.0
	return true


func _xizhang_palm(cfg: Dictionary) -> void:
	var v := _skill_variant(0)
	var hit := false
	if skill_flame:
		var r := float(v.get("aoe_radius_m", 3.0))
		_spawn_ground_ring(global_position, r, COLOR_FLAME, 0.22)
		hit = _target_within(global_position, r)
	else:
		hit = _target_within(global_position, float(cfg.get("stop_distance_m", 2.2)) + 0.4)
	if audio:
		audio.play("palm")
	if not hit:
		return
	_emit_hit({
		"source": "xizhang",
		"damage": atk * float(v.get("atk_mult", 1.2)),
		"stagger": float(v.get("stagger", 0.0)),
		"hitstop": float(v.get("hitstop_sec", 0.05)),
		"flame_gain": float(v.get("flame_gain", 0.0)),
		"burn_stacks": int(v.get("burn_stacks", 0)),
		"shake": 0.2 if skill_flame else 0.15,
		"kind": "skill",
		"sound": "hit_2",
		"flash_radius": 0.75,
		"flash_color": COLOR_FLAME if skill_flame else COLOR_GOLD,
	})


func _target_within(center: Vector3, radius: float) -> bool:
	if not is_instance_valid(dummy) or not dummy.is_targetable():
		return false
	var to: Vector3 = dummy.global_position - center
	to.y = 0.0
	return to.length() <= radius + _target_radius()


func _target_radius() -> float:
	if is_instance_valid(dummy):
		var r = dummy.get("body_radius")
		if r != null:
			return float(r)
	return DUMMY_RADIUS


# 斗技 2 · 八极崩：近身蓄劲重击，高削韧；青莲版引爆全部灼烧。
func _tick_bajibeng(delta: float) -> void:
	var cfg: Dictionary = skill_cfg[1]
	if skill_phase == "windup":
		var windup := float(cfg.get("windup_sec", 0.28))
		if skill_t < windup:
			return
		skill_t -= windup
		skill_phase = "active"
		_face_aim()
		global_position += _dir_from_yaw(facing_yaw) * float(cfg.get("lunge_m", 0.5))
		_clamp_to_arena()
		var c := COLOR_FLAME if skill_flame else COLOR_GOLD
		_make_slash(float(cfg.get("range_m", 3.2)) + 0.2, float(cfg.get("arc_deg", 90.0)), c, false)
		_spawn_ground_ring(global_position + _dir_from_yaw(facing_yaw) * 1.6, 1.9, c, 0.2)
		if audio:
			audio.play("heavy_swing")
		if _target_in_sector(float(cfg.get("range_m", 3.2)), float(cfg.get("arc_deg", 90.0))):
			var v := _skill_variant(1)
			_emit_hit({
				"source": "bajibeng",
				"damage": atk * float(v.get("atk_mult", 2.2)),
				"stagger": float(v.get("stagger", 35.0)),
				"hitstop": float(v.get("hitstop_sec", 0.09)),
				"flame_gain": float(v.get("flame_gain", 0.0)),
				"detonate": bool(v.get("detonate_burn", false)),
				"detonate_damage_per_stack": atk * float(burn_cfg.get("detonate_atk_mult_per_stack", 0.8)),
				"shake": 0.32,
				"kind": "skill",
				"sound": "heavy_hit",
				"flash_radius": 0.95,
				"flash_color": c,
			})
	if skill_phase == "active":
		if skill_t >= float(cfg.get("active_sec", 0.12)):
			skill_t -= float(cfg.get("active_sec", 0.12))
			skill_phase = "recovery"
	if skill_phase == "recovery":
		_tick_skill_recovery(delta, float(cfg.get("recovery_sec", 0.5)))


# 斗技 3 · 焰分噬浪尺：原地蓄力后挥出穿透尺芒；青莲版更宽更远并留下灼烧带。
func _tick_yanfen(delta: float) -> void:
	var cfg: Dictionary = skill_cfg[2]
	if skill_phase == "windup":
		var windup := float(cfg.get("windup_sec", 0.45))
		if skill_t < windup:
			return
		skill_t -= windup
		skill_phase = "recovery"
		_face_aim()
		_launch_wave(cfg)
	if skill_phase == "recovery":
		_tick_skill_recovery(delta, float(cfg.get("recovery_sec", 0.45)))


func _launch_wave(cfg: Dictionary) -> void:
	var v := _skill_variant(2)
	var c := COLOR_FLAME if skill_flame else COLOR_GOLD
	var wave = WaveScript.new()
	wave.speed = float(cfg.get("projectile_speed_mps", 26.0))
	wave.max_range = float(v.get("range_m", 12.0))
	wave.width = float(v.get("width_m", 3.5))
	wave.color = c
	wave.target = dummy
	wave.target_radius = _target_radius()
	wave.on_hit = _emit_hit
	wave.hit_info = {
		"source": "yanfen",
		"damage": atk * float(v.get("atk_mult", 3.2)),
		"stagger": float(v.get("stagger", 22.0)),
		"hitstop": float(v.get("hitstop_sec", 0.07)),
		"flame_gain": float(v.get("flame_gain", 0.0)),
		"shake": 0.28,
		"kind": "skill",
		"sound": "hit_3",
		"flash_radius": 0.9,
		"flash_color": c,
	}
	if skill_flame:
		wave.trail_enabled = true
		wave.trail_duration = float(v.get("trail_duration_sec", 3.0))
		wave.trail_tick = float(v.get("trail_tick_sec", 0.75))
		wave.trail_info = {
			"source": "yanfen_trail",
			"damage": float(v.get("trail_tick_damage", 12.0)),
			"stagger": 0.0,
			"hitstop": 0.0,
			"burn_stacks": int(v.get("trail_burn_stacks_per_tick", 1)),
			"shake": 0.0,
			"kind": "burn",
			"sound": "burn_tick",
			"flash_radius": 0.0,
			"flash_color": COLOR_FLAME,
		}
	fx_parent.add_child(wave)
	wave.launch(global_position + _dir_from_yaw(facing_yaw) * 0.6, _dir_from_yaw(facing_yaw))
	if audio:
		audio.play("wave")


# ---------------------------------------------------------------- 青莲焚身

func _start_burst() -> bool:
	var reason := _burst_block_reason()
	if reason != "":
		_feedback(reason, "", true)
		return false
	state = "skill"
	skill_idx = BURST
	skill_phase = "active"
	skill_t = 0.0
	skill_flame = true
	combo_step = 0
	combo_grace = 0.0
	atk_phase = ""
	flame_active = true
	flame_time_left = flame_duration
	flame = flame_max
	burst_invuln = float(burst_cfg.get("invuln_sec", 0.5))
	var r := float(burst_cfg.get("radius_m", 5.0))
	_spawn_ground_ring(global_position, r, COLOR_FLAME, 0.35)
	if audio:
		audio.play("ignite")
	_feedback("青莲焚身！", "%.0f 秒内全斗技进化 · 移速 +%d%%" % [flame_duration, int(round((flame_move_mult - 1.0) * 100.0))])
	if _target_within(global_position, r):
		_emit_hit({
			"source": "burst",
			"damage": atk * float(burst_cfg.get("atk_mult", 1.5)),
			"stagger": 0.0,
			"hitstop": float(burst_cfg.get("hitstop_sec", 0.06)),
			"burn_stacks": int(burst_cfg.get("burn_stacks", 1)),
			"shake": 0.34,
			"kind": "skill",
			"sound": "hit_3",
			"flash_radius": 1.0,
			"flash_color": COLOR_FLAME,
		})
	return true


func _tick_burst(_delta: float) -> void:
	if skill_t >= float(burst_cfg.get("lock_sec", 0.3)):
		_end_skill()


func _tick_flame(delta: float) -> void:
	if not flame_active:
		return
	flame_time_left = maxf(0.0, flame_time_left - delta)
	flame = flame_max * flame_time_left / maxf(flame_duration, 0.001)
	if flame_time_left <= 0.0:
		flame_active = false
		flame = 0.0
		_feedback("青莲焚身结束", "")


# ---------------------------------------------------------------- 特效

func _spawn_beam(end_pos: Vector3) -> void:
	var start := global_position + Vector3(0, 1.2, 0)
	var end := Vector3(end_pos.x, 1.2, end_pos.z)
	var length := start.distance_to(end)
	if length < 0.1:
		return
	var cyl := CylinderMesh.new()
	cyl.top_radius = 0.09
	cyl.bottom_radius = 0.09
	cyl.height = length
	cyl.radial_segments = 8
	cyl.rings = 1
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	var c := COLOR_FLAME if skill_flame else COLOR_GOLD
	mat.albedo_color = Color(c.r, c.g, c.b, 0.85)
	var mi := MeshInstance3D.new()
	mi.mesh = cyl
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fx_parent.add_child(mi)
	var mid := (start + end) * 0.5
	var dir := (end - start).normalized()
	# 圆柱默认沿 Y 轴，旋转到 dir 方向
	var axis := Vector3.UP.cross(dir)
	var b := Basis()
	if axis.length() > 0.0001:
		b = Basis(axis.normalized(), Vector3.UP.angle_to(dir))
	mi.transform = Transform3D(b, mid)
	var tw := mi.create_tween()
	tw.set_parallel(true)
	tw.tween_property(mat, "albedo_color:a", 0.0, 0.25)
	tw.tween_property(mi, "scale", Vector3(2.2, 1.0, 2.2), 0.25)
	tw.chain().tween_callback(mi.queue_free)


func _spawn_ground_ring(center: Vector3, radius: float, color: Color, duration: float) -> void:
	var torus := TorusMesh.new()
	torus.inner_radius = 0.82
	torus.outer_radius = 1.0
	torus.rings = 48
	torus.ring_segments = 4
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.albedo_color = Color(color.r, color.g, color.b, 0.9)
	var mi := MeshInstance3D.new()
	mi.mesh = torus
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fx_parent.add_child(mi)
	mi.position = Vector3(center.x, 0.08, center.z)
	mi.scale = Vector3(radius * 0.2, 0.3, radius * 0.2)
	var tw := mi.create_tween()
	tw.set_parallel(true)
	tw.tween_property(mi, "scale", Vector3(radius, 0.3, radius), duration).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	tw.tween_property(mat, "albedo_color:a", 0.0, duration * 1.4)
	tw.chain().tween_callback(mi.queue_free)


# ---------------------------------------------------------------- 受击

func take_hit(damage: float, from_pos: Vector3) -> Dictionary:
	return take_hit_knock(damage, from_pos, KNOCKBACK_SPEED)


## knock_speed 为击退初速（衰减 12/s，位移 ≈ 初速/12 米）。
func take_hit_knock(damage: float, from_pos: Vector3, knock_speed: float, blockable: bool = false) -> Dictionary:
	if dead:
		return {"result": "ignored"}
	if burst_invuln > 0.0:
		return {"result": "armored"}
	if state == "dodge" and dodge_iframe_left > 0.0:
		var d_params: Dictionary = p_params.get("dodge", {})
		var win := float(d_params.get("perfect_window_sec", 0.2))
		if dodge_elapsed <= win:
			add_douqi(float(d_params.get("perfect_douqi_gain", 25.0)))
			add_flame(float(d_params.get("perfect_flame_gain", 15.0)))
			var info := {"slowmo_scale": float(d_params.get("perfect_slowmo_scale", 0.35)), "slowmo_sec": float(d_params.get("perfect_slowmo_sec", 0.15))}
			if on_perfect_dodge.is_valid():
				on_perfect_dodge.call(info)
			return {"result": "dodged", "perfect": true}
		return {"result": "dodged"}
	if hurt_iframe > 0.0:
		return {"result": "ignored"}
	if state == "block" and blockable:
		var to_hit := from_pos - global_position
		to_hit.y = 0.0
		var fwd := _dir_from_yaw(facing_yaw)
		if to_hit.length() < 0.01 or fwd.angle_to(to_hit.normalized()) <= block_facing_half:
			if guard_iframe > 0.0:
				return {"result": "blocked", "damage": 0.0}
			var bdmg := damage * block_damage_mult
			hp = maxf(0.0, hp - bdmg)
			guard_iframe = float(block_params.get("guard_iframe_sec", 0.2))
			if audio:
				audio.play("hit_2", 0.05)
			if hp <= 0.0:
				dead = true
				state = "dead"
				knock_vel = Vector3.ZERO
				combo_step = 0
				atk_phase = ""
				skill_idx = -1
				skill_phase = ""
				return {"result": "blocked", "damage": bdmg, "dead": true}
			return {"result": "blocked", "damage": bdmg}
	var dmg := damage
	hp = maxf(0.0, hp - dmg)
	if hp <= 0.0:
		dead = true
		state = "dead"
		knock_vel = Vector3.ZERO
		combo_step = 0
		atk_phase = ""
		skill_idx = -1
		skill_phase = ""
		if audio:
			audio.play("hit_3", 0.1)
		return {"result": "hit", "damage": dmg, "dead": true}
	state = "hurt"
	hurt_t = 0.35
	hurt_iframe = HURT_IFRAME
	_hurt_flash = 0.12
	combo_step = 0
	atk_phase = ""
	skill_idx = -1
	skill_phase = ""
	var away: Vector3 = global_position - from_pos
	away.y = 0.0
	if away.length() < 0.01:
		away = -_dir_from_yaw(facing_yaw)
	knock_vel = away.normalized() * knock_speed
	if audio:
		audio.play("hit_1", 0.12)
	return {"result": "hit", "damage": dmg}


# ---------------------------------------------------------------- 主循环

func _physics_process(delta: float) -> void:
	_time += delta
	if dead:
		return
	dodge_cd = maxf(0.0, dodge_cd - delta)
	hurt_iframe = maxf(0.0, hurt_iframe - delta)
	guard_iframe = maxf(0.0, guard_iframe - delta)
	burst_invuln = maxf(0.0, burst_invuln - delta)
	combo_grace = maxf(0.0, combo_grace - delta)
	for i in 3:
		skill_cd[i] = maxf(0.0, skill_cd[i] - delta)
	_tick_flame(delta)
	# 出招过程中按下的键一直保留到可接续的时刻；其它状态（受击、闪避）下才会过期。
	if buffered_action != "" and state != "attack" and state != "skill":
		buffer_t -= delta
		if buffer_t <= 0.0:
			buffered_action = ""
	if lock_active and not (is_instance_valid(lock_target) and lock_target.is_targetable()):
		release_lock()
	if combo_grace <= 0.0 and state != "attack":
		combo_step = 0
	# 斗气自然回复
	if state != "hurt":
		douqi = minf(douqi_max, douqi + douqi_regen * delta)
	_hurt_flash = maxf(0.0, _hurt_flash - delta)

	var move_dir := _get_move_dir_world()
	match state:
		"idle":
			_tick_idle(delta, move_dir)
		"attack":
			_tick_attack(delta)
		"skill":
			_tick_skill(delta)
		"dodge":
			_tick_dodge(delta)
		"hurt":
			_tick_hurt(delta, move_dir)
		"block":
			_tick_block(delta, move_dir)
	if not on_ground:
		vel_y -= jump_gravity * delta
		global_position.y += vel_y * delta
		if global_position.y <= 0.0:
			global_position.y = 0.0
			vel_y = 0.0
			on_ground = true
	_clamp_to_arena()
	_update_pose(delta)
	_update_materials()


func _tick_idle(delta: float, move_dir: Vector3) -> void:
	if buffered_action != "":
		var a := buffered_action
		buffered_action = ""
		if _execute_action(a):
			return
	if move_dir.length() > 0.01:
		global_position += move_dir * current_move_speed() * delta
		if lock_active and is_instance_valid(lock_target) and lock_target.is_targetable():
			_face_dir(_lock_dir())
		else:
			var target_yaw := atan2(-move_dir.x, -move_dir.z)
			facing_yaw = lerp_angle(facing_yaw, target_yaw, 1.0 - exp(-16.0 * delta))
			rotation.y = facing_yaw
	else:
		if lock_active and is_instance_valid(lock_target) and lock_target.is_targetable():
			var d := _lock_dir()
			if d.length() > 0.01:
				var target_yaw2 := atan2(-d.x, -d.z)
				facing_yaw = lerp_angle(facing_yaw, target_yaw2, 1.0 - exp(-12.0 * delta))
				rotation.y = facing_yaw


func _tick_dodge(delta: float) -> void:
	var d_params: Dictionary = p_params.get("dodge", {})
	var dist := float(d_params.get("distance_m", 4.5))
	var dur := float(d_params.get("duration_sec", 0.28))
	dodge_elapsed += delta
	dodge_iframe_left = maxf(0.0, dodge_iframe_left - delta)
	global_position += dodge_dir * (dist / dur) * delta
	dodge_t -= delta
	_afterimage_t -= delta
	if _afterimage_t <= 0.0:
		_afterimage_t = 0.045
		_spawn_afterimage()
	if dodge_t <= 0.0:
		state = "idle"
		dodge_iframe_left = 0.0


func _tick_hurt(delta: float, move_dir: Vector3) -> void:
	hurt_t -= delta
	global_position += knock_vel * delta
	knock_vel = knock_vel.lerp(Vector3.ZERO, 1.0 - exp(-12.0 * delta))
	if move_dir.length() > 0.01:
		global_position += move_dir * current_move_speed() * 0.5 * delta
	if hurt_t <= 0.0:
		state = "idle"


func _tick_block(delta: float, move_dir: Vector3) -> void:
	if not Input.is_action_pressed("block"):
		state = "idle"
		return
	if buffered_action != "":
		var a := buffered_action
		buffered_action = ""
		if _execute_action(a):
			return
	_face_aim()
	if move_dir.length() > 0.01:
		global_position += move_dir * current_move_speed() * delta


func _clamp_to_arena() -> void:
	var p := global_position
	var keep_y := p.y
	p.y = 0.0
	if level_clamp.is_valid():
		p = level_clamp.call(p)
		global_position = Vector3(p.x, keep_y, p.z)
		_push_out_of_target()
		return
	var flat := Vector2(p.x, p.z)
	if flat.length() > ARENA_RADIUS:
		flat = flat.normalized() * ARENA_RADIUS
		p.x = flat.x
		p.z = flat.y
	global_position = Vector3(p.x, keep_y, p.z)
	_push_out_of_target()


func _push_out_of_target() -> void:
	var p := global_position
	# 与木桩的软碰撞
	if is_instance_valid(dummy) and dummy.is_targetable() and not bool(dummy.get("block_push")):
		var dp: Vector3 = dummy.global_position
		var to := Vector2(p.x - dp.x, p.z - dp.z)
		var min_d := _target_radius() + float(p_params.get("radius_m", 0.4))
		if to.length() < min_d and to.length() > 0.001:
			to = to.normalized() * min_d
			p.x = dp.x + to.x
			p.z = dp.z + to.y
	global_position = p


func _update_materials() -> void:
	var accent := _accent()
	if _hurt_flash > 0.0:
		_mat_body.emission = Color(1, 0.35, 0.3) * clampf(_hurt_flash / 0.12, 0.0, 1.0)
	elif flame_active:
		_mat_body.emission = COLOR_FLAME * (0.32 + 0.12 * sin(_time * 7.0))
	else:
		_mat_body.emission = Color(0, 0, 0)
	var glow := 1.0
	if state == "skill" and skill_phase == "windup" and skill_idx >= 0 and skill_idx < 3:
		# 斗技前摇蓄力光：越接近出手越亮
		var windup := float(skill_cfg[skill_idx].get("windup_sec", 0.3))
		glow = 1.0 + 3.5 * clampf(skill_t / maxf(windup, 0.001), 0.0, 1.0)
	var charge_col := COLOR_FLAME if (state == "skill" and skill_flame) else accent
	_mat_ruler.emission = charge_col * (0.55 if flame_active else 0.2) * glow
	_mat_stripe.albedo_color = charge_col
	_mat_stripe.emission = charge_col * 0.6 * glow
	_mat_ring.albedo_color = Color(accent.r, accent.g, accent.b, 0.55)


func _update_pose(delta: float) -> void:
	# 玄重尺姿态：根据状态给目标 yaw/pitch，并平滑跟随
	var target_yaw := 0.35
	var target_pitch := -0.18
	var lean := 0.0
	var snap := 14.0
	if state == "attack":
		snap = 24.0
		var total: float = atk_windup + atk_active + atk_recovery
		var progress := 0.0
		if atk_phase == "windup":
			progress = atk_t / total
		elif atk_phase == "active":
			progress = (atk_windup + atk_t) / total
		else:
			progress = (atk_windup + atk_active + atk_t) / total
		progress = clampf(progress, 0.0, 1.0)
		if combo_step == 1:
			# 横扫：从右侧外展 -> 向左扫
			var swing := smoothstep(0.42, 0.62, progress)
			target_yaw = lerpf(-1.55, 1.45, swing)
			target_pitch = lerpf(-1.35, -1.15, swing)
		elif combo_step == 2:
			# 反撩：左下 -> 右上
			var swing2 := smoothstep(0.40, 0.62, progress)
			target_yaw = lerpf(1.45, -1.35, swing2)
			target_pitch = lerpf(-1.75, -0.55, swing2)
		else:
			# 重砸：高举过头 -> 砸下
			var swing3 := smoothstep(0.48, 0.66, progress)
			target_yaw = lerpf(0.25, 0.1, swing3)
			target_pitch = lerpf(-2.85, -0.45, swing3)
		lean = 0.12 * smoothstep(0.4, 0.6, progress)
	elif state == "skill":
		snap = 22.0
		match skill_idx:
			0:
				if skill_phase == "windup":
					target_yaw = 1.0
					target_pitch = -0.4
				elif skill_phase == "dash":
					target_yaw = 1.2
					target_pitch = -0.6
					lean = 0.38
				else:
					target_yaw = -0.3
					target_pitch = -1.45
					lean = 0.16
			1:
				if skill_phase == "windup":
					var p := clampf(skill_t / float(skill_cfg[1].get("windup_sec", 0.28)), 0.0, 1.0)
					target_yaw = 0.2
					target_pitch = lerpf(-0.4, -2.9, p)
					lean = -0.08 * p
				else:
					target_yaw = 0.1
					target_pitch = -0.35
					lean = 0.3
			2:
				if skill_phase == "windup":
					target_yaw = 0.7
					target_pitch = -2.9
					lean = -0.1
				else:
					target_yaw = -1.3
					target_pitch = -0.5
					lean = 0.2
			BURST:
				target_yaw = 0.0
				target_pitch = -3.0
				lean = -0.12
	elif state == "dodge":
		lean = -0.5
		target_yaw = 0.9
		target_pitch = -0.5
	elif state == "hurt":
		lean = -0.28
	elif _get_move_input().length() > 0.01:
		# 跑动时轻微摆尺
		target_yaw = 0.5 + sin(_time * 9.0) * 0.12
		target_pitch = -0.32
		lean = 0.10
	var k := 1.0 - exp(-snap * delta)
	_ruler_yaw = lerp_angle(_ruler_yaw, target_yaw, k)
	_ruler_pitch = lerpf(_ruler_pitch, target_pitch, k)
	_ruler_pivot.rotation = Vector3(_ruler_pitch, _ruler_yaw, 0.0)
	_body_tilt = lerpf(_body_tilt, lean, 1.0 - exp(-14.0 * delta))
	_visual.rotation.x = _body_tilt


func get_hud_state() -> Dictionary:
	var phase_text := ""
	if burst_invuln > 0.0:
		phase_text = "青莲焚身 · 霸体无敌"
	elif state == "dodge" and dodge_iframe_left > 0.0:
		phase_text = "爆步 · 无敌"
	elif state == "block":
		phase_text = "格挡"
	elif not on_ground:
		phase_text = "跃起"
	elif state == "hurt":
		phase_text = "受击"
	var skills: Array = []
	for i in 3:
		var cfg: Dictionary = skill_cfg[i]
		skills.append({
			"name": _skill_name(i, flame_active),
			"cost": float(cfg.get("douqi_cost", 0.0)),
			"cd": skill_cd[i],
			"cd_max": float(cfg.get("cooldown_sec", 1.0)),
			"affordable": douqi >= float(cfg.get("douqi_cost", 0.0)),
		})
	return {
		"hp": hp,
		"hp_max": max_hp,
		"douqi": douqi,
		"douqi_max": douqi_max,
		"flame": flame,
		"flame_max": flame_max,
		"flame_unlocked": flame_unlocked,
		"flame_active": flame_active,
		"flame_time_left": flame_time_left,
		"skills": skills,
		"action": state,
		"phase_text": phase_text,
	}
