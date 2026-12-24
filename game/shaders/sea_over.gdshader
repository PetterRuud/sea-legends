shader_type canvas_item;
render_mode blend_premul_alpha;
// Puts the new sea over the sky.

#include "res://shaders/sky.gdshaderinc"

uniform sampler2D view : filter_linear, repeat_disable;  // the sea alone

void fragment() {
	vec2 pixel = UV * picture;
	vec4 v = textureLod(view, UV, 0.0);
	COLOR = vec4(0.0);
	if (v.a > 0.0 && !hidden(pixel)) {
		COLOR = vec4(v.rgb + noise(FRAGCOORD.xy) * v.a, v.a) * free(pixel);
	}
}
