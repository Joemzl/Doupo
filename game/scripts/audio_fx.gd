extends Node
## 极简合成占位音效：启动时用代码生成几段短 WAV，不依赖外部素材。

const RATE := 22050

var _streams: Dictionary = {}
var _players: Array[AudioStreamPlayer] = []
var _next := 0


func _ready() -> void:
	_streams["swing_1"] = _make_swing(0.24, 380.0, 140.0, 0.55)
	_streams["swing_2"] = _make_swing(0.22, 460.0, 170.0, 0.55)
	_streams["swing_3"] = _make_swing(0.34, 300.0, 90.0, 0.75)
	_streams["hit_1"] = _make_thud(0.16, 150.0, 60.0, 0.9, 0.5)
	_streams["hit_2"] = _make_thud(0.16, 130.0, 55.0, 1.0, 0.55)
	_streams["hit_3"] = _make_thud(0.26, 110.0, 38.0, 1.0, 0.85)
	_streams["dodge"] = _make_sweep(0.20, 900.0, 300.0, 0.4)
	_streams["perfect"] = _make_ding(0.32, 1320.0)
	_streams["dummy_break"] = _make_thud(0.45, 80.0, 28.0, 1.0, 0.7)
	# 斗技与青莲焚身
	_streams["xizhang_cast"] = _make_sweep(0.2, 500.0, 1500.0, 0.45)
	_streams["palm"] = _make_thud(0.18, 170.0, 70.0, 0.8, 0.6)
	_streams["charge_short"] = _make_charge(0.28, 110.0, 260.0, 0.45)
	_streams["charge"] = _make_charge(0.45, 120.0, 440.0, 0.5)
	_streams["heavy_swing"] = _make_swing(0.3, 260.0, 70.0, 0.85)
	_streams["heavy_hit"] = _make_thud(0.38, 95.0, 30.0, 1.0, 0.9)
	_streams["wave"] = _make_swing(0.55, 240.0, 70.0, 0.95)
	_streams["ignite"] = _make_roar(0.75)
	_streams["burn_tick"] = _make_hiss(0.11, 0.35)
	_streams["detonate"] = _make_thud(0.6, 85.0, 22.0, 1.0, 1.0)
	_streams["deny"] = _make_blip(0.09, 180.0)
	# Boss 与关卡
	_streams["boss_roar"] = _make_roar(1.1)
	_streams["boss_swing"] = _make_swing(0.34, 220.0, 80.0, 0.8)
	_streams["boss_charge"] = _make_charge(0.85, 70.0, 180.0, 0.55)
	_streams["boss_breath"] = _make_hiss(1.2, 0.5)
	_streams["boss_stagger"] = _make_thud(0.5, 70.0, 26.0, 1.0, 0.75)
	_streams["boss_death"] = _make_roar(1.6)
	_streams["meteor_warn"] = _make_sweep(0.5, 300.0, 900.0, 0.5)
	_streams["meteor"] = _make_thud(0.55, 110.0, 30.0, 1.0, 0.9)
	for i in 8:
		var p := AudioStreamPlayer.new()
		add_child(p)
		_players.append(p)


func play(sound: String, pitch_jitter: float = 0.06) -> void:
	if not _streams.has(sound):
		return
	var p := _players[_next]
	_next = (_next + 1) % _players.size()
	p.stream = _streams[sound]
	p.pitch_scale = 1.0 + randf_range(-pitch_jitter, pitch_jitter)
	p.play()


func _to_wav(samples: PackedFloat32Array) -> AudioStreamWAV:
	var data := PackedByteArray()
	data.resize(samples.size() * 2)
	for i in samples.size():
		var v := clampf(samples[i], -1.0, 1.0)
		data.encode_s16(i * 2, int(v * 32767.0))
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = RATE
	wav.stereo = false
	wav.data = data
	return wav


func _make_swing(dur: float, f_start: float, f_end: float, gain: float) -> AudioStreamWAV:
	var n := int(dur * RATE)
	var s := PackedFloat32Array()
	s.resize(n)
	var phase := 0.0
	var lp := 0.0
	for i in n:
		var t := float(i) / n
		var env := sin(t * PI)
		var f := lerpf(f_start, f_end, t)
		phase += TAU * f / RATE
		var noise := randf_range(-1.0, 1.0)
		lp = lerpf(lp, noise, 0.18)
		s[i] = (sin(phase) * 0.35 + lp * 0.9) * env * env * gain * 0.6
	return _to_wav(s)


