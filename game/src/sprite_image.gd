class_name SpriteImage
extends RefCounted
## The original run-length image format, used by .spr, .ico, .vgp, .map, .sns and
## the characters in PERSON.RES. Colour 0 is transparent when drawn as a sprite.

const MAGIC := 0x0400

var width: int
var height: int
## One palette index per pixel, or one area number per pixel in a .map.
var pixels: PackedByteArray
## Meaning not confirmed; (0, 0) if the image has none.
var anchor := Vector2i.ZERO


static func is_sprite(data: PackedByteArray) -> bool:
	if data.size() < 10 or data.decode_u16(0) != MAGIC:
		return false
	var size := data.decode_u32(2)
	return size > 0 and size == data.decode_u16(6) * data.decode_u16(8)


## Returns null if the data is not a complete image.
static func decode(data: PackedByteArray) -> SpriteImage:
	if not is_sprite(data):
		return null
	var sprite := SpriteImage.new()
	sprite.width = data.decode_u16(6)
	sprite.height = data.decode_u16(8)
	var total := sprite.width * sprite.height
	var out := PackedByteArray()
	out.resize(total)
	var n := 0
	var pos := 10
	var end := data.size()
	while n < total:
		if pos + 1 >= end:
			return null
		var command := data[pos]
		var count := command & 63
		pos += 1
		if command >= 0x80 or count == 0 or n + count > total:
			return null
		if command & 0x40:
			var colour := data[pos]
			pos += 1
			if colour:
				for i in count:
					out[n + i] = colour
		else:
			if pos + count > end:
				return null
			for i in count:
				out[n + i] = data[pos + i]
			pos += count
		n += count
	sprite.pixels = out
	if end - pos == 4:
		sprite.anchor = Vector2i(data.decode_s16(pos), data.decode_s16(pos + 2))
	elif end != pos:
		return null
	return sprite


func texture() -> ImageTexture:
	return ImageTexture.create_from_image(
		Image.create_from_data(width, height, false, Image.FORMAT_R8, pixels))
