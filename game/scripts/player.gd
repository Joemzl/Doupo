extends Node3D
## 萧炎 · 手感切片：移动、越肩朝向、玄重尺三段普攻、爆步闪避、受击。
## 所有数值来自 data/combat_params.json。

const ARENA_RADIUS := 13.1
const DUMMY_RADIUS := 0.55
const HURT_IFRAME := 0.5
const KNOCKBACK_SPEED := 9.0
## 普攻输入缓冲时长：提前按下的左键在这段时间内有效，过期作废，避免很早以前的点击突然出招。
const ATTACK_BUFFER_SEC := 0.4

var params: Dictionary
var p_params: Dictionary
var combo_table: Array = []
var cam_rig: Node3D
var dummy: Node3D
var audio: Node
var fx_parent: Node3D
var on_player_hit: Callable  # func(info: Dictionary)

var max_hp := 100.0
var hp := 100.0
var atk := 25.0
var move_speed := 6.0
var douqi_max := 100.0
var douqi := 50.0
var douqi_regen := 3.0
var flame_max := 100.0
var flame := 0.0
var flame_unlocked := false

var state := "idle" # idle, attack, dodge, hurt
var facing_yaw := 0.0
var lock_active := false
var lock_target: Node3D

# 攻击
var combo_step := 0          # 0 表示没有进行中的连段
var atk_windup := 0.0
var atk_active := 0.0
var atk_recovery := 0.0
var atk_t := 0.0
var atk_phase := ""          # windup / active / recovery
var atk_did_hit := false
var buffered_attack := false
var buffer_t := 0.0
## 后摇进行到这个比例后，缓冲的下一段普攻才能打断剩余后摇（来自 combat_params.json）。
var chain_recovery_ratio := 0.5
var combo_grace := 0.0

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

var _visual: Node3D
var _capsule_mesh: CapsuleMesh
var _mat_body: StandardMaterial3D
var _mat_ruler: StandardMaterial3D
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
	combo_table = params.get("skills", {}).get("basic_combo", [])
	max_hp = float(p_params.get("max_hp", 100.0))
	hp = max_hp
	atk = float(p_params.get("base_atk", 25.0))
	move_speed = float(p_params.get("move_speed", 6.0))
	douqi_max = float(p_params.get("douqi_max", 100.0))
	douqi = float(p_params.get("douqi_init_after_altar", 50.0))
	douqi_regen = float(p_params.get("douqi_regen_per_sec", 3.0))
	flame_max = float(p_params.get("flame_max", 100.0))
	flame = 0.0
	chain_recovery_ratio = float(p_params.get("combo_chain_recovery_ratio", 0.5))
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
	_mat_ruler.emission = Color(0.55, 0.28, 0.05) * 0.35
	var ruler := MeshInstance3D.new()
	var ruler_mesh := BoxMesh.new()
	ruler_mesh.size = Vector3(0.24, 1.55, 0.075)
	ruler.mesh = ruler_mesh
	ruler.position = Vector3(0, -0.72, 0)
	ruler.material_override = _mat_ruler
	_ruler_pivot.add_child(ruler)
	# 尺身金色纹路
	var stripe := MeshInstance3D.new()
	var stripe_mesh := BoxMesh.new()
	stripe_mesh.size = Vector3(0.06, 1.3, 0.085)
	stripe.mesh = stripe_mesh
	stripe.position = Vector3(0, -0.72, 0)
	var stripe_mat := StandardMaterial3D.new()
	stripe_mat.albedo_color = Color(1.0, 0.65, 0.22)
	stripe_mat.emission_enabled = true
	stripe_mat.emission = Color(0.6, 0.3, 0.06)
	stripe.material_override = stripe_mat
	_ruler_pivot.add_child(stripe)
	_ruler_pivot.rotation = Vector3(-0.18, 0.35, 0.25)
	_ruler_pitch = -0.18
	_ruler_yaw = 0.35

	# 脚下朝向指示环（闪避/锁定可读性）
	var ring := MeshInstance3D.new()
	var ring_mesh := TorusMesh.new()
	ring_mesh.inner_radius = 0.52
	ring_mesh.outer_radius = 0.58
	ring_mesh.rings = 24
	ring_mesh.ring_segments = 6
	ring.mesh = ring_mesh
	ring.position = Vector3(0, 0.03, 0)
	var ring_mat := StandardMaterial3D.new()
	ring_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ring_mat.albedo_color = Color(1.0, 0.6, 0.2, 0.55)
	ring_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ring.material_override = ring_mat
	ring.name = "FeetRing"
	_visual.add_child(ring)


