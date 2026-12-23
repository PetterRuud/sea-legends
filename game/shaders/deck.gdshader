shader_type canvas_item;
// A new deck or gun over a sea battle. Where the game has drawn something on top of its own deck, this one has a hole, and the picture shows through.

uniform sampler2D front : filter_nearest, repeat_disable;  // the middle 320x200 pixels of the original
uniform vec2 middle;  // of the picture, where 2x2.4 is one pixel
varying vec2 at;

void vertex() {
	at = (VERTEX - middle) / vec2(640.0, 480.0) + 0.5;
}

void fragment() {
	if (at.x > 0.0 && at.x < 1.0) {
		COLOR.a *= 1.0 - texture(front, at).r;
	}
}
