extends Node3D
## 第三人称越肩镜头：弹簧臂 + 鼠标环绕 + Boss 锁定 + 三档衰减震屏。

const PITCH_MIN := deg_to_rad(-62.0)
const PITCH_MAX := deg_to_rad(14.0)
const MOUSE_SENS := 0.0026

var target: Node3D
var lock_target: Node3D
var locked := false
var yaw := 0.0
var pitch := deg_to_rad(-14.0)
var arm: SpringArm3D
var cam: Camera3D

var _free_dist := 4.8
var _lock_dist := 5.8
var _trauma := 0.0
var _shake_time := 0.0
var _cur_dist := 4.8
var _lock_offset := 0.0
var _lock_pitch_off := 0.0
var _focus_override_active := false
var _focus_override_until := 0.0
var _smooth_pos := Vector3.ZERO


func setup(p_target: Node3D, p: Dictionary) -> void:
	target = p_target
	arm = SpringArm3D.new()
	arm.spring_length = _free_dist
	arm.margin = 0.15
	arm.position = Vector3(0.45, 1.7, 0.0)
	var shape := SphereShape3D.new()
	shape.radius = 0.25
	arm.shape = shape
	add_child(arm)
	cam = Camera3D.new()
	cam.fov = float(p.get("cam_fov", 68.0))
	cam.near = 0.08
	cam.current = true
	arm.add_child(cam)
	_smooth_pos = target.global_position
	pitch = deg_to_rad(-14.0)
	yaw = 0.0
	_apply_mouse_mode()


func _apply_mouse_mode() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func toggle_mouse_capture() -> void:
	if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	else:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func add_trauma(amount: float) -> void:
	_trauma = minf(1.0, _trauma + amount)


func snap_behind(player_pos: Vector3, facing_yaw: float) -> void:
	# 角色朝向与镜头朝向使用同一约定（-Z 为 0），直接对齐即可让镜头从背后看向角色前方。
	yaw = facing_yaw
	pitch = deg_to_rad(-14.0)
	_smooth_pos = player_pos
	_lock_offset = 0.0
	_lock_pitch_off = 0.0
	global_position = player_pos
	rotation = Vector3(0.0, yaw, 0.0)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		if locked:
			_lock_offset = clampf(_lock_offset - event.relative.x * MOUSE_SENS * 0.45, deg_to_rad(-35.0), deg_to_rad(35.0))
			_lock_pitch_off = clampf(_lock_pitch_off - event.relative.y * MOUSE_SENS * 0.35, deg_to_rad(-18.0), deg_to_rad(18.0))
		else:
			yaw -= event.relative.x * MOUSE_SENS
			pitch = clampf(pitch - event.relative.y * MOUSE_SENS, PITCH_MIN, PITCH_MAX)


func _process(delta: float) -> void:
	if target == null:
		return
	# 相机使用真实时间，避免顿帧/慢放让镜头卡死。
	var real_dt := delta / maxf(Engine.time_scale, 0.001)
	real_dt = clampf(real_dt, 0.0, 0.05)
	# 镜头跟随也用真实时间
	var follow := 1.0 - exp(-14.0 * real_dt)
	_smooth_pos = _smooth_pos.lerp(target.global_position, follow)
	global_position = _smooth_pos

	var want_dist := _lock_dist if locked else _free_dist
	_cur_dist = lerpf(_cur_dist, want_dist, 1.0 - exp(-6.0 * real_dt))
	arm.spring_length = _cur_dist

	if locked and is_instance_valid(lock_target) and lock_target.is_inside_tree():
		var tp := lock_target.global_position + Vector3(0.0, 1.6, 0.0)
		var to := tp - (_smooth_pos + Vector3(0.0, 1.7, 0.0))
		if to.length() > 0.05:
			var flat := Vector2(to.x, to.z)
			# 镜头看向 -Z，故期望 yaw = atan2(-x, -z)
			var want_yaw := atan2(-flat.x, -flat.y) + _lock_offset
			yaw = lerp_angle(yaw, want_yaw, 1.0 - exp(-8.0 * real_dt))
			var horiz := flat.length()
			var want_pitch := clampf(atan2(to.y, horiz), PITCH_MIN, PITCH_MAX) + _lock_pitch_off
			pitch = lerpf(pitch, want_pitch, 1.0 - exp(-6.0 * real_dt))
	else:
		_lock_offset = lerpf(_lock_offset, 0.0, 1.0 - exp(-6.0 * real_dt))
		_lock_pitch_off = lerpf(_lock_pitch_off, 0.0, 1.0 - exp(-6.0 * real_dt))
	# 鼠标未捕获时用方向键微调也可，但保持简单：仅使用 yaw/pitch
	rotation = Vector3(0.0, yaw, 0.0)
	arm.rotation = Vector3(pitch, 0.0, 0.0)

	# 震屏
	_trauma = maxf(0.0, _trauma - 1.7 * real_dt)
	_shake_time += real_dt * 32.0
	var shake := _trauma * _trauma
	var amp := 0.30 * shake
	cam.h_offset = sin(_shake_time * 1.7) * amp
	cam.v_offset = cos(_shake_time * 2.3) * amp * 0.8
	cam.rotation.z = sin(_shake_time * 2.9) * 0.022 * shake


func get_flat_forward() -> Vector3:
	# 镜头前向在地面的投影
	var f := -global_transform.basis.z
	f.y = 0.0
	return f.normalized() if f.length() > 0.001 else Vector3.FORWARD


func get_flat_right() -> Vector3:
	var r := global_transform.basis.x
	r.y = 0.0
	return r.normalized()