func reset(pos: Vector3, yaw_deg: float) -> void:
	global_position = pos
	facing_yaw = deg_to_rad(yaw_deg)
	rotation.y = facing_yaw
	hp = max_hp
	douqi = float(p_params.get("douqi_init_after_altar", 50.0))
	flame = 0.0
	state = "idle"
	combo_step = 0
	atk_phase = ""
	atk_windup = 0.0
	atk_active = 0.0
	atk_recovery = 0.0
	buffered_attack = false
	buffer_t = 0.0
	combo_grace = 0.0
	dodge_cd = 0.0
	dodge_t = 0.0
	hurt_t = 0.0
	hurt_iframe = 0.0
	knock_vel = Vector3.ZERO
	lock_active = false
	lock_target = null
	_apply_material_state()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("attack"):
		if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED and event is InputEventMouseButton:
			# 鼠标被 Esc 释放后，点击窗口只重新捕获鼠标，不出招。
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
			return
		queue_attack()
	elif event.is_action_pressed("dodge"):
		_try_dodge()
	elif event.is_action_pressed("lock_on"):
		toggle_lock()


func queue_attack() -> void:
	buffered_attack = true
	buffer_t = ATTACK_BUFFER_SEC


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


func is_invulnerable() -> bool:
	return dodge_iframe_left > 0.0 or hurt_iframe > 0.0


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


func _try_dodge() -> void:
	if state == "dodge" or dodge_cd > 0.0:
		return
	if state == "hurt":
		return
	if state == "attack" and atk_phase != "recovery":
		return
	# 闪避方向：WASD 相对镜头；无输入则朝角色当前朝向
	var dir := _get_move_dir_world()
	if dir.length() < 0.01:
		dir = _dir_from_yaw(facing_yaw)
	dodge_dir = dir
	state = "dodge"
	combo_step = 0
	atk_phase = ""
	buffered_attack = false
	var d_params: Dictionary = p_params.get("dodge", {})
	dodge_t = float(d_params.get("duration_sec", 0.28))
	dodge_cd = float(d_params.get("cooldown_sec", 0.8))
	dodge_iframe_left = float(d_params.get("iframe_sec", 0.25))
	_afterimage_t = 0.0
	_face_dir(dir)
	if audio:
		audio.play("dodge")
	_spawn_afterimage()


func _spawn_afterimage() -> void:
	_make_afterimage()


func _make_afterimage() -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var cap := CapsuleMesh.new()
	cap.radius = float(p_params.get("radius_m", 0.4))
	cap.height = float(p_params.get("height_m", 1.8))
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.albedo_color = Color(1.0, 0.62, 0.25, 0.45)
	cap.material = mat
	mi.mesh = cap
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fx_parent.add_child(mi)
	mi.position = global_position + Vector3(0, 0.9, 0)
	mi.rotation.y = facing_yaw
	var tw := mi.create_tween()
	tw.tween_property(mat, "albedo_color:a", 0.0, 0.28)
	tw.tween_callback(mi.queue_free)
	return mi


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
	buffered_attack = false
	combo_grace = 0.0
	_step_lunge_done = false
	var lock_dir := _lock_dir()
	if lock_dir.length() > 0.01:
		_face_dir(lock_dir)
	else:
		_face_dir(cam_rig.get_flat_forward())
	if audio:
		audio.play("swing_%d" % step)


