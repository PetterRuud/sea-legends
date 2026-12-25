shader_type spatial;
render_mode ambient_light_disabled, specular_disabled, fog_disabled, cull_back;
// The hull of a new ship.

#include "res://shaders/ship.gdshaderinc"

uniform sampler2D colours : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D bumps : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float strength = 1.0;

varying float high;

void vertex() {
	vec4 world = MODEL_MATRIX * vec4(VERTEX, 1.0);
	spot = spot_of(world.xyz);
	inside = VERTEX;
	high = COLOR.g * 2.0;
	if (!IN_SHADOW_PASS) {
		POSITION = seen(spot, sign(PROJECTION_MATRIX[1][1]));
	}
}

void fragment() {
	float wet = 1.0;
	if (!IN_SHADOW_PASS) {
		vec2 c = on_canvas(FRAGCOORD.xy, VIEWPORT_SIZE);
		float free = above_water(c, spot, false);
		if (free < 0.0 || covered(c)) {
			discard;
		}
		wet = 0.5 + 0.5 * smoothstep(0.0, 0.9, free);
	}
	vec3 c = texture(colours, UV).rgb * strength;
	c *= mix(0.45, 1.0, smoothstep(0.02, 0.2, high));
	if (damage > 0.0) {
		float n = cloudlet(inside * 0.45) * 0.55 + cloudlet(inside * 1.3 + 9.0) * 0.3 + cloudlet(inside * 4.0 + 3.0) * 0.15;
		float burnt = smoothstep(0.66 - 0.24 * damage, 0.76 - 0.24 * damage, n);
		c *= 1.0 - 0.8 * burnt;
		c *= 1.0 - 0.95 * smoothstep(0.78 - 0.17 * damage, 0.80 - 0.17 * damage, n);
	}
	ALBEDO = c * wet;
	NORMAL_MAP = texture(bumps, UV).rgb;
	vec3 up = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	EMISSION = ALBEDO * (all_around(up) + lamplight(up)) * (1.0 - haze) + haze_colour * haze;
	ALBEDO *= 1.0 - haze;
}

void light() {
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * ATTENUATION * sun_colour;
}
