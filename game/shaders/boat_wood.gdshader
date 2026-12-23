shader_type spatial;
render_mode ambient_light_disabled, specular_disabled, fog_disabled, cull_back;
// The wood of a boat and its oars. Red: how much light gets there, green: how light this plank is, blue: 1 inside, where water does not show.
#include "res://shaders/boat.gdshaderinc"

uniform sampler2D colours : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D bumps : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 stain : source_color = vec3(1.0);
uniform float strength = 1.0;
uniform float worn = 0.0;  // how much the edges and what is stepped on are rubbed pale

void vertex() {
	spot = spot_of((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
	inside = VERTEX;
	eye_in = eye_from(MODEL_MATRIX);
	if (!IN_SHADOW_PASS) {
		POSITION = seen(spot, sign(PROJECTION_MATRIX[1][1]));
	}
}

void fragment() {
	float free = 1.0;
	if (!IN_SHADOW_PASS) {
		vec2 c = on_canvas(FRAGCOORD.xy, VIEWPORT_SIZE);
		free = COLOR.b > 0.5 ? 9.0 : above_water(c, spot, false);
		if (free < 0.0 || covered(c) || COLOR.b > 0.5 && behind_the_side()) {
			discard;
		}
	}
	vec3 own = texture(colours, UV).rgb;
	vec3 c = own * stain * strength * (0.62 + 0.76 * COLOR.g);
	float n = cloudlet(inside * vec3(2.0, 7.0, 1.6)) * 0.6 + cloudlet(inside * vec3(7.0, 19.0, 5.0)) * 0.4;
	c = mix(c, vec3(dot(c, vec3(0.3, 0.55, 0.15))) * vec3(1.55, 1.42, 1.25), worn * smoothstep(0.45, 0.9, n + 0.35 * (COLOR.g - 0.5)) * 0.8);
	if (COLOR.b < 0.5) {  // wet at the water, and dirty a little above it
		c *= mix(0.42, 1.0, smoothstep(0.02, 0.10 + 0.22 * n, free));
	}
	ALBEDO = c;
	vec3 bump = texture(bumps, UV).rgb * 2.0 - 1.0;
	NORMAL_MAP = texture(bumps, UV).rgb;
	vec3 up = normalize((INV_VIEW_MATRIX * vec4(normalize(TANGENT * bump.x + BINORMAL * bump.y + NORMAL * max(bump.z, 0.2)), 0.0)).xyz);
	EMISSION = ALBEDO * (all_around(up) * COLOR.r + lamplight(up)) * (1.0 - haze) + haze_colour * haze;
	ALBEDO *= (1.0 - haze) * smoothstep(0.0, 0.45, COLOR.r);
}

void light() {
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * ATTENUATION * sun_colour;
}
