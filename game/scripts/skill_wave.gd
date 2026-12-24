extends Node3D
## 焰分噬浪尺的尺芒：沿直线飞行、穿透，对木桩只命中一次。
## 青莲噬浪尺额外在飞过的路径上留下灼烧带，目标站在带内时按固定间隔受伤并叠灼烧。
## 节点本身固定在发射点，尺芒和火带作为子节点沿本地 -Z 方向延伸。

var dir := Vector3.FORWARD
var speed := 26.0
var max_range := 12.0
var width := 3.5
var color := Color(1.0, 0.6, 0.19)
var target: Node3D
var target_radius := 0.55
var hit_info: Dictionary = {}
var on_hit: Callable
var trail_enabled := false
var trail_duration := 3.0
var trail_tick := 0.75
var trail_info: Dictionary = {}

var _traveled := 0.0
var _hit_done := false
var _wave_done := false
var _age := 0.0
var _trail_ticks_done := 0
var _trail_ticks_max := 0
var _wave_mi: MeshInstance3D
var _wave_mat: StandardMaterial3D
var _trail_mi: MeshInstance3D
var _trail_mat: StandardMaterial3D
var _fade := 1.0


## 在加入场景树之后调用。origin 为世界坐标（父节点 Fx 位于世界原点）。
func launch(origin: Vector3, p_dir: Vector3) -> void:
	dir = Vector3(p_dir.x, 0.0, p_dir.z).normalized()
	position = Vector3(origin.x, 0.0, origin.z)
	rotation.y = atan2(-dir.x, -dir.z)
	_trail_ticks_max = int(round(trail_duration / trail_tick)) if trail_enabled else 0
	_build_wave()
	if trail_enabled:
		_build_trail()


func _build_wave() -> void:
	# 一道向前弓起的竖直光墙，底部亮、顶部淡
	var mesh := ImmediateMesh.new()
	var segs := 20
	var bow := width * 0.22
	mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i in segs + 1:
		var t := float(i) / segs
		var x := lerpf(-width * 0.5, width * 0.5, t)
		var k := 2.0 * t - 1.0
		var z := -bow * (1.0 - k * k)
		var edge := pow(sin(t * PI), 0.5)
		mesh.surface_set_color(Color(color.r, color.g, color.b, 0.95 * edge))
		mesh.surface_add_vertex(Vector3(x, 0.08, z))
		mesh.surface_set_color(Color(color.r, color.g, color.b, 0.0))
		mesh.surface_add_vertex(Vector3(x * 0.9, 2.1, z + 0.35))
	mesh.surface_end()
	_wave_mat = _additive_mat()
	_wave_mi = MeshInstance3D.new()
	_wave_mi.mesh = mesh
	_wave_mi.material_override = _wave_mat
	_wave_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_wave_mi)


func _build_trail() -> void:
	var plane := PlaneMesh.new()
	plane.size = Vector2(width, 1.0)
	_trail_mat = StandardMaterial3D.new()
	_trail_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_trail_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	# 普通透明混合：叠加混合在浅色地面上会发白，镜头贴近时盖住半个屏幕
	_trail_mat.albedo_color = Color(color.r * 0.8, color.g * 0.8, color.b * 0.8, 0.3)
	_trail_mi = MeshInstance3D.new()
	_trail_mi.mesh = plane
	_trail_mi.material_override = _trail_mat
	_trail_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_trail_mi.position = Vector3(0, 0.03, 0)
	_trail_mi.scale = Vector3(1, 1, 0.001)
	add_child(_trail_mi)


func _additive_mat() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.vertex_color_use_as_albedo = true
	return m


## 目标相对发射点在路径方向上的投影距离与横向偏移。
func _target_along_lateral() -> Vector2:
	var rel: Vector3 = target.global_position - global_position
	rel.y = 0.0
	var along := rel.dot(dir)
	var lateral := (rel - dir * along).length()
	return Vector2(along, lateral)


func _target_valid() -> bool:
	return is_instance_valid(target) and target.is_inside_tree() and target.is_targetable()


func _physics_process(delta: float) -> void:
	_age += delta
	if not _wave_done:
		_traveled = minf(max_range, _traveled + speed * delta)
		_wave_mi.position.z = -_traveled
		if not _hit_done and _target_valid():
			var al := _target_along_lateral()
			if al.x >= -target_radius and al.x <= _traveled + target_radius and al.y <= width * 0.5 + target_radius:
				_hit_done = true
				if on_hit.is_valid():
					on_hit.call(hit_info.duplicate())
		if _traveled >= max_range:
			_wave_done = true
	else:
		_fade = maxf(0.0, _fade - delta / 0.12)
		_wave_mi.transparency = 1.0 - _fade

	if trail_enabled:
		var length := _traveled
		_trail_mi.scale.z = maxf(0.001, length)
		_trail_mi.position.z = -length * 0.5
		var flicker := 0.26 + 0.06 * sin(_age * 23.0) + 0.03 * sin(_age * 41.0)
		var life_left := trail_duration - _age
		var alpha := flicker * clampf(life_left / 0.35, 0.0, 1.0)
		_trail_mat.albedo_color.a = alpha
		# 每 trail_tick 秒检测一次木桩是否站在火带里
		while _trail_ticks_done < _trail_ticks_max and _age >= trail_tick * (_trail_ticks_done + 1):
			_trail_ticks_done += 1
			if _target_valid():
				var al2 := _target_along_lateral()
				if al2.x >= -target_radius and al2.x <= length + target_radius and al2.y <= width * 0.5 + target_radius:
					if on_hit.is_valid():
						on_hit.call(trail_info.duplicate())
		if _age >= trail_duration and _wave_done:
			queue_free()
	elif _wave_done and _fade <= 0.0:
		queue_free()