func _do_hit_check(step: int) -> void:
	if atk_did_hit:
		return
	if not is_instance_valid(dummy) or not dummy.is_targetable():
		atk_did_hit = true
		return
	var c: Dictionary = combo_table[step - 1]
	var rng := float(c.get("range_m", 2.8))
	var arc := deg_to_rad(float(c.get("arc_deg", 110.0)))
	var to: Vector3 = dummy.global_position - global_position
	to.y = 0.0
	var dist := to.length()
	if dist > rng + DUMMY_RADIUS:
		return
	if dist > 0.25:
		var fwd := _dir_from_yaw(facing_yaw)
		var ang := fwd.angle_to(to.normalized())
		if ang > arc * 0.5:
			return
	atk_did_hit = true
	var info := {
		"step": step,
		"damage": atk * float(c.get("atk_mult", 1.0)),
		"stagger": float(c.get("stagger", 0.0)),
		"hitstop": float(c.get("hitstop_sec", 0.04)),
		"douqi_gain": float(c.get("douqi_gain", 0.0)),
		"flame_gain": float(c.get("flame_gain", 0.0)),
		"heavy": step == 3,
	}
	if on_player_hit.is_valid():
		on_player_hit.call(info)


func take_hit(damage: float, from_pos: Vector3) -> Dictionary:
	if state == "dodge" and dodge_iframe_left > 0.0:
		return {"result": "dodged"}
	if hurt_iframe > 0.0:
		return {"result": "ignored"}
	var dmg := damage
	hp = maxf(0.0, hp - dmg)
	state = "hurt"
	hurt_t = 0.35
	hurt_iframe = HURT_IFRAME
	_hurt_flash = 0.12
	combo_step = 0
	atk_phase = ""
	buffered_attack = false
	var away: Vector3 = global_position - from_pos
	away.y = 0.0
	if away.length() < 0.01:
		away = -_dir_from_yaw(facing_yaw)
	knock_vel = away.normalized() * KNOCKBACK_SPEED
	if audio:
		audio.play("hit_1", 0.12)
	return {"result": "hit", "damage": dmg}


func _physics_process(delta: float) -> void:
	_time += delta
	dodge_cd = maxf(0.0, dodge_cd - delta)
	hurt_iframe = maxf(0.0, hurt_iframe - delta)
	combo_grace = maxf(0.0, combo_grace - delta)
	# 出招过程中按下的左键一直保留到可续接的时刻；其它状态（受击、闪避）下才会过期。
	if buffered_attack and state != "attack":
		buffer_t -= delta
		if buffer_t <= 0.0:
			buffered_attack = false
	if lock_active and not (is_instance_valid(lock_target) and lock_target.is_targetable()):
		release_lock()
	if combo_grace <= 0.0 and state != "attack":
		combo_step = 0
	# 斗气自然回复
	if state != "hurt":
		douqi = minf(douqi_max, douqi + douqi_regen * delta)
	# 闪白衰减
	if _hurt_flash > 0.0:
		_hurt_flash -= delta
		_mat_body.emission = Color(1, 0.35, 0.3) * clampf(_hurt_flash / 0.12, 0.0, 1.0)

	var move_dir := _get_move_dir_world()
	match state:
		"idle":
			_tick_idle(delta, move_dir)
		"attack":
			_tick_attack(delta)
		"dodge":
			_tick_dodge(delta)
		"hurt":
			_tick_hurt(delta, move_dir)
	_clamp_to_arena()
	_update_pose(delta)


func _tick_idle(delta: float, move_dir: Vector3) -> void:
	if buffered_attack:
		buffered_attack = false
		var next_step := 1
		if combo_grace > 0.0 and combo_step > 0:
			next_step = combo_step % 3 + 1
		_start_attack(next_step)
		return
	if move_dir.length() > 0.01:
		global_position += move_dir * move_speed * delta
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
			var col := Color(1.0, 0.60, 0.19)
			var radius := float(c.get("range_m", 2.8)) + 0.25
			_make_slash(radius, float(c.get("arc_deg", 110.0)), col, combo_step == 2)
			_do_hit_check(combo_step)
	if atk_phase == "active":
		if atk_t >= atk_active:
			atk_t -= atk_active
			atk_phase = "recovery"
	if atk_phase == "recovery":
		# 后摇可被闪避取消；也允许低级移动（40% 移速）
		var mv := _get_move_dir_world()
		if mv.length() > 0.01:
			global_position += mv * move_speed * 0.35 * delta
		if buffered_attack and atk_t >= atk_recovery * chain_recovery_ratio:
			buffered_attack = false
			_start_attack(combo_step % 3 + 1)
			return
		if atk_t >= atk_recovery:
			state = "idle"
			atk_phase = ""
			combo_grace = 0.55
			atk_t = 0.0


