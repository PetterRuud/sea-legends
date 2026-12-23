shader_type spatial;
render_mode ambient_light_disabled, unshaded, fog_disabled, cull_back, blend_mix, depth_draw_never, shadows_disabled;
// Ropes. The ones too thin to see get as wide as a pixel, and paler instead, or they would flicker.

#include "res://shaders/ship.gdshaderinc"

uniform vec3 colour : source_color = vec3(0.17, 0.13, 0.10);
const float ROPE = 0.045;  // see art/ships.py

varying float lost;
varying float much;

void vertex() {
	lost = COLOR.r;
	vec3 middle = VERTEX - NORMAL * ROPE;
	spot = spot_of((MODEL_MATRIX * vec4(middle, 1.0)).xyz);
	float pixel = away * nearness(spot.z) / FOCUS * canvas.y / VIEWPORT_SIZE.y;
	float radius = max(ROPE, 0.62 * pixel);
	much = min(ROPE / radius * 1.25, 1.0);
	VERTEX = middle + NORMAL * radius;
	spot = spot_of((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
	inside = VERTEX;
	POSITION = seen(spot, sign(PROJECTION_MATRIX[1][1]));
}

void fragment() {
	vec2 c = on_canvas(FRAGCOORD.xy, VIEWPORT_SIZE);
	if (lost < 0.995 && lost <= damage + 0.01 || above_water(c, spot, false) < 0.0 || covered(c)) {
		discard;
	}
	vec3 up = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	ALBEDO = colour * (all_around(up) + sun_colour * 0.35 + lamplight(up)) * (1.0 - haze) + haze_colour * haze;
	ALPHA = much;
}
