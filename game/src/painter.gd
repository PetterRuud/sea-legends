class_name Painter
extends Node
## Paints still pictures anew in the background, at four times their size: people (new_people.gd), and whatever else there is only one picture of.
## Two networks share the work: one for paintings takes the dots of the 256 colours away, and that of the look "Repainted" draws what comes out of it
## once more at half the size. This is done a little in each frame, so that nothing stutters.
##
##     var job := painter.paint(image, priority)  # RGBA; with cut_out it has a soft edge where the alpha is 0
##     job.finished.connect(func(): use(job.texture))  # or job.image
##
## `create()` returns null when the computer cannot do it. The node has to be in the tree.

const PAINTING := "res://data/people/painting.bin"
const SCALE := 4
const SHARE := 0.25  # of the time of a frame
const AHEAD := -400  # paintings with this priority or less are for later: only made while there is little else to draw, so they get more of it
const SHARE_AHEAD := 0.4
const LEAST := 2.0  # milliseconds a frame
const MOST := 7.0
const HURRY := 30.0  # when nothing moves until a painting is there
const SLOWEST := 12.0  # milliseconds for each 1000 pixels: a portrait would take ten seconds
const TILE := 256  # what the networks do at once
const EDGE := 20  # of it that the networks need around a part: how far they look, and 2 for making it smaller
const SPREAD := 14  # pixels that the colours go outwards, so that no backdrop gets into a soft edge
const REST := 10.0  # seconds without work until the memory for the steps between is given back
const VERSIONS := ["copy", "mask", "spread", "halve", "blur", "finish"]


class Job:
	extends RefCounted
	## `texture` is made; with mipmaps. It is not when the priority says that this is for later; `image` always is.
	signal finished
	var priority := 0  ## Highest first; may be changed while it waits.
	var texture: ImageTexture
	var image: Image
	var cancelled := false  ## Set this when nobody needs it any more.
	var _source: Image
	var _cut_out := false
	var _number := 0
	var _steps: Array[Callable] = []  # each gives back the milliseconds it takes the graphics card, or a list of steps to do first
	var _textures := {}  # name: RID
	var _pixels := PackedByteArray()  # of the result
	var _task := -1

	## Those who wait for it often hold it themselves, and so do its own steps; then neither would ever be freed.
	func _let_go() -> void:
		_steps.clear()
		for one in finished.get_connections():
			finished.disconnect(one["callable"])


var resting := false  ## nothing is painted for later now
var _rd: RenderingDevice
var _painting: Repaint
var _drawing: Repaint
var _shaders: Array[RID] = []
var _pipelines: Array[RID] = []
var _speed := 0.0  # milliseconds for each 1000 pixels and network
var _jobs: Array[Job] = []
var _reading: Array[Job] = []  # done by the graphics card
var _inner: Array[Callable] = []  # steps that belong together, as they use the memory of a network
var _busy: Job  # whose they are
var _count := 0
var _idle := 0.0


## Null when this computer cannot do it.
static func create() -> Painter:
	var rd := RenderingServer.get_rendering_device()
	if rd == null or Repaint.measure() > SLOWEST:
		return null
	var made := Painter.new()
	made._rd = rd
	made._speed = Repaint.measure()
	made._painting = Repaint.create(rd, PAINTING)
	made._drawing = Repaint.create(rd)
	var file: RDShaderFile = load("res://shaders/painter.glsl")
	if made._painting and made._drawing and file:
		for version: String in VERSIONS:
			var shader := rd.shader_create_from_spirv(file.get_spirv(version))
			if not shader.is_valid():
				break
			made._shaders.append(shader)
			var pipeline := rd.compute_pipeline_create(shader)
			if not pipeline.is_valid():
				break
			made._pipelines.append(pipeline)
	if made._pipelines.size() < VERSIONS.size():
		made.free()
		return null
	return made


func paint(picture: Image, priority := 0, cut_out := false) -> Job:
	var job := Job.new()
	job._source = picture
	job.priority = priority
	job._cut_out = cut_out
	job._number = _count
	_count += 1
	job._steps = [_begin.bind(job)]
	_jobs.append(job)
	return job


func is_idle() -> bool:
	return _reading.is_empty() and _jobs.all(_rests)


func _rests(job: Job) -> bool:
	return resting and job.priority <= AHEAD


