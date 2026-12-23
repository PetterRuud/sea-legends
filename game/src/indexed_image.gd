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
