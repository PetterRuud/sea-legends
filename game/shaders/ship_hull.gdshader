shader_type spatial;
render_mode ambient_light_disabled, specular_disabled, fog_disabled, cull_back;
// The hull of a new ship: the wood of the model, in the colours of its class.

#include "res://shaders/ship.gdshaderinc"

uniform sampler2D colours : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D bumps : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 stain : source_color = vec3(0.7, 0.42, 0.2);
uniform float stained = 0.6;  // how much of the model's own colours gives way to it
uniform float strength = 1.0;
uniform vec3 upper : source_color = vec3(0.2, 0.3, 0.6);  // paint between these two heights, 1 is the rail
uniform vec2 upper_at = vec2(9.0, 9.0);
uniform vec3 edge : source_color = vec3(0.7, 0.35, 0.1);  // the rail
uniform float edged = 0.0;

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
	vec3 own = texture(colours, UV).rgb;
	float grey = min(dot(own, vec3(0.3, 0.55, 0.15)), 0.35);  // the white paint of the bottom is not of these ships
	vec3 c = mix(own, stain * grey * 4.5, stained) * strength;
	float painted = smoothstep(upper_at.x - 0.02, upper_at.x + 0.02, high) * (1.0 - smoothstep(upper_at.y - 0.02, upper_at.y + 0.02, high));
	c = mix(c, upper * (0.25 + grey * 3.0), painted * 0.93);
	c = mix(c, edge * (0.35 + grey * 3.0), edged * smoothstep(0.90, 0.93, high) * (1.0 - smoothstep(1.0, 1.05, high)));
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
