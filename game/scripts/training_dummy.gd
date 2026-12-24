extends Node3D
## 试炼木桩：吃伤害、削韧性、破韧易伤与自动回满，用来测手感。

var params: Dictionary
var max_hp := 2000.0
var hp := 2000.0
var max_stagger := 100.0
var stagger := 100.0
var broken := false
var stagger_left := 0.0
var burn_stacks := 0
var total_damage := 0.0
var max_combo_shown := 0.0

var _body: Node3D
var _mat_wood: StandardMaterial3D
var _mat_light: StandardMaterial3D
var _flash := 0.0
var _break_anim := 0.0
var _heal_delay := 0.0
var _hp_bar_fill: MeshInstance3D
var _hp_bar_back: MeshInstance3D
var _hp_bar_root: Node3D
var _hit_times: Array[float] = []
var _combo := 0

const BASE_WOOD := Color(0.48, 0.30, 0.15)
const BASE_LIGHT := Color(0.80, 0.52, 0.24)


func setup(p: Dictionary) -> void:
	params = p
	max_hp = float(p.get("dummy_hp", 2000.0))
	max_stagger = float(p.get("max_stagger", 100.0))
	hp = max_hp
	stagger = max_stagger
	_build()
	_refresh_bar()


func _build() -> void:
	_mat_wood = StandardMaterial3D.new()
	_mat_wood.albedo_color = BASE_WOOD
	_mat_wood.roughness = 0.8
	_mat_light = StandardMaterial3D.new()
	_mat_light.albedo_color = BASE_LIGHT
	_mat_light.roughness = 0.7
	_body = Node3D.new()
	_body.position = Vector3(0, 0, 0)
	add_child(_body)

	# 底座
	var base := MeshInstance3D.new()
	var base_mesh := CylinderMesh.new()
	base_mesh.top_radius = 0.55
	base_mesh.bottom_radius = 0.7
	base_mesh.height = 0.18
	base.mesh = base_mesh
	base.position = Vector3(0, 0.09, 0)
	base.material_override = _mat_wood
	_body.add_child(base)

	# 立柱
	var post := MeshInstance3D.new()
	var post_mesh := CylinderMesh.new()
	post_mesh.top_radius = 0.14
	post_mesh.bottom_radius = 0.17
	post_mesh.height = 1.2
	post.mesh = post_mesh
	post.position = Vector3(0, 0.78, 0)
	post.material_override = _mat_wood
	_body.add_child(post)

	# 躯干
	var torso := MeshInstance3D.new()
	var torso_mesh := CylinderMesh.new()
	torso_mesh.top_radius = 0.36
	torso_mesh.bottom_radius = 0.42
	torso_mesh.height = 0.95
	torso.mesh = torso_mesh
	torso.position = Vector3(0, 1.72, 0)
	torso.material_override = _mat_light
	_body.add_child(torso)

	# 头
	var head := MeshInstance3D.new()
	var head_mesh := SphereMesh.new()
	head_mesh.radius = 0.27
	head_mesh.height = 0.54
	head.mesh = head_mesh
	head.position = Vector3(0, 2.52, 0)
	head.material_override = _mat_light
	_body.add_child(head)

	# 横臂（给敌人看清朝向）
	var arms := MeshInstance3D.new()
	var arm_mesh := BoxMesh.new()
	arm_mesh.size = Vector3(1.9, 0.16, 0.16)
	arms.mesh = arm_mesh
	arms.position = Vector3(0, 1.85, 0)
	arms.material_override = _mat_wood
	_body.add_child(arms)

	# 正面靶心（朝 -Z 为正面，即朝向玩家出生方向 +Z 的反面）
	var target_disc := MeshInstance3D.new()
	var disc_mesh := CylinderMesh.new()
	disc_mesh.top_radius = 0.24
	disc_mesh.bottom_radius = 0.24
	disc_mesh.height = 0.05
	target_disc.mesh = disc_mesh
	target_disc.rotation.x = PI * 0.5
	target_disc.position = Vector3(0, 1.8, 0.40)
	var disc_mat := StandardMaterial3D.new()
	disc_mat.albedo_color = Color(0.95, 0.35, 0.18)
	disc_mat.emission_enabled = true
	disc_mat.emission = Color(0.5, 0.12, 0.05)
	target_disc.material_override = disc_mat
	_body.add_child(target_disc)

	# 头顶血条
	_hp_bar_root = Node3D.new()
	_hp_bar_root.position = Vector3(0, 3.15, 0)
	add_child(_hp_bar_root)
	_hp_bar_back = MeshInstance3D.new()
	_hp_bar_back.mesh = _quad(1.5, 0.13)
	var back_mat := StandardMaterial3D.new()
	back_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	back_mat.albedo_color = Color(0.05, 0.05, 0.07, 0.85)
	back_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_hp_bar_back.material_override = back_mat
	_hp_bar_root.add_child(_hp_bar_back)
	_hp_bar_fill = MeshInstance3D.new()
	_hp_bar_fill.mesh = _quad(1.5, 0.10)
	_hp_bar_fill.position = Vector3(0, 0, 0.01)
	var fill_mat := StandardMaterial3D.new()
	fill_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	fill_mat.albedo_color = Color(0.86, 0.2, 1.0) if false else Color(0.95, 0.3, 0.3)
	_hp_bar_fill.material_override = fill_mat
	_hp_bar_root.add_child(_hp_bar_fill)