func _make_thud(dur: float, f_start: float, f_end: float, gain: float, noise_amt: float) -> AudioStreamWAV:
	var n := int(dur * RATE)
	var s := PackedFloat32Array()
	s.resize(n)
	var phase := 0.0
	for i in n:
		var t := float(i) / n
		var env := exp(-t * 5.0)
		var f := lerpf(f_start, f_end, pow(t, 0.5))
		phase += TAU * f / RATE
		var noise := randf_range(-1.0, 1.0) * exp(-t * 14.0)
		s[i] = (sin(phase) * (1.0 - noise_amt * 0.5) + noise * noise_amt) * env * gain * 0.8
	return _to_wav(s)


func _make_sweep(dur: float, f_start: float, f_end: float, gain: float) -> AudioStreamWAV:
	var n := int(dur * RATE)
	var s := PackedFloat32Array()
	s.resize(n)
	var phase := 0.0
	var lp := 0.0
	for i in n:
		var t := float(i) / n
		var env := (1.0 - t) * minf(1.0, t * 25.0)
		var f := lerpf(f_start, f_end, t)
		phase += TAU * f / RATE
		var noise := randf_range(-1.0, 1.0)
		lp = lerpf(lp, noise, 0.5)
		s[i] = (sin(phase) * 0.25 + lp * 0.6) * env * gain * 0.6
	return _to_wav(s)


func _make_ding(dur: float, freq: float) -> AudioStreamWAV:
	var n := int(dur * RATE)
	var s := PackedFloat32Array()
	s.resize(n)
	for i in n:
		var t := float(i) / RATE
		var env := exp(-t * 9.0)
		s[i] = (sin(TAU * freq * t) + 0.4 * sin(TAU * freq * 1.5 * t)) * env * 0.45
	return _to_wav(s)


## 蓄力嗡鸣：音高随时间上扬，末尾陡然收住。
func _make_charge(dur: float, f_start: float, f_end: float, gain: float) -> AudioStreamWAV:
	var n := int(dur * RATE)
	var s := PackedFloat32Array()
	s.resize(n)
	var phase := 0.0
	for i in n:
		var t := float(i) / n
		var env := minf(1.0, t * 6.0) * minf(1.0, (1.0 - t) * 18.0) * (0.4 + 0.6 * t)
		var f := lerpf(f_start, f_end, t * t)
		phase += TAU * f / RATE
		var trem := 0.8 + 0.2 * sin(TAU * 22.0 * t * dur)
		s[i] = (sin(phase) + 0.35 * sin(phase * 2.01)) * env * trem * gain * 0.5
	return _to_wav(s)


## 火焰轰鸣：低频噪声逐渐打开，再慢慢衰减。
func _make_roar(dur: float) -> AudioStreamWAV:
	var n := int(dur * RATE)
	var s := PackedFloat32Array()
	s.resize(n)
	var lp := 0.0
	var phase := 0.0
	for i in n:
		var t := float(i) / n
		var env := minf(1.0, t * 10.0) * pow(1.0 - t, 1.3)
		lp = lerpf(lp, randf_range(-1.0, 1.0), lerpf(0.05, 0.35, minf(1.0, t * 3.0)))
		phase += TAU * lerpf(70.0, 110.0, t) / RATE
		s[i] = (lp * 1.6 + sin(phase) * 0.5) * env * 0.6
	return _to_wav(s)


func _make_hiss(dur: float, gain: float) -> AudioStreamWAV:
	var n := int(dur * RATE)
	var s := PackedFloat32Array()
	s.resize(n)
	var prev := 0.0
	for i in n:
		var t := float(i) / n
		var noise := randf_range(-1.0, 1.0)
		var hp := noise - prev  # 一阶高通，留下“嘶”的高频
		prev = noise
		s[i] = hp * (1.0 - t) * minf(1.0, t * 30.0) * gain
	return _to_wav(s)


func _make_blip(dur: float, freq: float) -> AudioStreamWAV:
	var n := int(dur * RATE)
	var s := PackedFloat32Array()
	s.resize(n)
	for i in n:
		var t := float(i) / n
		var sq := 1.0 if sin(TAU * freq * float(i) / RATE) > 0.0 else -1.0
		s[i] = sq * (1.0 - t) * 0.18
	return _to_wav(s)
