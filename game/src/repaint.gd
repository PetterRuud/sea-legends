class_name Repaint
extends RefCounted
## Redraws pictures at four times their size with a small neural network on the graphics card. Only what changed is done again.
## Needs Vulkan, Metal or Direct3D; with OpenGL there is no `create()`.

const LAYERS := 18  # each one looks one pixel further
const MARGIN := LAYERS  # how far a change can be seen
const BAND := 100  # rows of blocks done at once, so that the pictures for the steps between stay small
const VERSIONS := ["begin", "begin_next", "multiply_first", "multiply", "multiply_last", "finish", "finish_last"]

static var _speed := 0.0  # 0: not measured yet

var texture: Texture2DRD
var size := Vector2i.ZERO
var _band := BAND
var _rd: RenderingDevice
var _shaders: Array[RID] = []  # in the order of VERSIONS
var _pipelines: Array[RID] = []
var _weights: Array[RID] = []  # for each layer: 16 places, then the offsets and slopes
var _picture: RID
var _result: RID
var _features: Array[RID] = []  # what the last layer made and what this one makes, then two for the steps between
var _sets: Array[RID] = []  # like the weights


## Null when this computer cannot do it. Give a local device to use it for tests. Another file of weights is another network of the same shape.
static func create(rd: RenderingDevice, weights_file := "res://data/repaint.bin") -> Repaint:
	if rd == null:
		return null
	var file: RDShaderFile = load("res://shaders/repaint.glsl")
	var weights := FileAccess.get_file_as_bytes(weights_file)
	if file == null or weights.is_empty():
		return null
	var made := Repaint.new()
	made._rd = rd
	var half := "_half" if RenderingServer.get_current_rendering_driver_name() == "metal" else ""
	for version: String in VERSIONS:
		var shader := rd.shader_create_from_spirv(file.get_spirv(version + half))
		if not shader.is_valid():
			return null
		made._shaders.append(shader)
		made._pipelines.append(rd.compute_pipeline_create(shader))
	var base := 0
	for layer in LAYERS:
		var length := (1 if layer == 0 else 16) * (12 if layer == LAYERS - 1 else 16) * 32
		for place in 17:
			if place == 16:
				length = 256
			if base + length > weights.size():
				push_error("%s does not fit" % weights_file)
				return null
			made._weights.append(rd.uniform_buffer_create(length, weights.slice(base, base + length)))
			base += length
	return made


## Milliseconds for each 1000 pixels, on a device of its own so that it can be waited for. INF if it does not work.
static func measure() -> float:
	if _speed == 0.0:
		_speed = INF
		var rd := RenderingServer.create_local_rendering_device()
		var trial := create(rd)
		if trial:
			var whole := Rect2i(0, 0, 428, 200)  # a wide battle
			var pixels := PackedByteArray()
			pixels.resize(whole.get_area() * 4)
			for i in 3:  # the first ones also warm up
				var from := Time.get_ticks_usec()
				trial.draw(pixels, whole.size, [whole])
				rd.submit()
				rd.sync()
				_speed = minf(_speed, float(Time.get_ticks_usec() - from) / whole.get_area())
			trial.free_all()
		if rd:
			rd.free()
	return _speed


## Takes a new picture (RGBA) and redraws around the parts that changed since the last one.
func draw(pixels: PackedByteArray, new_size: Vector2i, changed: Array) -> void:
	if new_size != size:
		_resize(new_size)
		changed = [Rect2i(Vector2i.ZERO, size)]
	_rd.texture_update(_picture, 0, pixels)
	var whole := Rect2i(Vector2i.ZERO, size)
	var list := _rd.compute_list_begin()
	for part: Rect2i in changed:
		# Blocks of 2x2 are calculated together.
		var even := Vector2i(part.position.x & ~1, part.position.y & ~1)
		part = Rect2i(even, Vector2i((part.end.x + 1) & ~1, (part.end.y + 1) & ~1) - even)
		for layer in LAYERS:
			var area := part.grow((MARGIN + LAYERS - layer) & ~1).intersection(whole)
			for y in range(0, area.size.y, _band * 2):
				_layer(list, layer, Rect2i(area.position.x, area.position.y + y, area.size.x, mini(area.size.y - y, _band * 2)))
	_rd.compute_list_end()


