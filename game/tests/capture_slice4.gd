extends Node
## 切片 4 视觉检查用：按 shot 摆好一个固定画面，配合 run_scene 抓最后一帧。
## 不在正常启动流程中使用。每次运行只摆一个 shot（由 .tscn 的 shot 属性指定）。
## 时间表按 30 FPS 固定步长（1 帧 = 1/30 秒）估算，frames 由 run_scene 调用方给出。

@export var shot := "altar"

var main
var _t := 0.0
var _done := {}


func _ready() -> void:
	main = load("res://scenes/main.tscn").instantiate()
	add_child(main)


func _at(sec: float, key: String) -> bool:
	if _t >= sec and not _done.has(key):
		_done[key] = true
		return true
	return false


func _arena(px: float, pz: float) -> void:
	main._reset_run(true)
	main.hud._clear_center()
	main.altar_done = true
	main.flow = "boss_fight"
	main.player.flame_unlocked = true
	main.player.flame = 25.0
	main.player.global_position = Vector3(px, 0, pz)
	main.player.state = "idle"
	main.player.hurt_iframe = 0.0
	main.player.hp = 100.0
	main.dummy.pause_ai(false)
	main.dummy.awakened = true
	main.dummy.ai_enabled = false
	main.dummy._clear_telegraph()
	main.dummy._clear_meteors()
	main.dummy.attack_name = ""
	main.dummy.attack_phase = ""
	main.dummy.state = "chase"
	main.dummy.global_position = Vector3.ZERO
	main.dummy.face_dir(Vector3(0, 0, 1))
	main.cam_rig.snap_behind(main.player.global_position, main.player.facing_yaw)


func _physics_process(delta: float) -> void:
	_t += delta / maxf(Engine.time_scale, 0.001)
	match shot:
		"altar":
			if _at(0.05, "go"):
				main.player.global_position = Vector3(0, 0, 41.2)
				main.cam_rig.snap_behind(main.player.global_position, main.player.facing_yaw)
		"boss_idle":
			if _at(0.05, "go"):
				_arena(0.0, 7.5)
		"claw":
			if _at(0.05, "go"):
				_arena(0.0, 4.0)
			if _at(0.12, "atk"):
				main.dummy.force_attack("claw_combo")
		"charge":
			if _at(0.05, "go"):
				_arena(0.0, 9.0)
			if _at(0.12, "atk"):
				main.dummy.force_attack("charge")
		"breath":
			if _at(0.05, "go"):
				_arena(0.0, 6.0)
			if _at(0.12, "atk"):
				main.dummy.force_attack("purple_breath")
		"phase2_roar":
			if _at(0.05, "go"):
				_arena(0.0, 5.0)
			if _at(0.12, "hp"):
				main.dummy.hp = 601.0
				main.dummy.take_hit(2.0, 0.0)
		"meteor":
			if _at(0.05, "go"):
				_arena(0.0, 5.0)
				main.dummy.enraged = true
			if _at(0.12, "atk"):
				main.dummy.force_attack("purple_meteor")
		"core":
			if _at(0.05, "go"):
				main._reset_run(true)
				main.altar_done = true
				main.flow = "boss_fight"
				main.player.flame_unlocked = true
				main.player.global_position = Vector3(0, 0, 6.0)
				main.dummy.take_hit(9999.0, 0.0)
				main.player.global_position = Vector3(0, 0, 2.0)
				main.cam_rig.snap_behind(main.player.global_position, main.player.facing_yaw)
		"victory":
			if _at(0.05, "go"):
				main._reset_run(true)
				main.altar_done = true
				main.flow = "boss_fight"
				main.player.flame_unlocked = true
				main.player.global_position = Vector3(0, 0, 6.0)
				main.dummy.take_hit(9999.0, 0.0)
				main.player.global_position = Vector3(0, 0, 1.0)
				main.run_time = 73.4
				main.hits_taken = 3
				main.perfect_dodges = 2
			if _at(0.2, "e"):
				main._try_interact()
		"defeat":
			if _at(0.05, "go"):
				_arena(0.0, 5.0)
			if _at(0.2, "die"):
				main.player.take_hit_knock(999.0, Vector3.ZERO, 9.0)
