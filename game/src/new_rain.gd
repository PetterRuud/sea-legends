class_name NewRain
extends ColorRect
## With "New graphics", the rain of a storm. There are two: a veil under the new deck, and the drops over it (`near`).

var _near: bool


func _init(near: bool) -> void:
	_near = near
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	var made := ShaderMaterial.new()
	made.shader = load("res://shaders/rain.gdshader")
	made.set_shader_parameter("near", near)
	material = made
	hide()


## After `sky` and `deck` have got the newest picture. on_deck: whether the player stands on a ship in a battle.
func show_rain(sky: NewSky, deck: NewDeck, on_deck: bool) -> void:
	visible = sky.visible and sky.storm > 0
	if not visible:
		return
	var made := material as ShaderMaterial
	made.set_shader_parameter("rest", sky.rest)
	made.set_shader_parameter("front", deck.front)
	made.set_shader_parameter("on_deck", on_deck)
	made.set_shader_parameter("canvas", Vector2(2 * sky.width, 480))
	look(sky)
	var light := Color(sky.light.r, sky.light.g, sky.light.b)
	made.set_shader_parameter("light", Vector3(light.r, light.g, light.b))


## Between two steps of the game too.
func look(sky: NewSky) -> void:
	var made := material as ShaderMaterial
	made.set_shader_parameter("horizon", sky.numbers[18] / 65536.0 * 2.4)
	made.set_shader_parameter("roll", sky.numbers[7] * 2.4 / 320)
