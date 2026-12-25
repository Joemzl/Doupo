extends Node3D
## Boss 地面红区预警：半透明红色底 + 外框 + 随前摇进度从中心/起点扩散的填充色，填满瞬间触发伤害判定。
## 支持三种形状：circle（半径）、sector（半径 + 扇形角，朝本地 -Z）、rect（宽 × 长，从原点沿本地 -Z 延伸）。

const COLOR_BASE := Color(1.0, 0.18, 0.18, 0.26)
const COLOR_FILL := Color(1.0, 0.25, 0.22, 0.58)
const COLOR_EDGE := Color(1.0, 0.32, 0.28, 0.95)

var shape := "circle"
var radius := 3.0
var half_arc := PI * 0.5
var length := 4.0
var width := 3.0

## circle 专用：为 true 时填充从满圈向中心缩小（陨石落点预警），而不是从中心向外扩散。
var shrink := false
var _fill: Node3D
var _fill_mesh: MeshInstance3D
var _circle_fill_mat: StandardMaterial3D
var _circle_base_mat: StandardMaterial3D
var _fill_mat: StandardMaterial3D
var _edge_mat: StandardMaterial3D
var _done := false


func setup_circle(r: float, p_shrink: bool = false) -> void:
	shape = "circle"
	radius = r
	shrink = p_shrink
	_build()


func setup_sector(r: float, arc_deg: float) -> void:
	shape = "sector"
	radius = r
	half_arc = deg_to_rad(arc_deg) * 0.5
	_build()


func setup_rect(w: float, l: float) -> void:
	shape = "rect"
	width = w
	length = l
	_build()


