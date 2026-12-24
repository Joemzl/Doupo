extends SceneTree
## 切片 3 自检：三大斗技（常态 + 青莲版）、青莲焚身、灼烧叠层/跳伤/引爆、派生与取消规则。
## 运行：godot --headless --path game -s res://tests/slice3_selftest.gd
## 期望值全部按 combat_params.json 推算（ATK = 25）。

var fails: Array[String] = []
var main
var hits: Array = []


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


## 重置本局，把玩家放到木桩（原点）正后方 z 米处，面朝木桩，斗气回满。
func fresh(z: float, lock: bool = false) -> void:
	main._reset_run(true)
	await physics_frame
	main.player.global_position = Vector3(0, 0, z)
	main.player.douqi = 100.0
	if lock:
		main.player.toggle_lock()
	hits.clear()
	await physics_frame


func enter_flame() -> void:
	main.player.flame_active = true
	main.player.flame_time_left = 10.0


func dmg_since(d0: float) -> float:
	return main.dummy.total_damage - d0


func count_hits(source: String) -> int:
	var n := 0
	for s in hits:
		if s == source:
			n += 1
	return n


func _run() -> void:
	var packed: PackedScene = load("res://scenes/main.tscn")
	main = packed.instantiate()
	main.test_mode = true
	root.add_child(main)
	await wait(0.1)
	# 记录每次命中的来源，再交给正常的命中处理
	main.player.on_player_hit = func(info: Dictionary) -> void:
		hits.append(String(info.get("source", "")))
		main._on_player_hit(info)

	print("--- 吸掌（常态）")
	await fresh(6.0, true)
	var d0: float = main.dummy.total_damage
	check(main.player.request_skill(0), "锁定 6m 外木桩，按 1 被接受")
	await wait(0.6)
	var dist: float = Vector2(main.player.global_position.x, main.player.global_position.z).length()
	check(near(dist, 2.2, 0.15), "突进到木桩身前 2.2m（实际 %.2fm）" % dist)
	check(near(dmg_since(d0), 30.0), "吸掌伤害 30（实际 %.1f）" % dmg_since(d0))
	check(main.player.douqi >= 80.0 and main.player.douqi <= 83.0, "消耗 20 斗气（剩 %.1f，含自然回复）" % main.player.douqi)
	check(near(main.player.flame, 35.0, 0.01), "命中回异火 +10（25 → %.1f）" % main.player.flame)
	check(main.player.skill_cd[0] > 4.2 and main.player.skill_cd[0] <= 5.0, "进入 5 秒冷却（剩 %.2f）" % main.player.skill_cd[0])

	await fresh(10.0, true)
	d0 = main.dummy.total_damage
	main.player.request_skill(0)
	await wait(0.6)
	check(near(main.player.global_position.z, 10.0, 0.05) and dmg_since(d0) == 0.0, "超出 8m 范围：不突进、无伤害")
	check(main.player.skill_cd[0] > 4.0, "落空也进入冷却")

	await fresh(5.0, false)
	main.cam_rig.yaw = PI * 0.5  # 镜头转向侧面，木桩不在正前方
	await physics_frame
	d0 = main.dummy.total_damage
	main.player.request_skill(0)
	await wait(0.6)
	check(dmg_since(d0) == 0.0 and near(main.player.global_position.z, 5.0, 0.05), "未锁定且镜头没对准木桩：吸掌落空")

	print("--- 八极崩 / 焰分噬浪尺（常态）")
	await fresh(2.5)
	d0 = main.dummy.total_damage
	main.player.request_skill(1)
	await wait(0.5)
	check(near(dmg_since(d0), 55.0), "八极崩伤害 55（实际 %.1f）" % dmg_since(d0))
	check(near(main.dummy.stagger, 65.0, 0.01), "八极崩削韧 35（韧性 100 → %.0f）" % main.dummy.stagger)
	check(near(main.player.flame, 39.0, 0.01), "八极崩回异火 +14（→ %.1f）" % main.player.flame)

	await fresh(8.0)
	d0 = main.dummy.total_damage
	main.player.request_skill(2)
	await wait(1.2)
	check(near(dmg_since(d0), 80.0), "焰分噬浪尺 8m 外命中一次，伤害 80（实际 %.1f）" % dmg_since(d0))
	check(count_hits("yanfen") == 1, "穿透尺芒对同一目标只命中一次（%d 次）" % count_hits("yanfen"))
	check(count_hits("yanfen_trail") == 0, "常态版不留灼烧带")
	check(near(main.player.flame, 41.0, 0.01), "焰分噬浪尺回异火 +16（→ %.1f）" % main.player.flame)

	print("--- 资源与冷却拒绝")
	await fresh(3.0)
	main.player.douqi = 10.0
	check(not main.player.request_skill(1) and main.player.state == "idle", "斗气 10 < 30：八极崩被拒绝，角色不动")
	main.player.douqi = 100.0
	main.player.request_skill(0)
	await physics_frame
	await physics_frame
	check(not main.player.request_skill(0), "冷却中再按 1 被拒绝")
	await wait(0.8)

	print("--- 派生与取消")
	await fresh(2.0)
	main.player.queue_attack()
	await physics_frame
	await physics_frame
	check(main.player.state == "attack" and main.player.atk_phase == "windup", "普攻第 1 段起手")
	var t0 := Time.get_ticks_usec()
	main.player.request_skill(1)  # 前摇里就按下 2
	var t_skill := -1.0
	for i in 60:
		await physics_frame
		if main.player.state == "skill":
			t_skill = (Time.get_ticks_usec() - t0) / 1000000.0
			break
	check(t_skill > 0.15 and t_skill < 0.33, "普攻命中后立即派生八极崩（%.2fs，命中点约 0.22s）" % t_skill)
	await wait(1.0)

	await fresh(6.0)  # 太远，普攻挥空
	main.player.queue_attack()
	await physics_frame
	await physics_frame
	t0 = Time.get_ticks_usec()
	main.player.request_skill(2)
	t_skill = -1.0
	for i in 90:
		await physics_frame
		if main.player.state == "skill":
			t_skill = (Time.get_ticks_usec() - t0) / 1000000.0
			break
	check(t_skill > 0.42 and t_skill < 0.56, "普攻挥空时斗技等后摇过半才出（%.2fs，目标约 0.48s）" % t_skill)
	await wait(1.2)

	await fresh(2.5)
	main.player.request_skill(1)
	for i in 60:
		await physics_frame
		if main.player.skill_phase == "recovery":
			break
	check(main.player.skill_phase == "recovery", "八极崩进入后摇")
	main.player._try_dodge()
	check(main.player.state == "dodge", "斗技后摇可被闪避取消")
	await wait(0.5)
	main.player.dodge_cd = 0.0
	main.player.request_skill(2)
	await physics_frame
	await physics_frame
	main.player._try_dodge()
	check(main.player.state == "skill" and main.player.skill_phase == "windup", "斗技前摇不可被闪避取消")
	await wait(1.0)

	print("--- 青莲焚身")
	await fresh(3.0)
	main.player.flame = 50.0
	check(not main.player.request_burst(), "异火 50 时按 R 被拒绝")
	main.player.flame = 100.0
	d0 = main.dummy.total_damage
	check(main.player.request_burst(), "异火 100 时按 R 被接受")
	await physics_frame
	await physics_frame
	check(main.player.flame_active, "进入青莲焚身")
	check(main.player.is_invulnerable(), "开启瞬间无敌")
	var r: Dictionary = main.player.take_hit(30.0, Vector3.ZERO)
	check(r.get("result") == "armored" and main.player.hp == 100.0, "无敌期间受击不掉血")
	check(near(dmg_since(d0), 37.5), "5m 火环伤害 1.5x = 37.5（实际 %.1f）" % dmg_since(d0))
	check(main.dummy.burn_stacks == 1, "火环施加 1 层灼烧")
	check(near(main.player.current_move_speed(), 6.9, 0.001), "移速 6.0 → %.2f（+15%%）" % main.player.current_move_speed())
	var f_before: float = main.player.flame
	main.player.add_flame(50.0)
	check(main.player.flame == f_before, "青莲焚身期间不再获得异火")
	await wait(0.6)
	check(not main.player.is_invulnerable(), "0.5 秒后无敌结束")
	check(main.player.flame < 96.0 and main.player.flame > 88.0, "异火以 10/秒 匀速下降（约 0.6s 后 %.1f）" % main.player.flame)
	main.player.flame_time_left = 0.15
	await wait(0.3)
	check(not main.player.flame_active and main.player.flame == 0.0, "持续时间结束后退出青莲焚身，异火归零")

	print("--- 青莲强化版")
	await fresh(2.0)
	enter_flame()
	main.player.queue_attack()
	await wait(0.45)
	check(main.dummy.burn_stacks == 1, "青莲态普攻每命中 1 段叠 1 层灼烧")

	await fresh(6.0, true)
	enter_flame()
	d0 = main.dummy.total_damage
	main.player.request_skill(0)
	await wait(0.6)
	check(near(dmg_since(d0), 45.0), "青莲炽吸伤害 1.8x = 45（实际 %.1f）" % dmg_since(d0))
	check(main.dummy.burn_stacks == 2, "青莲炽吸直接叠 2 层灼烧（%d 层）" % main.dummy.burn_stacks)

	await fresh(2.5)
	enter_flame()
	main.dummy.add_burn(5)
	d0 = main.dummy.total_damage
	main.player.request_skill(1)
	await wait(0.45)
	check(near(dmg_since(d0), 165.0), "八极焚心崩引爆 5 层：65 + 5×20 = 165（实际 %.1f）" % dmg_since(d0))
	check(main.dummy.burn_stacks == 0, "引爆后灼烧清空")
	check(near(main.dummy.stagger, 30.0, 0.01), "八极焚心崩削韧 70（韧性 → %.0f）" % main.dummy.stagger)

	await fresh(8.0)
	enter_flame()
	d0 = main.dummy.total_damage
	main.player.request_skill(2)
	await wait(0.85)
	check(near(dmg_since(d0), 120.0), "青莲噬浪尺伤害 4.8x = 120（实际 %.1f）" % dmg_since(d0))
	await wait(3.0)
	check(count_hits("yanfen_trail") == 4, "站在灼烧带里 3 秒，每 0.75 秒跳一次，共 4 次（%d 次）" % count_hits("yanfen_trail"))
	check(main.dummy.burn_stacks == 4, "灼烧带每跳叠 1 层（%d 层）" % main.dummy.burn_stacks)

	print("--- 灼烧跳伤")
	await fresh(8.0)
	main.dummy.add_burn(3)
	d0 = main.dummy.total_damage
	await wait(1.1)
	check(near(dmg_since(d0), 18.0), "3 层灼烧每秒 6×3 = 18（实际 %.1f）" % dmg_since(d0))
	main.dummy.add_burn(9)
	check(main.dummy.burn_stacks == 5, "灼烧最多 5 层")
	main.dummy.reset()
	main.dummy.add_burn(2)
	d0 = main.dummy.total_damage
	await wait(5.4)
	check(main.dummy.burn_stacks == 0, "5 秒后灼烧消失")
	check(near(dmg_since(d0), 60.0), "2 层灼烧持续 5 秒共 6×2×5 = 60（实际 %.1f）" % dmg_since(d0))

	print("--- F5 重置")
	enter_flame()
	main.dummy.add_burn(3)
	main.player.skill_cd[2] = 8.0
	main._reset_run(true)
	await physics_frame
	check(not main.player.flame_active and near(main.player.flame, 25.0, 0.01), "F5 退出青莲焚身，异火回到 25")
	check(main.dummy.burn_stacks == 0 and main.player.skill_cd[2] == 0.0, "F5 清空灼烧与冷却")

	print("")
	if fails.is_empty():
		print("ALL PASS")
	else:
		print("FAILED: %d" % fails.size())
		for f in fails:
			print(" - ", f)
	quit(1 if not fails.is_empty() else 0)
