class_name IndexedImage
## Turns original 8-bit graphics and palettes into textures. The palette is
## applied in shaders/indexed.gdshader, so it can change without touching pixels.


## Decodes a .bkg: u16 width, u16 height, then one palette index per pixel.
static func background(data: PackedByteArray) -> ImageTexture:
	if data.size() < 4:
		return null
	var width := data.decode_u16(0)
	var height := data.decode_u16(2)
	if width == 0 or height == 0 or data.size() != 4 + width * height:
		return null
	var image := Image.create_from_data(width, height, false, Image.FORMAT_R8, data.slice(4))
	return ImageTexture.create_from_image(image)


## A .bkg in the colours of a .pal, for a picture whose colours never change.
static func painting(data: PackedByteArray, colours: PackedByteArray) -> ImageTexture:
	if data.size() < 4 or colours.size() != 768 or data.size() != 4 + data.decode_u16(0) * data.decode_u16(2):
		return null
	var table := PackedInt32Array()
	for i in 256:
		var c := 0xff
		for part in 3:
			var level := colours[i * 3 + part] & 63
			c = c << 8 | (level << 2 | level >> 4)
		# RGBA in memory, so red is the lowest byte.
		table.append((c >> 16 & 0xff) | (c & 0xff00) | (c & 0xff) << 16 | 0xff << 24)
	var out := PackedInt32Array()
	out.resize(data.size() - 4)
	for i in out.size():
		out[i] = table[data[i + 4]]
	return ImageTexture.create_from_image(
		Image.create_from_data(data.decode_u16(0), data.decode_u16(2), false, Image.FORMAT_RGBA8, out.to_byte_array()))


## Decodes a .pal: 256 RGB triplets of 6-bit VGA levels.
static func palette(data: PackedByteArray) -> ImageTexture:
	if data.size() != 768:
		return null
	var rgb := PackedByteArray()
	rgb.resize(768)
	for i in 768:
		var level := data[i] & 63
		rgb[i] = level << 2 | level >> 4
	return ImageTexture.create_from_image(Image.create_from_data(256, 1, false, Image.FORMAT_RGB8, rgb))
