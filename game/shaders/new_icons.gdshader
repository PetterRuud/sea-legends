shader_type canvas_item;
// Leaves out what the pointer of the original covers.

uniform sampler2D front : filter_linear, repeat_disable;
// Where the picture is. VERTEX does not know of draw_set_transform(), which the text is placed with; MODEL_MATRIX does.
uniform vec2 origin;
uniform vec2 size = vec2(640.0, 480.0);
varying vec2 at;
varying vec4 tint;

void vertex() {
	tint = COLOR;
	at = ((MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy - origin) / size;
}

void fragment() {
	COLOR = texture(TEXTURE, UV, -0.8) * tint;  // a little sharper than usual: they are small
	COLOR.a *= 1.0 - smoothstep(0.35, 0.65, texture(front, at).r);
}
