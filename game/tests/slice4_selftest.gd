extends SceneTree
## 切片 4 自检：关卡流程（祭坛→山道→Boss 登场→击杀→核心→通关→F5/死亡重生）+ 紫晶翼狮王两阶段招式。
## 运行：godot --headless --path game -s res://tests/slice4_selftest.gd
## 期望值全部按 combat_params.json 推算（Boss HP 1200、韧性 100）。

var fails: Array[String] = []
var main


func _initialize() -> void:
	call_deferred("_run")


func check(cond: bool, msg: String) -> void:
	if cond:
		print("  PASS  ", msg)
	else:
		print("  FAIL  ", msg)
		fails.append(msg)


func wait(sec: float) -> void:
	await create_timer(sec, true, false, true).timeout


func near(a: float, b: float, eps: float = 0.51) -> bool:
	return absf(a - b) <= eps


## 把玩家放到竞技场里、直接进入 Boss 战并冻结 AI（用于逐招测试）。
func arena_ready(px: float, pz: float) -> void:
	main._reset_run(true)
	await physics_frame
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
	await physics_frame


func _run() -> void:
	var packed: PackedScene = load("res://scenes/main.tscn")
	main = packed.instantiate()
	root.add_child(main)
	await wait(0.1)

	print("--- 关卡：初始状态与祭坛")
	check(main.flow == "start" and not main.altar_done, "开局 flow=start，祭坛未点亮")
	check(near(main.player.global_position.z, 52.0, 0.1), "玩家出生在出生点区 z=52（实际 %.1f）" % main.player.global_position.z)
	check(not main.player.flame_unlocked, "共鸣前异火槽未解锁")
	check(main._gate_barrier.visible, "山道入口光幕可见")
	main.player.global_position = Vector3(0, 0, 35.0)
	main._try_interact()
	check(main.flow == "start" and not main.altar_done, "离祭坛 4m 外按 E 无效")
	main.player.global_position = Vector3(0, 0, 41.2)
	await physics_frame
	main._try_interact()
	check(main.altar_done and main.flow == "altar_lit", "靠近祭坛按 E → 祭坛点亮")
	check(main.player.flame_unlocked and near(main.player.flame, 25.0, 0.01), "解锁异火槽并给初始 25")
	check(main.player.douqi >= 50.0, "斗气补到至少 50（当前 %.1f）" % main.player.douqi)
	check(not main._gate_barrier.visible, "光幕消失，山道开启")

	print("--- 关卡：行走区域约束")
	main.flow = "start"
	main.altar_done = false
	var blocked: Vector3 = main._clamp_level(Vector3(0, 0, 28.0))
	check(blocked.z >= 31.9, "未共鸣时不能进入山道（clamp 到 z=%.1f）" % blocked.z)
	main.flow = "altar_lit"
	main.altar_done = true
	var corridor_pt: Vector3 = main._clamp_level(Vector3(5.0, 0, 22.0))
	check(corridor_pt.x <= 2.61, "山道两侧收窄到 ±2.6m（clamp 到 x=%.1f）" % corridor_pt.x)
	var altar_pt: Vector3 = main._clamp_level(Vector3(8.0, 0, 39.0))
	check(altar_pt.x <= 6.61, "祭坛区边界 ±6.6m（clamp 到 x=%.1f）" % altar_pt.x)
	var spawn_pt: Vector3 = main._clamp_level(Vector3(0, 0, 60.0))
	check(spawn_pt.z <= 57.41, "出生点后方石壁挡住（clamp 到 z=%.1f）" % spawn_pt.z)

	print("--- 关卡：Boss 登场与空气墙")
	main.player.global_position = Vector3(0, 0, 12.0)
	await physics_frame
	await physics_frame
	check(main.flow == "boss_intro", "走进平台触发登场（flow=%s）" % main.flow)
	check(main._air_wall.visible, "登场时入口空气墙升起")
	check(main.dummy.state == "intro", "Boss 进入 intro")
	await wait(1.7)
	check(main.flow == "boss_fight" and (main.dummy.state == "chase" or main.dummy.state == "attack"), "1.5 秒后进入战斗（flow=%s，boss=%s）" % [main.flow, main.dummy.state])
	var wall_clamp: Vector3 = main._clamp_level(Vector3(0, 0, 20.0))
	check(Vector2(wall_clamp.x, wall_clamp.z).length() <= 13.11, "战斗中不能离开平台（clamp 到半径 %.1f）" % Vector2(wall_clamp.x, wall_clamp.z).length())

	print("--- Boss：紫晶扑击")
	await arena_ready(0.0, 3.0)
	main.dummy.force_attack("claw_combo")
	await wait(0.7)
	check(near(main.player.hp, 84.0), "第 1 爪 16 伤害（HP %.0f）" % main.player.hp)
	await wait(0.35)
	check(near(main.player.hp, 84.0), "第 2 爪（0.35s 后）被受击无敌帧挡下，HP 仍 %.0f" % main.player.hp)
	await wait(1.2)
	check(main.dummy.state == "chase", "扑击后回到 chase")

	print("--- Boss：狮王冲锋")
	await arena_ready(0.0, 9.0)
	main.dummy.force_attack("charge")
	await wait(0.85 + 0.45)
	check(near(main.player.hp, 74.0), "冲锋 26 伤害（HP %.0f）" % main.player.hp)
	await wait(0.17)
	check(main.dummy.attack_phase == "recovery" and main.dummy.attack_recovery_extra >= 0.45, "撞到平台边界停下（额外后摇 %.2fs）" % main.dummy.attack_recovery_extra)
	await wait(1.8)
	check(main.dummy.state == "attack" and main.dummy.attack_phase == "recovery", "1.5s 后摇 + 0.5s 撞墙加时：仍在后摇（剩余 %.2fs）" % (1.5 + main.dummy.attack_recovery_extra - main.dummy.attack_t))
	await wait(0.6)
	check(main.dummy.state == "chase", "冲锋后回到 chase")

	print("--- Boss：紫火吐息")
	await arena_ready(0.0, 6.0)
	main.dummy.force_attack("purple_breath")
	await wait(0.75 + 0.35)
	check(near(main.player.hp, 90.0), "吐息第 1 跳 10 伤害（HP %.0f）" % main.player.hp)
	await wait(1.0)
	check(near(main.player.hp, 80.0), "吐息 1.2s 内共命中 2 跳（受击无敌吃掉 2 跳），HP %.0f" % main.player.hp)

	print("--- Boss：破韧")
	await arena_ready(0.0, 3.0)
	var res: Dictionary = main.dummy.take_hit(0.0, 100.0)
	check(bool(res.get("broken_now", false)) and main.dummy.state == "staggered", "韧性归零进入 staggered")
	check(near(main.dummy.stagger_left, 2.5, 0.05), "破韧持续 2.5 秒（%.2f）" % main.dummy.stagger_left)
	var hp0: float = main.dummy.hp
	main.dummy.take_hit(100.0, 0.0)
	check(near(hp0 - main.dummy.hp, 130.0, 0.01), "破韧期间受伤 +30%%（100 → %.0f）" % (hp0 - main.dummy.hp))
	await wait(2.7)
	check(main.dummy.state == "chase" and not main.dummy.broken and near(main.dummy.stagger, 100.0, 0.01), "2.5 秒后起身，韧性回满")

	print("--- Boss：二阶段紫晶狂化")
	await arena_ready(0.0, 5.0)
	main.dummy.hp = 601.0
	main.dummy.take_hit(2.0, 0.0)
	check(main.dummy.enraged and main.dummy.state == "phase2_roar", "HP 跌破 50% 触发震地吼叫")
	await wait(1.3)
	check(near(main.player.hp, 85.0), "吼叫 15 伤害（HP %.0f）" % main.player.hp)
	check(main.dummy.state == "chase", "吼叫结束进入二阶段追击")
	await arena_ready(0.0, 3.0)
	main.dummy.enraged = true
	main.dummy.force_attack("claw_combo")
	await wait(0.6 * 0.85 + 0.08)
	check(near(main.player.hp, 84.0), "二阶段前摇缩短 15%%（0.51s 命中，HP %.0f）" % main.player.hp)
	await wait(1.2)

	print("--- Boss：紫火陨落")
	await arena_ready(0.0, 5.0)
	main.dummy.enraged = true
	main.dummy.force_attack("purple_meteor")
	await wait(0.9 + 0.15)
	check(near(main.player.hp, 82.0), "内环 18 伤害（HP %.0f）" % main.player.hp)
	check(main.dummy._meteors.size() == 3, "生成 3 个延迟红圈（%d）" % main.dummy._meteors.size())
	var tg0 = main.dummy._meteors[0]["telegraph"]
	var s0: float = tg0._fill.scale.x
	await wait(0.45)
	var s1: float = tg0._fill.scale.x
	check(tg0.shrink and s0 > 0.6 and s1 < s0 - 0.2, "陨石圈先出现再向中心收拢（%.2f → %.2f）" % [s0, s1])
	await wait(1.3)
	check(main.player.hp <= 82.0, "陨石落下造成伤害（HP %.0f）" % main.player.hp)
	await wait(1.7)
	check(main.dummy.state == "chase", "陨石后回到 chase")

	print("--- 极限闪避")
	await arena_ready(0.0, 3.0)
	main.player.douqi = 10.0
	main.player.flame = 10.0
	main.player.dodge_cd = 0.0
	main.player._try_dodge()
	await wait(0.08)
	var r: Dictionary = main.player.take_hit_knock(16.0, Vector3.ZERO, 9.0)
	check(String(r.get("result", "")) == "dodged" and bool(r.get("perfect", false)), "无敌帧前 0.2s 内受击判定为极限闪避")
	check(near(main.player.douqi, 35.0, 0.5), "极限闪避回斗气 +25（10 → %.1f）" % main.player.douqi)
	check(near(main.player.flame, 25.0, 0.01), "极限闪避回异火 +15（10 → %.1f）" % main.player.flame)
	check(near(main.player.hp, 100.0), "不掉血")
	await wait(0.35)
	main.player.dodge_cd = 0.0
	main.player.dodge_elapsed = 0.0
	main.player._try_dodge()
	main.player.dodge_elapsed = 0.23  # 超过 0.2s 窗口但仍在无敌帧内
	var r2: Dictionary = main.player.take_hit_knock(16.0, Vector3.ZERO, 9.0)
	check(String(r2.get("result", "")) == "dodged" and not bool(r2.get("perfect", false)), "超过 0.2s 窗口的闪避只算普通闪避")
	await wait(0.4)

	print("--- 键位 / 加速跑 / 格挡 / 跳跃")
	check(InputMap.has_action("sprint") and InputMap.has_action("block") and InputMap.has_action("jump"), "注册了 sprint / block / jump 动作")
	var dodge_events := InputMap.action_get_events("dodge")
	var has_shift := false
	var has_right := false
	for ev in dodge_events:
		if ev is InputEventKey and (ev as InputEventKey).keycode == KEY_SHIFT:
			has_shift = true
		if ev is InputEventMouseButton and (ev as InputEventMouseButton).button_index == MOUSE_BUTTON_RIGHT:
			has_right = true
	check(not has_shift and not has_right, "Shift / 右键不再绑定闪避")

	await arena_ready(0.0, 6.0)
	Input.action_press("sprint")
	check(main.player._is_sprinting(), "Shift 按住进入加速跑")
	check(near(main.player.current_move_speed(), 6.0 * 1.35, 0.01), "加速跑移速 8.1（当前 %.2f）" % main.player.current_move_speed())
	main.player.state = "attack"
	check(not main.player._is_sprinting(), "出招时加速自动解除")
	main.player.state = "idle"
	Input.action_release("sprint")
	check(not main.player._is_sprinting(), "松手解除加速")

	Input.action_press("block")
	main.player._try_block()
	check(main.player.state == "block", "右键按住进入格挡")
	var fwd: Vector3 = main.player._dir_from_yaw(main.player.facing_yaw)
	var rb: Dictionary = main.player.take_hit_knock(16.0, main.player.global_position + fwd * 5.0, 9.0, true)
	check(String(rb.get("result", "")) == "blocked" and near(float(rb.get("damage", 0.0)), 6.4, 0.01), "正面格挡 16→6.4（%.1f）" % float(rb.get("damage", 0.0)))
	check(main.player.state == "block" and near(main.player.hp, 93.6, 0.01), "格挡成功不进入受击硬直（HP %.1f）" % main.player.hp)
	main.player.guard_iframe = 0.0
	var rback: Dictionary = main.player.take_hit_knock(16.0, main.player.global_position - fwd * 5.0, 9.0, true)
	check(String(rback.get("result", "")) == "hit" and near(main.player.hp, 77.6, 0.01), "背向命中吃满 16 并打断格挡（HP %.1f）" % main.player.hp)
	check(main.player.state != "block", "背向命中打断格挡")
	await wait(0.6)
	main.player.state = "idle"
	main.player.hp = 100.0
	main.player.hurt_iframe = 0.0
	main.player._try_block()
	var rc: Dictionary = main.player.take_hit_knock(26.0, main.player.global_position + fwd * 5.0, 12.0, false)
	check(String(rc.get("result", "")) == "hit" and near(main.player.hp, 74.0, 0.01), "冲锋不可格挡：照常全额 26（HP %.1f）" % main.player.hp)
	Input.action_release("block")
	await wait(0.6)

	main.player.state = "idle"
	main.player.on_ground = true
	main.player.global_position = Vector3(0, 0, 6.0)
	main.player._try_jump()
	check(not main.player.on_ground and main.player.vel_y > 0.0, "Ctrl 起跳离地（初速 %.1f）" % main.player.vel_y)
	main.player.queue_attack()
	check(main.player.buffered_action == "attack" and main.player.state == "idle", "空中可以缓冲普攻")
	await wait(0.03)
	check(main.player.state == "attack" and not main.player.on_ground, "空中普攻已执行（仍离地）")
	await wait(0.24)
	check(main.player.global_position.y > 0.7, "空中出招且仍在空中（y=%.2f）" % main.player.global_position.y)
	await wait(0.6)
	check(main.player.on_ground and near(main.player.global_position.y, 0.0, 0.02), "出招结束后落地回到地面")

	print("--- 关卡：击杀 Boss → 核心 → 通关")
	await arena_ready(0.0, 6.0)
	main.dummy.take_hit(9999.0, 0.0)
	check(main.dummy.state == "dead", "Boss 死亡")
	await physics_frame
	await physics_frame
	check(main.flow == "boss_defeated" and main.boss_done, "flow=boss_defeated")
	check(not main._air_wall.visible, "空气墙解除")
	check(main._core.visible, "平台中央出现异火核心")
	main.player.global_position = Vector3(0, 0, 0.5)
	await physics_frame
	main._try_interact()
	check(main.flow == "victory", "靠近核心按 E → 通关（flow=%s）" % main.flow)
	check(main.hud._overlay.visible, "显示通关统计面板")
	check(not main._core.visible, "核心被炼化消失")
	# 防重入：通关后再走回平台入口不应重开
	main.player.global_position = Vector3(0, 0, 12.0)
	await physics_frame
	await physics_frame
	check(main.flow == "victory" and main.dummy.state == "dead", "通关后重走触发区不重复开战")

	print("--- F5 全重置")
	main._reset_run(true)
	await physics_frame
	check(main.flow == "start" and not main.altar_done and not main.boss_done, "F5 清空关卡进度")
	check(near(main.player.global_position.z, 52.0, 0.1), "F5 玩家回到出生点")
	check(main.dummy.state == "dormant" and near(main.dummy.hp, 1200.0, 0.01), "F5 Boss 复位满血")
	check(not main._core.visible and main._gate_barrier.visible and not main._air_wall.visible, "F5 清理核心/空气墙并重新关门")
	check(not main.player.flame_unlocked, "F5 重新锁定异火槽")

	print("--- 死亡与入口重生")
	main.altar_done = true
	main.flow = "boss_fight"
	main.player.flame_unlocked = true
	main.player.hp = 5.0
	main.player.hurt_iframe = 0.0
	main.player.take_hit_knock(26.0, Vector3.ZERO, 9.0)
	check(main.player.dead, "HP 归零进入死亡")
	await physics_frame
	await physics_frame
	check(main.flow == "defeat", "flow=defeat（%s）" % main.flow)
	check(main.hud._overlay.visible, "显示失败面板")
	main._respawn_at_gate()
	await physics_frame
	check(main.flow == "altar_lit" and main.altar_done, "重生保留祭坛进度")
	check(near(main.player.global_position.z, 15.5, 0.1) and near(main.player.hp, 100.0), "从平台入口前满血重生（z=%.1f）" % main.player.global_position.z)
	check(main.dummy.state == "dormant" and near(main.dummy.hp, 1200.0, 0.01), "Boss 复位")
	check(not main.hud._overlay.visible, "失败面板关闭")

	print("")
	if fails.is_empty():
		print("ALL PASS")
	else:
		print("FAILED: %d" % fails.size())
		for f in fails:
			print(" - ", f)
	quit(1 if not fails.is_empty() else 0)
