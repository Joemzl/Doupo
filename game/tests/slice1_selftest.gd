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
	main.test_mode = true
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
		main.player.queue_attack()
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
	main.player.queue_attack()
	await wait(0.06)
	check(main.player.combo_step == 1, "连段起手为 1 段")
	await wait(0.45)  # 1 段总时长 0.62s，但进入后摇后 buffered 会在下一帧触发——等待 0.45 时仍在第1段
	main.player.queue_attack()
	await wait(0.45)
	check(main.player.combo_step == 2, "窗口内续接为 2 段 (当前 %d)" % main.player.combo_step)
	main.player.queue_attack()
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
	main.player.queue_attack()
	await wait(0.06)
	await wait(0.5)  # 1段进入后摇(0.22+0.12=0.34 后)
	check(main.player.state == "attack" and main.player.atk_phase == "recovery", "攻击处于后摇阶段")
	main.player._try_dodge()
	check(main.player.state == "dodge", "后摇可被闪避取消")
	await wait(0.5)
	# 前摇不可取消
	main.player.dodge_cd = 0.0
	main.player.global_position = Vector3(0, 0, 1.6)
	main.player.queue_attack()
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
	main.player.queue_attack()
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
	await wait(2.8)

	# --- 8. 锁定：角色与普攻自动朝向木桩 ---
	main.dummy.reset()
	main.player.release_lock()
	main.player.global_position = Vector3(2.0, 0, 0.6)  # 木桩在角色左后方
	main.player.facing_yaw = 0.0
	main.player.rotation.y = 0.0
	main.player.state = "idle"
	main.player.toggle_lock()
	check(main.player.lock_active and main.player.lock_target == main.dummy, "Tab 锁定后玩家记录锁定目标")
	main.player.queue_attack()
	await wait(0.05)
	var to_dummy: Vector3 = (main.dummy.global_position - main.player.global_position)
	to_dummy.y = 0.0
	var fwd: Vector3 = main.player._dir_from_yaw(main.player.facing_yaw)
	check(rad_to_deg(fwd.angle_to(to_dummy.normalized())) < 3.0, "锁定状态出招自动转向木桩 (偏差 %.1f°)" % rad_to_deg(fwd.angle_to(to_dummy.normalized())))
	var hp_lock: float = main.dummy.hp
	await wait(0.4)
	check(main.dummy.hp < hp_lock, "锁定状态下侧后方的木桩能被命中")
	await wait(0.8)
	main.player.release_lock()

	# --- 9. 连点左键不能跳过后摇：缓冲的下一段要等后摇过半才出 ---
	main.player.global_position = Vector3(0, 0, 1.6)
	main.player.facing_yaw = 0.0
	main.player.state = "idle"
	main.player.combo_step = 0
	main.player.combo_grace = 0.0
	main.player.queue_attack()
	await physics_frame
	await physics_frame
	check(main.player.combo_step == 1 and main.player.atk_phase == "windup", "连点测试：1 段起手")
	var t_start := Time.get_ticks_usec()
	main.player.queue_attack()  # 前摇里就连点
	var t_step2 := -1.0
	for i in 90:
		await physics_frame
		if main.player.combo_step == 2:
			t_step2 = (Time.get_ticks_usec() - t_start) / 1000000.0
			break
	# 1 段：前摇 0.22 + 判定 0.12 + 后摇 0.28*0.5 = 0.48s，再加 1 段命中的 0.04s 顿帧
	check(t_step2 > 0.43 and t_step2 < 0.60, "连点时第 2 段在 1 段后摇过半后出招 (%.2fs，目标 ≈0.5s；修复前为 0.34s)" % t_step2)
	await wait(1.6)

	# --- 10. 过期的输入缓冲作废 ---
	main.player.state = "hurt"
	main.player.hurt_t = 0.6
	main.player.queue_attack()
	await wait(0.75)
	check(main.player.state == "idle" and main.player.combo_step == 0, "受击硬直期间 0.6s 前的点击不会在硬直结束后突然出招")

	# --- 11. 镜头防穿墙：背对 4.2m 高的残柱时，弹簧臂被截短 ---
	var pa := PI * 0.25
	var outward := Vector3(sin(pa), 0, cos(pa))
	main.player.global_position = outward * 11.5
	# 角色面朝平台中心，镜头在身后（朝外），正对残柱
	main.cam_rig.snap_behind(main.player.global_position, atan2(outward.x, outward.z))
	for i in 6:
		await physics_frame
	var arm_len: float = main.cam_rig.arm.get_hit_length()
	check(arm_len < 3.0, "残柱挡住时弹簧臂缩短到 %.2fm（无碰撞时为 4.8m）" % arm_len)

	print("")
	if fails.is_empty():
		print("ALL PASS")
	else:
		print("FAILED: %d" % fails.size())
		for f in fails:
			print(" - ", f)
	quit(1 if not fails.is_empty() else 0)
