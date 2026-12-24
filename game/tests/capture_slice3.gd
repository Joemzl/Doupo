extends Node
## 视觉检查用：按固定时间表自动打一套青莲连招，配合 run_scene 逐帧录制检查特效与 HUD。
## 不在正常启动流程中使用。时间表（秒）：
##   0.2 锁定并回满资源  0.4 青莲焚身  1.0 青莲噬浪尺  2.2 青莲炽吸  2.9 八极焚心崩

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


func _physics_process(delta: float) -> void:
	_t += delta / maxf(Engine.time_scale, 0.001)
	var p = main.player
	if _at(0.2, "lock"):
		p.toggle_lock()
		main._debug_refill()
	if _at(0.4, "burst"):
		p.request_burst()
	if _at(1.0, "wave"):
		p.request_skill(2)
	if _at(2.2, "palm"):
		p.add_douqi(100.0)
		p.request_skill(0)
	if _at(2.9, "detonate"):
		p.add_douqi(100.0)
		p.request_skill(1)