func _process(delta: float) -> void:
	for job: Job in _reading.duplicate():
		if job._task == -1 and job._pixels:
			_drop(job)
			job._task = WorkerThreadPool.add_task(_wrap.bind(job))
		elif job._task != -1 and WorkerThreadPool.is_task_completed(job._task):
			WorkerThreadPool.wait_for_task_completion(job._task)
			if job.texture == null and job.priority > AHEAD:  # it is needed after all
				job._task = WorkerThreadPool.add_task(_wrap.bind(job))
				continue
			_reading.erase(job)
			if not job.cancelled:
				job.finished.emit()
			job._let_go()
	if _jobs.is_empty():
		_busy = null
		_idle += delta
		if _idle > REST and _painting.size != Vector2i.ZERO:
			for net: Repaint in [_painting, _drawing]:
				net._drop_pictures()
				net._picture = RID()
				net._result = RID()
				net.size = Vector2i.ZERO
		return
	_idle = 0.0
	var needed := _jobs.any(func(job: Job) -> bool: return job.priority > AHEAD)
	var budget := HURRY if Curtain.closed and needed else clampf(delta * 1000 * (SHARE if needed else SHARE_AHEAD), LEAST, MOST)
	var spent := 0.0
	while spent < budget and not _jobs.is_empty():
		if _inner.is_empty():
			_busy = _next()
			if _busy == null:
				return
			_inner = _busy._steps.pop_front().call()
		if not _inner.is_empty():
			spent += _inner.pop_front().call()


func _next() -> Job:
	for job in _jobs.duplicate():
		if job.cancelled:
			_jobs.erase(job)
			_drop(job)
			job._let_go()
	var best: Job
	for job in _jobs:
		if _rests(job):
			continue
		if best == null or job.priority > best.priority or (job.priority == best.priority and job._number < best._number):
			best = job
	return best


## The first step: the pictures it needs, and the other steps.
func _begin(job: Job) -> Array[Callable]:
	if _painting.size == Vector2i.ZERO:
		for net: Repaint in [_painting, _drawing]:
			net._resize(Vector2i(TILE, TILE))
	var source := job._source
	source.convert(Image.FORMAT_RGBA8)
	var size := source.get_size()
	var all := job._textures
	all.source = _make(size, source.get_data())
	if job._cut_out:
		all.mask = _make(size)
		all.wider = _make(size)
		all.cover = _make(size * SCALE)
	all.painted = _make(size * SCALE)
	all.half = _make(size * SCALE / 2)
	all.drawn = _make(size * SCALE)
	all.blurred = _make(size * SCALE)
	all.new = _make(size * SCALE)
	var steps := job._steps
	if job._cut_out:
		_net(steps, _drawing, all.mask, size, all.cover, false)
	_net(steps, _painting, all.source, size, all.painted, false)
	steps.append(func() -> Array[Callable]: return [_whole.bind("halve", [all.painted], all.half, size * SCALE / 2, size * SCALE)] as Array[Callable])
	_net(steps, _drawing, all.half, size * SCALE / 2, all.drawn, true)
	steps.append(func() -> Array[Callable]: return [_whole.bind("blur", [all.painted], all.blurred, size * SCALE, size * SCALE)] as Array[Callable])
	steps.append(func() -> Array[Callable]:
		return [_whole.bind("finish", [all.blurred, all.painted, all.drawn, all.get("cover", all.source)], all.new, size * SCALE, size * SCALE, int(job._cut_out)), _read.bind(job)] as Array[Callable])
	var first: Array[Callable] = []
	if job._cut_out:
		first.append(_whole.bind("mask", [all.source], all.mask, size, size))
		for i in SPREAD:
			first.append(_whole.bind("spread", [all.wider if i % 2 else all.source], all.source if i % 2 else all.wider, size, size))
	return first


## The steps for sending a picture through a network, tile by tile. halved: the result is twice as large, and not four times.
func _net(steps: Array[Callable], net: Repaint, from: RID, size: Vector2i, to: RID, halved: bool) -> void:
	var inside := TILE - 2 * EDGE
	for y in range(0, size.y, inside):
		for x in range(0, size.x, inside):
			var part := Rect2i(x, y, mini(inside, size.x - x), mini(inside, size.y - y))
			steps.append(_tile.bind(net, from, size, to, part, halved))


func _tile(net: Repaint, from: RID, size: Vector2i, to: RID, part: Rect2i, halved: bool) -> Array[Callable]:
	var steps: Array[Callable] = []
	var edge := Vector2i(EDGE, EDGE)
	var tile := Vector2i(TILE, TILE)
	# Beyond its edge the picture goes on as it is there.
	steps.append(func() -> float: return _compute("copy", [from], net._picture, part.position - edge, Vector2i.ZERO, tile, Vector2i.ZERO, size))
	var wanted := Rect2i(edge, part.size).grow(2 if halved else 0)
	var rows := maxi(16, int(LEAST / 2 * Repaint.LAYERS * 1000 / _speed / TILE) & ~1)
	for layer in Repaint.LAYERS:
		var area := wanted.grow((Repaint.LAYERS - layer) & ~1)
		area = Rect2i(area.position, (area.size + Vector2i.ONE) / 2 * 2).intersection(Rect2i(Vector2i.ZERO, tile))
		var high := mini(rows, net._band * 2)
		for y in range(0, area.size.y, high):
			steps.append(_layer.bind(net, layer, Rect2i(area.position.x, area.position.y + y, area.size.x, mini(area.size.y - y, high))))
	if halved:
		# Lanczos' method stops at the edge of the picture.
		var low := ((edge - part.position) * SCALE).maxi(0)
		var high := (edge - part.position + size) * SCALE
		steps.append(func() -> float: return _compute("halve", [net._result], to, edge * SCALE, part.position * 2, part.size * 2, low, high.mini(TILE * SCALE)))
	else:
		steps.append(func() -> float: return _compute("copy", [net._result], to, edge * SCALE, part.position * SCALE, part.size * SCALE, Vector2i.ZERO, tile * SCALE))
	return steps


