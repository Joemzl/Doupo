extends SceneTree
## 手感切片自检：无窗口跑物理，验证移动、三段普攻命中与数值、后摇取消、闪避无敌帧、破韧。
## 运行：godot --headless --path game -s res://tests/slice1_selftest.gd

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


func _run() -> void:
	var packed: PackedScene = load("res://scenes/main.tscn")
	main = packed.instantiate()
	root.add_child(main)
	await wait(0.1)
	main.player.lock_active = false

	# --- 1. 移动与镜头方向 ---
	var p0: Vector3 = main.player.global_position
	Input.action_press("move_forward")
	await wait(0.5)
	Input.action_release("move_forward")
	var p1: Vector3 = main.player.global_position
	check(p1.z < p0.z - 2.0, "W 向镜头前方(-Z)移动: z %.2f -> %.2f" % [p0.z, p1.z])
	check(absf(p1.x - p0.x) < 0.05, "W 不产生横向漂移")

	# --- 2. 把玩家放到木桩正前方 1.5m 处并锁定向木桩 ---
	main.player.global_position = Vector3(0, 0, 1.6)
	main.player.facing_yaw = 0.0
	main.dummy.reset()
	main.player.hp = 100.0
	main.player.douqi = 50.0
	main.player.flame = 0.0
	main.player.state = "idle"

	# 三段普攻：用 buffered_attack 直接驱动，避免 headless 下鼠标事件差异
	var expected_dmg := [25.0, 30.0, 45.0]
	var expected_gain := [8.0, 10.0, 14.0]
	var hp_before: float = main.dummy.hp
	var dq_before: float = main.player.douqi
	for step in 3:
		main.player.buffered_attack = true
		await wait(0.06)
		check(main.player.combo_step == step + 1, "普攻进入第 %d 段" % (step + 1))
		await wait(0.75 if step < 2 else 1.0)
		check(main.player.state == "idle", "第 %d 段后摇结束后回到 idle" % (step + 1))
		var dealt: float = hp_before - main.dummy.hp
		check(absf(dealt - expected_dmg[step]) < 0.5, "第 %d 段伤害 %.1f == %.0f" % [step + 1, dealt, expected_dmg[step]])
		hp_before = main.dummy.hp
	# 连段续接窗口内第 4 次应回到第 1 段（上面每段等待 0.75s 略超 0.55s 续接窗口，因此自然重置为 1）
	# 斗气增长 = 自然回复 + 命中回复，只验证命中回复部分在合理范围
	var dq_gain: float = main.player.douqi - dq_before
	check(dq_gain >= 32.0 and dq_gain <= 42.0, "三段命中斗气净增 %.1f (命中 +32 加自然回复)" % dq_gain)

	# --- 3. 连段在窗口内衔接 1->2->3->1 ---
	main.player.combo_grace = 0.0
	main.player.combo_step = 0
	main.player.state = "idle"
	main.player.buffered_attack = true
	await wait(0.06)
	check(main.player.combo_step == 1, "连段起手为 1 段")
	await wait(0.45)  # 1 段总时长 0.62s，但进入后摇后 buffered 会在下一帧触发——等待 0.45 时仍在第1段
	main.player.buffered_attack = true
	await wait(0.45)
	check(main.player.combo_step == 2, "窗口内续接为 2 段 (当前 %d)" % main.player.combo_step)
	main.player.buffered_attack = true
	await wait(0.8)
	check(main.player.combo_step == 3, "窗口内续接为 3 段 (当前 %d)" % main.player.combo_step)
	await wait(1.0)

	# --- 4. 闪避：距离、无敌帧、后摇取消 ---
	main.player.global_position = Vector3(0, 0, 6.0)
	main.player.facing_yaw = 0.0
	main.player.state = "idle"
	main.player.dodge_cd = 0.0
	var d0: Vector3 = main.player.global_position
	main.player._try_dodge()
	check(main.player.state == "dodge", "按闪避进入 dodge")
	check(main.player.is_invulnerable(), "闪避起始帧无敌")
	var hit_during_iframe: Dictionary = main.player.take_hit(16.0, main.player.global_position + Vector3(0, 0, 2.0))
	check(hit_during_iframe.get("result") == "dodged" and main.player.hp == 100.0, "无敌帧内受击判定为 dodged，不掉血")
	await wait(0.32)
	var moved: float = Vector2(main.player.global_position.x - d0.x, main.player.global_position.z - d0.z).length()
	check(absf(moved - 4.5) < 0.25, "爆步位移 %.2f ≈ 4.5m" % moved)
	check(main.player.state == "idle", "闪避结束回 idle")
	check(main.player.dodge_cd > 0.3, "闪避进入冷却 (剩 %.2f)" % main.player.dodge_cd)
	main.player._try_dodge()
	check(main.player.state == "idle", "冷却中无法再次闪避")
	# 后摇取消
	main.player.dodge_cd = 0.0
	main.player.global_position = Vector3(0, 0, 1.6)
	main.player.buffered_attack = true
	await wait(0.06)
	await wait(0.5)  # 1段进入后摇(0.22+0.12=0.34 后)
	check(main.player.state == "attack" and main.player.atk_phase == "recovery", "攻击处于后摇阶段")
	main.player._try_dodge()
	check(main.player.state == "dodge", "后摇可被闪避取消")
	await wait(0.5)
	# 前摇不可取消
	main.player.dodge_cd = 0.0
	main.player.global_position = Vector3(0, 0, 1.6)
	main.player.buffered_attack = true
	await wait(0.06)
	check(main.player.atk_phase == "windup", "新攻击处于前摇")
	main.player._try_dodge()
	check(main.player.state == "attack", "前摇不可被闪避取消")
	await wait(0.9)

	# --- 5. 受击、受击后无敌 ---
	main.player.global_position = Vector3(0, 0, 4.0)
	main.player.state = "idle"
	main.player.hurt_iframe = 0.0
	var r1: Dictionary = main.player.take_hit(16.0, Vector3(0, 0, 6.0))
	check(r1.get("result") == "hit" and main.player.hp == 84.0, "受击 16 伤害后 HP=84")
	var r2: Dictionary = main.player.take_hit(16.0, Vector3(0, 0, 6.0))
	check(r2.get("result") == "ignored" and main.player.hp == 84.0, "受击后的无敌时间内不再吃伤害")
	await wait(0.5)

	# --- 6. 夹角判定：背对木桩不出伤害 ---
	main.dummy.reset()
	main.player.global_position = Vector3(0, 0, 1.7)
	main.player.facing_yaw = PI  # 背对木桩
	main.player.state = "idle"
	main.player.buffered_attack = true
	await wait(0.1)
	main.player._face_dir(Vector3(0, 0, 1))  # 锁定前摇中强制转身（模拟无锁定时朝向镜头）
	await wait(0.5)
	check(main.dummy.hp == main.dummy.max_hp, "背对木桩未命中")
	await wait(0.5)

	# --- 7. 破韧 ---
	main.dummy.reset()
	main.dummy.take_hit(0.0, 100.0)
	check(main.dummy.broken and main.dummy.stagger_left > 2.0, "韧性归零进入破韧")
	main.dummy.take_hit(100.0, 0.0)
	check(absf(main.dummy.hp - (main.dummy.max_hp - 130.0)) < 0.01, "破韧期间受伤 x1.3 (100 -> 130)")

	print("")
	if fails.is_empty():
		print("ALL PASS")
	else:
		print("FAILED: %d" % fails.size())
		for f in fails:
			print(" - ", f)
	quit(1 if not fails.is_empty() else 0)
