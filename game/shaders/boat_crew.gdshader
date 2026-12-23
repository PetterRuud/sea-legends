shader_type spatial;
render_mode ambient_light_disabled, specular_disabled, fog_disabled, cull_back;
// The people in a boat. How much light gets into the folds is in the picture already.
#include "res://shaders/boat.gdshaderinc"

uniform sampler2D colours : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D bumps : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;

void vertex() {
	spot = spot_of((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
	inside = VERTEX;
	eye_in = eye_from(MODEL_MATRIX);
	if (!IN_SHADOW_PASS) {
		POSITION = seen(spot, sign(PROJECTION_MATRIX[1][1]));
	}
}

void fragment() {
	if (!IN_SHADOW_PASS) {
		vec2 c = on_canvas(FRAGCOORD.xy, VIEWPORT_SIZE);
		if (covered(c) || behind_the_side()) {
			discard;
		}
	}
	ALBEDO = texture(colours, UV).rgb;
	vec3 bump = texture(bumps, UV).rgb * 2.0 - 1.0;
	NORMAL_MAP = texture(bumps, UV).rgb;
	vec3 up = normalize((INV_VIEW_MATRIX * vec4(normalize(TANGENT * bump.x + BINORMAL * bump.y + NORMAL * max(bump.z, 0.2)), 0.0)).xyz);
	EMISSION = ALBEDO * (all_around(up) + lamplight(up)) * (1.0 - haze) + haze_colour * haze;
	ALBEDO *= 1.0 - haze;
}

void light() {
	DIFFUSE_LIGHT += clamp(dot(NORMAL, LIGHT) * 0.92 + 0.08, 0.0, 1.0) * ATTENUATION * sun_colour;
}
