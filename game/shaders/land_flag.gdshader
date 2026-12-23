shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;
// The flag of a fort and its pole. The mesh is made in new_land.gd: UV2.x is 0 for the pole and 1 for the cloth, which flies along x.

#include "res://shaders/land.gdshaderinc"

uniform sampler2D flags : source_color, filter_linear_mipmap_anisotropic, repeat_disable;  // as for the ships
uniform int country = 0;

varying vec3 place;
varying vec3 normal_there;

void vertex() {
	vec3 p = VERTEX;
	vec3 n = NORMAL;
	if (UV2.x > 0.5) {
		float t = TIME * 5.0 - UV.x * 7.0 + MODEL_MATRIX[3].x;
		p.z += sin(t) * 0.38 * UV.x;
		p.y += cos(t * 0.8) * 0.14 * UV.x - 0.5 * UV.x * UV.x;
		n = normalize(vec3(cos(t) * 0.55 * UV.x, 0.0, 1.0));
	}
	place = (MODEL_MATRIX * vec4(p, 1.0)).xyz;
	normal_there = mat3(MODEL_MATRIX) * n;
	VERTEX = place;
	POSITION = seen(place, sign(PROJECTION_MATRIX[1][1]));
}

void fragment() {
	bool cloth = UV2.x > 0.5;
	vec3 n = normalize(normal_there);
	if (dot(n, eye_place - place) < 0.0) {
		n = -n;
	}
	vec2 at = (vec2(float(country % 3), float(country / 3)) + clamp(UV, 0.01, 0.99)) / vec2(3.0, 2.0);
	vec3 c = cloth ? texture(flags, at).rgb : vec3(0.16, 0.10, 0.06);
	float light = clamp(dot(n, sun), 0.0, 1.0) + (cloth ? 0.42 * clamp(-dot(n, sun), 0.0, 1.0) : 0.0);  // the sun shines through a little
	ALBEDO = hazy(c * (sun_colour * light + all_around(n)), length(place - eye_place), place.y);
}
