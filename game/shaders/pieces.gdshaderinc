// What swims on the water, see new_pieces.gd: many of one kind at once. Each has a transform whose place is no place, but: across, how far away, and
// among the ships its order and, behind the point, how near it is among the parts of that ship. INSTANCE_CUSTOM: 1 when it swims, 0 in the air; how high
// it is, in metres above the water as it is without waves, or, when it swims, above where it floats; a number of its own; how the order changes with
// each metre towards the viewer.

#define MANY
#include "res://shaders/ship.gdshaderinc"

uniform vec3 sunward = vec3(0.0, 1.0, 0.0);  // the way to the sun: right, up, ahead of the viewer
uniform vec4 fires[4];  // light of shots and fires, from the eye: right, above the water, ahead; how strong

varying vec3 from_eye;  // right, above the water, ahead
varying flat vec2 turned;  // of the way to it from straight ahead: cosine and sine
varying flat vec2 leaning;  // how the water rises there, to the right and away
varying flat float order_a_metre;

vec3 to_eye(vec3 v) {
	return vec3(v.x * turned.x + v.z * turned.y, v.y, v.z * turned.x - v.x * turned.y);
}

float waves_here(vec2 there) {
	return land_on ? left_of_waves(depth_of_water(there, 2.0)) : 1.0;
}

// To be done first in vertex(), where alone varyings can be set.
#define BEGIN(origin, change) across = (origin).x; away = (origin).y; ordered = floor((origin).z); order_a_metre = change; turned = normalize(vec2(FOCUS, across)); vec2 there = away * (across / FOCUS * rightward + forward); vec3 sea = surface(eye_at + there) * RISE * waves_here(there); water = sea.x; leaning = vec2(dot(sea.yz, rightward * turned.x - forward * turned.y), dot(sea.yz, rightward * turned.y + forward * turned.x));
// And last.
#define END(p, order) spot = p; from_eye = to_eye(p) + vec3(across / FOCUS * away, water, away); POSITION = placed(p, order, sign(PROJECTION_MATRIX[1][1]));

vec4 placed(vec3 p, float order, float up) {
	vec4 r = seen(p, up);
	r.z = r.w * (order - p.z * order_a_metre) / ships;
	return r;
}

// How deep the water is over this place; the piece is seen through it.
float under_water(vec2 c, vec3 p) {
	float z = away * nearness(p.z);
	return sea_at(eye_at + z * (c.x / FOCUS * rightward + forward)) * RISE - water - p.y;
}

vec3 light_on(vec3 normal) {
	vec3 r = all_around(normal) + sun_colour * max(dot(normal, sunward), 0.0);
	if (lit_by_fire) {
		for (int k = 0; k < 4; k++) {
			vec3 way = fires[k].xyz - from_eye;
			float d = max(length(way), 0.01);
			r += fires[k].w * (0.3 + 0.7 * max(dot(normal, way / d), 0.0)) / (1.0 + d * d * 0.04) * vec3(1.0, 0.45, 0.12);
		}
	}
	return r;
}

float haze_here() {
	return (1.0 - exp(-away / 5000.0)) * 0.75;
}
