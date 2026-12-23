shader_type spatial;
render_mode unshaded, cull_back, fog_disabled, shadows_disabled;
// Houses, forts and rocks (art/land.py).

#include "res://shaders/land.gdshaderinc"

uniform sampler2D colours : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ways : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float strength = 1.3;
uniform float wet_to = 0.0;  // metres above the sea

varying vec3 place;
varying vec3 normal_there;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	normal_there = normalize(mat3(MODEL_MATRIX) * NORMAL);
	VERTEX = place;
	POSITION = seen(place, sign(PROJECTION_MATRIX[1][1]));
}

void fragment() {
	if (place.y < -0.12) {
		discard;  // under water
	}
	vec3 n = normalize(normal_there);
	// Which way the picture lies on it.
	vec3 px = dFdx(place);
	vec3 py = dFdy(place);
	vec2 ux = dFdx(UV);
	vec2 uy = dFdy(UV);
	vec3 a = cross(py, n);
	vec3 b = cross(n, px);
	vec3 t = a * ux.x + b * uy.x;
	vec3 u = a * ux.y + b * uy.y;
	float s = inversesqrt(max(max(dot(t, t), dot(u, u)), 1e-12));
	vec3 bump = texture(ways, UV).xyz * 2.0 - 1.0;
	bump.z = sqrt(max(1.0 - dot(bump.xy, bump.xy), 0.0));
	n = normalize(t * s * bump.x + u * s * -bump.y + n * bump.z);
	vec3 c = texture(colours, UV).rgb * COLOR.rgb * strength;  // the light that the shape lets in is in the picture
	c *= mix(0.45, 1.0, smoothstep(wet_to * 0.4, wet_to + 0.01, place.y));
	ALBEDO = hazy(c * (sun_colour * clamp(dot(n, sun), 0.0, 1.0) + all_around(n)), length(place - eye_place), place.y);
}