func _layer(list: int, layer: int, area: Rect2i) -> void:
	var last := layer == LAYERS - 1
	var blocks := Vector2i(ceili(area.size.x / 2.0), ceili(area.size.y / 2.0))
	var groups := Vector2i(ceili(blocks.x / 8.0), ceili(blocks.y / 8.0))
	var numbers := PackedInt32Array([area.position.x, area.position.y, blocks.x, blocks.y, size.x, size.y, ceili(size.x / 2.0), _band, 0, 0, 0, 0])
	var step := func(set_index: int, pipeline: int, depth: int, place: int) -> void:
		numbers[8] = place
		_rd.compute_list_bind_compute_pipeline(list, _pipelines[pipeline])
		_rd.compute_list_bind_uniform_set(list, _sets[layer * 18 + set_index], 0)
		_rd.compute_list_set_push_constant(list, numbers.to_byte_array(), 48)
		_rd.compute_list_dispatch(list, groups.x, groups.y, depth)
	step.call(0, _version(layer, 0), 1 if layer == 0 else 16, 0)
	_rd.compute_list_add_barrier(list)
	for place in 16:
		step.call(1 + place, _version(layer, 1), 1, place)
	_rd.compute_list_add_barrier(list)
	step.call(17, _version(layer, 2), 4 if last else 16, 0)
	_rd.compute_list_add_barrier(list)


## Which of VERSIONS does a step of a layer.
static func _version(layer: int, step: int) -> int:
	match step:
		0: return 0 if layer == 0 else 1
		1: return 2 if layer == 0 else 4 if layer == LAYERS - 1 else 3
	return 6 if layer == LAYERS - 1 else 5


func result() -> PackedByteArray:
	return _rd.texture_get_data(_result, 0)


func free_all() -> void:
	_drop_pictures()
	for rid: RID in _pipelines + _shaders + _weights:
		_rd.free_rid(rid)
	_pipelines.clear()
	_shaders.clear()


func _drop_pictures() -> void:
	texture = null
	for rid: RID in _sets + _features + [_picture, _result]:
		if rid.is_valid():
			_rd.free_rid(rid)
	_sets.clear()
	_features.clear()
	_picture = RID()
	_result = RID()
	size = Vector2i.ZERO


## The next picture is a new one. Frees much memory.
func free_pictures() -> void:
	_drop_pictures()


func _resize(new_size: Vector2i) -> void:
	_drop_pictures()
	size = new_size
	_band = mini(BAND, ceili(size.y / 2.0))
	_picture = _make(size, RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM, 1, RenderingDevice.TEXTURE_USAGE_STORAGE_BIT | RenderingDevice.TEXTURE_USAGE_CAN_UPDATE_BIT)
	_result = _make(size * 4, RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM, 1, RenderingDevice.TEXTURE_USAGE_STORAGE_BIT | RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT)
	for i in 4:
		_features.append(_make(size if i < 2 else Vector2i(ceili(size.x / 2.0) * 4, _band * 4), RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT, 16, RenderingDevice.TEXTURE_USAGE_STORAGE_BIT))
	for layer in LAYERS:
		var before := _features[(layer + 1) % 2]
		var after := _result if layer == LAYERS - 1 else _features[layer % 2]
		var ends := _weights[layer * 17 + 16]
		_add_set(before, _features[2], ends, _version(layer, 0))
		for place in 16:
			_add_set(_features[2], _features[3], _weights[layer * 17 + place], _version(layer, 1))
		_add_set(_features[3], after, ends, _version(layer, 2))
	if _rd == RenderingServer.get_rendering_device():
		texture = Texture2DRD.new()
		texture.texture_rd_rid = _result


func _add_set(from: RID, to: RID, weights: RID, version: int) -> void:
	var uniforms: Array[RDUniform] = []
	for binding in 4:
		var u := RDUniform.new()
		u.uniform_type = RenderingDevice.UNIFORM_TYPE_UNIFORM_BUFFER if binding == 3 else RenderingDevice.UNIFORM_TYPE_IMAGE
		u.binding = binding
		u.add_id([_picture, from, to, weights][binding])
		uniforms.append(u)
	_sets.append(_rd.uniform_set_create(uniforms, _shaders[version], 0))


func _make(of: Vector2i, format: RenderingDevice.DataFormat, layers: int, usage: int) -> RID:
	var f := RDTextureFormat.new()
	f.width = of.x
	f.height = of.y
	f.format = format
	f.usage_bits = usage
	if layers > 1:
		f.texture_type = RenderingDevice.TEXTURE_TYPE_2D_ARRAY
		f.array_layers = layers
	return _rd.texture_create(f, RDTextureView.new())