func _layer(net: Repaint, layer: int, area: Rect2i) -> float:
	var list := _rd.compute_list_begin()
	net._layer(list, layer, area)
	_rd.compute_list_end()
	return area.get_area() * _speed / 1000 / Repaint.LAYERS


func _whole(version: String, from: Array, to: RID, size: Vector2i, from_size: Vector2i, cut_out := 0) -> float:
	return _compute(version, from, to, Vector2i.ZERO, Vector2i.ZERO, size, Vector2i.ZERO, from_size, cut_out)


func _compute(version: String, from: Array, to: RID, from_at: Vector2i, to_at: Vector2i, area: Vector2i, low: Vector2i, high: Vector2i, cut_out := 0) -> float:
	var index := VERSIONS.find(version)
	var uniforms: Array[RDUniform] = []
	for binding in 5:
		var u := RDUniform.new()
		u.uniform_type = RenderingDevice.UNIFORM_TYPE_IMAGE
		u.binding = binding
		u.add_id(to if binding == 4 else from[mini(binding, from.size() - 1)])
		uniforms.append(u)
	var bound := UniformSetCacheRD.get_cache(_shaders[index], 0, uniforms)
	var numbers := PackedInt32Array([from_at.x, from_at.y, to_at.x, to_at.y, area.x, area.y, low.x, low.y, high.x, high.y, cut_out, 0])
	var list := _rd.compute_list_begin()
	_rd.compute_list_bind_compute_pipeline(list, _pipelines[index])
	_rd.compute_list_bind_uniform_set(list, bound, 0)
	_rd.compute_list_set_push_constant(list, numbers.to_byte_array(), 48)
	_rd.compute_list_dispatch(list, ceili(area.x / 8.0), ceili(area.y / 8.0), 1)
	_rd.compute_list_end()
	return area.x * area.y * {"copy": 0.2, "mask": 0.2, "spread": 1.0, "halve": 12.0, "blur": 1.5, "finish": 2.0}[version] / 1e6 * _speed / 0.39


## Fetches the result without waiting for it.
func _read(job: Job) -> float:
	_jobs.erase(job)
	_reading.append(job)
	if _rd.texture_get_data_async(job._textures.new, 0, _fetched.bind(job)) != OK:
		push_error("A painted picture cannot be fetched")
		_reading.erase(job)
		_drop(job)
	return 0.5


## Without self: the painter may be gone by then.
static func _fetched(data: PackedByteArray, job: Job) -> void:
	job._pixels = data


## The smaller sizes of the picture take a while, so another thread makes them. What is for later needs no texture yet.
static func _wrap(job: Job) -> void:
	if job.image == null:
		var size := job._source.get_size() * SCALE
		job.image = Image.create_from_data(size.x, size.y, false, Image.FORMAT_RGBA8, job._pixels)
		job._pixels.clear()
	if job.priority <= AHEAD:
		return
	var small: Image = job.image.duplicate()
	small.generate_mipmaps()
	job.texture = Files.upload(small)


func _make(size: Vector2i, data := PackedByteArray()) -> RID:
	var f := RDTextureFormat.new()
	f.width = size.x
	f.height = size.y
	f.format = RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM
	f.usage_bits = RenderingDevice.TEXTURE_USAGE_STORAGE_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT
	return _rd.texture_create(f, RDTextureView.new(), [data] if data else [])


func _drop(job: Job) -> void:
	for rid: RID in job._textures.values():
		_rd.free_rid(rid)
	job._textures.clear()


func _notification(what: int) -> void:
	if what != NOTIFICATION_PREDELETE:
		return
	for job in _reading:
		if job._task != -1:
			WorkerThreadPool.wait_for_task_completion(job._task)
	for job in _jobs + _reading:
		_drop(job)
		job._let_go()
	for net: Repaint in [_painting, _drawing]:
		if net:
			net.free_all()
	for rid: RID in _pipelines + _shaders:
		_rd.free_rid(rid)
