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
