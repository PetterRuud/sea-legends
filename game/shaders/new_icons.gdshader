shader_type canvas_item;
// Leaves out what the pointer of the original covers.

uniform sampler2D front : filter_linear, repeat_disable;
varying vec2 at;
varying vec4 tint;

void vertex() {
	tint = COLOR;
	at = VERTEX / vec2(640.0, 480.0);
}

void fragment() {
	COLOR = texture(TEXTURE, UV, -0.8) * tint;  // a little sharper than usual: they are small
	COLOR.a *= 1.0 - smoothstep(0.35, 0.65, texture(front, at).r);
}
