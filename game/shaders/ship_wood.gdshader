shader_type spatial;
render_mode ambient_light_disabled, specular_disabled, fog_disabled, cull_back;
// Masts, yards and what else is of plain wood; with `glass` the panes of the lanterns.

#include "res://shaders/ship.gdshaderinc"

uniform vec3 colour : source_color = vec3(0.36, 0.23, 0.13);
uniform bool glass = false;

varying float lost;

void vertex() {
	vec4 world = MODEL_MATRIX * vec4(VERTEX, 1.0);
	spot = spot_of(world.xyz);
	inside = VERTEX;
	lost = COLOR.r;
	if (!IN_SHADOW_PASS) {
		POSITION = seen(spot, sign(PROJECTION_MATRIX[1][1]));
	}
}

void fragment() {
	if (lost < 0.995 && lost <= damage + 0.01) {
		discard;
	}
	if (!IN_SHADOW_PASS) {
		vec2 c = on_canvas(FRAGCOORD.xy, VIEWPORT_SIZE);
		if (above_water(c, spot, false) < 0.0 || covered(c)) {
			discard;
		}
	}
	ALBEDO = colour * (0.75 + 0.5 * cloudlet(inside * vec3(5.0, 1.2, 5.0)));
	vec3 up = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 more = glass ? vec3(4.0, 2.2, 0.7) * lamp_light : ALBEDO * lamplight(up);
	EMISSION = (ALBEDO * all_around(up) + more) * (1.0 - haze) + haze_colour * haze;
	ALBEDO *= 1.0 - haze;
}

void light() {
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * ATTENUATION * sun_colour;
}
