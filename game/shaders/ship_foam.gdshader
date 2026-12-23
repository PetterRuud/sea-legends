shader_type spatial;
render_mode unshaded, fog_disabled, cull_disabled, blend_mix, depth_draw_never, shadows_disabled;
// The foam around the hull, on the water.

#include "res://shaders/boat.gdshaderinc"

uniform vec3 colour = vec3(0.8, 0.85, 0.9);
uniform float speed = 0.6;
uniform float much = 1.0;
uniform bool of_boat = false;

varying vec3 world;

void vertex() {
	UV.y = 1.0 - UV.y;
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	spot = spot_of(world);
	float z = away * nearness(spot.z);
	float side = (across + FOCUS * spot.x / z) / FOCUS;
	spot.y = sea_at(eye_at + z * (side * rightward + forward)) * RISE - water;
	inside = vec3(VERTEX.x, spot.y, VERTEX.z);
	eye_in = eye_from(MODEL_MATRIX);
	POSITION = seen(spot, sign(PROJECTION_MATRIX[1][1]));
}

void fragment() {
	vec2 c = on_canvas(FRAGCOORD.xy, VIEWPORT_SIZE);
	if (above_water(c, spot, true) < 0.0 || covered(c) || of_boat && within() && !behind_the_side()) {
		discard;
	}
	vec3 p = vec3(UV.x * 0.7 + TIME * speed, UV.y * 2.2 - TIME * 0.25, TIME * 0.3);
	float n = cloudlet(p) * 0.5 + cloudlet(p * vec3(2.3, 3.0, 2.0) + 4.0) * 0.3 + cloudlet(p * vec3(6.0, 8.0, 3.0)) * 0.2;
	float off = clamp((UV.y - 0.333) / 0.667, 0.0, 1.0);
	float white = smoothstep(0.38 + 0.40 * off, 0.66 + 0.40 * off, n) * (1.0 - off * off);
	ALBEDO = colour;
	ALPHA = clamp(white, 0.0, 1.0) * 0.8 * (1.0 - haze) * much;
}