func _make_slash(radius: float, arc_deg: float, color: Color, reverse: bool) -> MeshInstance3D:
	var mesh := ImmediateMesh.new()
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.vertex_color_use_as_albedo = true
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.albedo_color = color
	var segs := 26
	var half := deg_to_rad(arc_deg) * 0.5
	var inner := radius * 0.3
	var base_angle := atan2(-_dir_from_yaw(facing_yaw).x, -_dir_from_yaw(facing_yaw).z)
	# 让光弧中心对齐角色朝向：角色前向 (-sin(yaw), -cos(yaw))，即 atan2(-sin, -cos) = yaw + PI
	base_angle = facing_yaw + PI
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
	return mi


func _tick_dodge(delta: float) -> void:
	var d_params: Dictionary = p_params.get("dodge", {})
	var dist := float(d_params.get("distance_m", 4.5))
	var dur := float(d_params.get("duration_sec", 0.28))
	dodge_iframe_left = maxf(0.0, dodge_iframe_left - delta)
	var speed := dist / dur
	global_position += dodge_dir * speed * delta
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
		global_position += move_dir * move_speed * 0.5 * delta
	if hurt_t <= 0.0:
		state = "idle"


func _clamp_to_arena() -> void:
	var p := global_position
	p.y = 0.0
	var flat := Vector2(p.x, p.z)
	if flat.length() > ARENA_RADIUS:
		flat = flat.normalized() * ARENA_RADIUS
		p.x = flat.x
		p.z = flat.y
	# 与木桩的软碰撞
	if is_instance_valid(dummy) and dummy.is_targetable():
		var dp: Vector3 = dummy.global_position
		var to := Vector2(p.x - dp.x, p.z - dp.z)
		var min_d := DUMMY_RADIUS + float(p_params.get("radius_m", 0.4))
		if to.length() < min_d and to.length() > 0.001:
			to = to.normalized() * min_d
			p.x = dp.x + to.x
			p.z = dp.z + to.y
	global_position = p


func _apply_material_state() -> void:
	_mat_body.albedo_color = Color(0.23, 0.25, 0.29)
	_mat_body.emission = Color(0, 0, 0)


func _update_pose(delta: float) -> void:
	# 玄重尺姿态：根据状态给目标 yaw/pitch，并平滑跟随
	var target_yaw := 0.35
	var target_pitch := -0.18
	var lean := 0.0
	if state == "attack":
		var total: float = atk_windup + atk_active + atk_recovery
		var progress := 0.0
		if atk_phase == "windup":
			progress = (atk_t / maxf(atk_windup, 0.001)) * (atk_windup / total)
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
	var k := 1.0 - exp(-(24.0 if state == "attack" else 14.0) * delta)
	_ruler_yaw = lerp_angle(_ruler_yaw, target_yaw, k)
	_ruler_pitch = lerpf(_ruler_pitch, target_pitch, k)
	_ruler_pivot.rotation = Vector3(_ruler_pitch, _ruler_yaw, 0.0)
	_body_tilt = lerpf(_body_tilt, lean, 1.0 - exp(-14.0 * delta))
	_visual.rotation.x = _body_tilt


func get_hud_state() -> Dictionary:
	var phase_text := ""
	if state == "dodge" and dodge_iframe_left > 0.0:
		phase_text = "爆步 · 无敌"
	elif state == "hurt":
		phase_text = "受击"
	return {
		"hp": hp,
		"hp_max": max_hp,
		"douqi": douqi,
		"douqi_max": douqi_max,
		"flame": flame,
		"flame_max": flame_max,
		"flame_unlocked": flame_unlocked,
		"action": state,
		"phase_text": phase_text,
	}