func _quad(w: float, h: float) -> QuadMesh:
	var q := QuadMesh.new()
	q.size = Vector2(w, h)
	return q


func _refresh_bar() -> void:
	var ratio := clampf(hp / max_hp, 0.0, 1.0)
	_hp_bar_fill.scale.x = maxf(0.001, ratio)
	_hp_bar_fill.position.x = -0.75 * (1.0 - ratio)


func get_center() -> Vector3:
	return global_position + Vector3(0, 1.75, 0)


func is_targetable() -> bool:
	return hp > 0.0


func take_hit(damage: float, stagger_damage: float) -> Dictionary:
	if hp <= 0.0:
		return {"damage": 0.0, "crit": false, "broken_now": false}
	var was_broken := broken
	var dmg := damage * (1.3 if broken else 1.0)
	hp = maxf(0.0, hp - dmg)
	total_damage += dmg
	_flash = 0.10
	_heal_delay = 1.2
	if _heal_delay > 0:
		pass
	var broken_now := false
	if not broken:
		stagger = maxf(0.0, stagger - stagger_damage)
		if stagger <= 0.0:
			broken = true
			broken_now = true
			stagger_left = float(params.get("stagger_duration_sec", 2.5))
			_break_anim = 1.0
	_refresh_bar()
	return {"damage": dmg, "crit": was_broken, "broken_now": broken_now}


func add_burn(_n: int) -> void:
	pass


func _process(delta: float) -> void:
	# 闪白
	if _flash > 0.0:
		_flash -= delta
		var k := clampf(_flash / 0.10, 0.0, 1.0)
		_mat_light.emission_enabled = true
		_mat_light.emission = Color(1, 1, 1) * k * 0.95
		_mat_light.albedo_color = BASE_LIGHT.lerp(Color(1, 1, 1), k * 0.85)
		_mat_wood.albedo_color = BASE_WOOD.lerp(Color(1, 1, 1), k * 0.85)
	elif _mat_light.emission_enabled:
		_mat_light.emission_enabled = false
		_mat_light.albedo_color = BASE_LIGHT
		_mat_wood.albedo_color = BASE_WOOD
	# 破韧
	if broken:
		stagger_left -= delta
		if stagger_left <= 0.0:
			broken = false
			stagger = max_stagger
			stagger_left = 0.0
	# 破韧倾斜
	var target_tilt := -0.32 if broken else 0.0
	_body.rotation.x = lerpf(_body.rotation.x, target_tilt, 1.0 - exp(-12.0 * delta))
	_body.position.y = lerpf(_body.position.y, -0.18 if broken else 0.0, 1.0 - exp(-12.0 * delta))
	# 自动回血
	if hp < max_hp and hp > 0.0:
		_heal_delay -= delta
		if _heal_delay <= 0.0:
			hp = minf(max_hp, hp + max_hp * 0.35 * delta)
			_refresh_bar()
	if hp <= 0.0:
		_heal_delay -= delta
		if _heal_delay <= 0.0:
			hp = max_hp
			stagger = max_stagger
			broken = false
			stagger_left = 0.0
			_refresh_bar()
	# 血条朝向相机
	if _hp_bar_root and is_inside_tree():
		var cam := get_viewport().get_camera_3d()
		if cam:
			var to_cam := cam.global_position - _hp_bar_root.global_position
			to_cam.y = 0.0
			if to_cam.length() > 0.01:
				_hp_bar_root.rotation.y = atan2(to_cam.x, to_cam.z)


func reset() -> void:
	hp = max_hp
	stagger = max_stagger
	broken = false
	stagger_left = 0.0
	burn_stacks = 0
	total_damage = 0.0
	_refresh_bar()
