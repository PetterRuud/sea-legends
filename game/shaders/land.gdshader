shader_type canvas_item;
render_mode blend_premul_alpha;
// Puts the new land over the sky and the sea.

uniform sampler2D view : filter_linear, repeat_disable;  // the land alone, in light as numbers
uniform sampler2D rest : repeat_disable, filter_nearest;  // see NewSky
uniform float bright = 1.0;
uniform float much = 1.0;

vec3 shown(vec3 c) {
	return mix(12.92 * c, 1.055 * pow(max(c, vec3(1e-6)), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
}

void fragment() {
	vec4 v = texture(view, UV);
	vec3 c = shown(clamp(v.rgb / max(v.a, 0.002), 0.0, 1.0));
	v.a *= much * step(texture(rest, UV).r, 0.996);
	COLOR = vec4(c * v.a * bright, v.a);
}