func _flat_mat(color: Color, additive: bool = false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	if additive:
		m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.albedo_color = color
	return m


func _build() -> void:
	_edge_mat = _flat_mat(COLOR_EDGE)
	_fill_mat = _flat_mat(COLOR_FILL, true)
	match shape:
		"circle":
			_build_circle()
		"sector":
			_build_sector()
		"rect":
			_build_rect()


func _build_circle() -> void:
	var disc := CylinderMesh.new()
	disc.top_radius = radius
	disc.bottom_radius = radius
	disc.height = 0.02
	disc.radial_segments = 48
	_circle_base_mat = _flat_mat(COLOR_BASE)
	_circle_fill_mat = _flat_mat(COLOR_FILL, true)
	var base := MeshInstance3D.new()
	base.mesh = disc
	base.material_override = _circle_base_mat
	base.position = Vector3(0, 0.02, 0)
	base.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(base)
	var ring := TorusMesh.new()
	ring.inner_radius = radius - 0.08
	ring.outer_radius = radius + 0.04
	ring.rings = 56
	ring.ring_segments = 4
	var edge := MeshInstance3D.new()
	edge.mesh = ring
	edge.material_override = _edge_mat
	edge.position = Vector3(0, 0.04, 0)
	edge.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(edge)
	_fill = Node3D.new()
	add_child(_fill)
	_fill_mesh = MeshInstance3D.new()
	_fill_mesh.mesh = disc
	_fill_mesh.material_override = _circle_fill_mat
	_fill_mesh.position = Vector3(0, 0.035, 0)
	_fill_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_fill.add_child(_fill_mesh)
	_fill.scale = Vector3(1.0 if shrink else 0.001, 1.0, 1.0 if shrink else 0.001)


func _fan_mesh(r: float, half: float, segments: int) -> ImmediateMesh:
	var mesh := ImmediateMesh.new()
	mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in segments:
		var a0 := lerpf(-half, half, float(i) / segments)
		var a1 := lerpf(-half, half, float(i + 1) / segments)
		mesh.surface_add_vertex(Vector3(0, 0, 0))
		mesh.surface_add_vertex(Vector3(sin(a0) * r, 0, -cos(a0) * r))
		mesh.surface_add_vertex(Vector3(sin(a1) * r, 0, -cos(a1) * r))
	mesh.surface_end()
	return mesh


func _build_sector() -> void:
	var base := MeshInstance3D.new()
	base.mesh = _fan_mesh(radius, half_arc, 32)
	base.material_override = _flat_mat(COLOR_BASE)
	base.position = Vector3(0, 0.02, 0)
	base.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(base)
	# 外框：两条边 + 弧线
	var line := ImmediateMesh.new()
	line.surface_begin(Mesh.PRIMITIVE_LINE_STRIP)
	var segs := 32
	line.surface_add_vertex(Vector3(0, 0, 0))
	for i in segs + 1:
		var a := lerpf(-half_arc, half_arc, float(i) / segs)
		line.surface_add_vertex(Vector3(sin(a) * radius, 0, -cos(a) * radius))
	line.surface_add_vertex(Vector3(0, 0, 0))
	line.surface_end()
	var edge := MeshInstance3D.new()
	edge.mesh = line
	edge.material_override = _edge_mat
	edge.position = Vector3(0, 0.045, 0)
	edge.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(edge)
	_fill = Node3D.new()
	add_child(_fill)
	_fill_mesh = MeshInstance3D.new()
	_fill_mesh.mesh = _fan_mesh(radius, half_arc, 32)
	_fill_mesh.material_override = _fill_mat
	_fill_mesh.position = Vector3(0, 0.035, 0)
	_fill_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_fill.add_child(_fill_mesh)
	_fill.scale = Vector3(0.001, 1.0, 0.001)


func _plane_mesh(w: float, l: float) -> PlaneMesh:
	var p := PlaneMesh.new()
	p.size = Vector2(w, l)
	return p


func _build_rect() -> void:
	# 平面默认在 XZ，中心在原点；把中心挪到 -Z 方向的 length/2 处，使矩形从原点向前延伸
	var base := MeshInstance3D.new()
	base.mesh = _plane_mesh(width, length)
	base.material_override = _flat_mat(COLOR_BASE)
	base.position = Vector3(0, 0.02, -length * 0.5)
	base.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(base)
	# 外框用略大的底板 + 边缘条
	var edge := MeshInstance3D.new()
	edge.mesh = _plane_mesh(width + 0.12, length + 0.12)
	edge.material_override = _edge_mat
	edge.position = Vector3(0, 0.015, -length * 0.5)
	edge.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(edge)
	_fill = Node3D.new()
	add_child(_fill)
	_fill_mesh = MeshInstance3D.new()
	_fill_mesh.mesh = _plane_mesh(width - 0.1, length - 0.1)
	_fill_mesh.material_override = _fill_mat
	_fill_mesh.position = Vector3(0, 0.035, -(length - 0.1) * 0.5)
	_fill_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_fill.add_child(_fill_mesh)
	_fill.scale = Vector3(1.0, 1.0, 0.001)


## 前摇进度 0..1：填充从中心（circle/sector）或起点（rect）向外扩散，1 时填满。
func set_progress(p: float) -> void:
	if _done or _fill == null:
		return
	var k := clampf(p, 0.0, 1.0)
	if shape == "rect":
		_fill.scale.z = maxf(k, 0.001)
	elif shape == "circle" and shrink:
		# 陨石落点：填充圈从满半径向中心收拢，收完即落
		var s := maxf(1.0 - k, 0.001)
		_fill.scale.x = s
		_fill.scale.z = s
	else:
		_fill.scale.x = maxf(k, 0.001)
		_fill.scale.z = maxf(k, 0.001)


## 判定瞬间：填满并亮一下，随后由调用方决定何时释放。
func complete() -> void:
	if _done:
		return
	_done = true
	set_progress(1.0)
	_fill_mat.albedo_color = Color(1.0, 0.75, 0.5, 0.9)
	if _circle_fill_mat:
		_circle_fill_mat.albedo_color = Color(1.0, 0.75, 0.5, 0.9)
	_edge_mat.albedo_color = Color(1.0, 0.8, 0.6, 1.0)


## 判定结束后淡出：短促的余辉，避免红区瞬间消失。
func fade_out(duration: float = 0.18) -> void:
	complete()
	var tw := create_tween()
	tw.set_parallel(true)
	tw.tween_property(_fill_mat, "albedo_color:a", 0.0, duration)
	if _circle_fill_mat:
		tw.tween_property(_circle_fill_mat, "albedo_color:a", 0.0, duration)
	if _circle_base_mat:
		tw.tween_property(_circle_base_mat, "albedo_color:a", 0.0, duration)
	tw.tween_property(_edge_mat, "albedo_color:a", 0.0, duration)
	tw.chain().tween_callback(queue_free)
