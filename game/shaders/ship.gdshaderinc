// What all parts of a new ship share, see new_ships.gd. A ship is seen as the original shows it: as if one looked straight at it, wherever it is in the
// picture, so POSITION is written here. The camera is only there for the light and the shadows. Metres; x to the east, y up, z to the south.

#include "res://shaders/waves.gdshaderinc"

uniform vec3 slot;  // where this ship stands in its world
uniform vec2 sight = vec2(0.0, -1.0);  // the way from the eye to it, x and z
#ifdef MANY  // of one kind are drawn at once, and each has its own
varying flat float across;
varying flat float away;
varying flat float water;
varying flat float ordered;
#else
uniform float across = 0.0;  // from the middle of the view, in the units of the picture: 2x2.4 is one pixel of the original
uniform float away = 100.0;
uniform float water = 0.0;  // how high the sea is there
uniform float ordered = 0.0;  // which one it is, from far to near
#endif
uniform float nearest = 70.0;  // what is nearer is seen as if it were this far away, only larger
uniform float eye = 8.0;
uniform float horizon = 259.0;  // in the same units
uniform float roll = 0.0;  // of the picture, in units for each unit to the right
uniform vec2 canvas = vec2(1152.0, 480.0);
uniform float ships = 1.0;
uniform float damage = 0.0;  // 0 none, 1 the worst

// Where the sea is, to cut the ship off at the water: the eye among the heights, and one metre to the right and forward.
uniform vec2 rightward;
uniform vec2 forward;

uniform sampler2D rest : repeat_disable, filter_nearest;  // see NewSky
uniform vec2 picture = vec2(576.0, 200.0);
uniform bool all_free = false;  // nothing of the original is in it
uniform float highest = 255.0;  // of the heights of the sea
uniform sampler2D land_far : repeat_disable, filter_nearest;  // how far away the new land is, in hundreds of metres, 0 where there is none

// Light, as numbers and not as the screen shows them.
uniform vec3 sun_colour = vec3(0.8);
uniform vec3 light_up = vec3(0.3);
uniform vec3 light_side = vec3(0.35);
uniform vec3 light_down = vec3(0.1);
uniform vec3 haze_colour = vec3(0.4, 0.5, 0.6);
uniform float haze = 0.0;
uniform vec3 lamps[3];  // where they are in the ship
uniform float lamp_light = 0.0;
uniform vec4 bursts[4];  // light of shots and fires, from the ship's place: right, up, away; how strong
uniform bool lit_by_fire = false;

const float FOCUS = 320.0;

varying vec3 spot;  // from the ship's place: right, up, away
varying vec3 inside;  // in the ship

float number(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float cloudlet(vec3 p) {
	vec3 i = floor(p);
	vec3 f = p - i;
	f = f * f * (3.0 - 2.0 * f);
	vec2 a = i.xy + i.z * 37.0;
	vec2 b = a + 37.0;
	float n = mix(mix(number(a), number(a + vec2(1.0, 0.0)), f.x), mix(number(a + vec2(0.0, 1.0)), number(a + 1.0), f.x), f.y);
	float m = mix(mix(number(b), number(b + vec2(1.0, 0.0)), f.x), mix(number(b + vec2(0.0, 1.0)), number(b + 1.0), f.x), f.y);
	return mix(n, m, f.z);
}

vec3 spot_of(vec3 world) {
	vec3 p = world - slot;
	return vec3(dot(p.xz, vec2(-sight.y, sight.x)), p.y, dot(p.xz, sight));
}

float nearness(float back) {
	return 1.0 + back / max(away, nearest);
}

// up is 1 or -1, as this system counts the lines of the picture.
vec4 seen(vec3 p, float up) {
	float w = nearness(p.z);
	vec2 c = vec2(across + FOCUS * p.x / (away * w), horizon + FOCUS * (eye - water - p.y) / (away * w));
	c.y -= roll * c.x;
	// Each ship has a part of the depth of its own.
	float depth = (ordered * w + (1.0 - 0.5 * w) / 1.7) / ships;
	return vec4(2.0 * c.x / canvas.x * w, up * (1.0 - 2.0 * c.y / canvas.y) * w, depth, w);
}

vec2 on_canvas(vec2 fragment, vec2 size) {
	return vec2(fragment.x / size.x - 0.5, fragment.y / size.y) * canvas;
}

// Whether land or something of the original is in front.
bool covered(vec2 c) {
	if (land_on) {
		float land = textureLod(land_far, vec2(c.x / canvas.x + 0.5, c.y / canvas.y), 0.0).r * 100.0;
		if (land > 0.0 && land < away - 4.0) {
			return true;
		}
	}
	if (all_free) {
		return false;
	}
	vec2 p = vec2(c.x + 0.5 * canvas.x, c.y) / vec2(2.0, 2.4) - 0.5;
	vec2 o = floor(p);
	vec2 f = p - o;
	f = f * f * (3.0 - 2.0 * f);
	ivec2 i = ivec2(o);
	ivec2 last = ivec2(picture) - 1;
	vec4 there;
	for (int k = 0; k < 4; k++) {
		float v = floor(texelFetch(rest, clamp(i + ivec2(k & 1, k >> 1), ivec2(0), last), 0).r * 255.0 + 0.5);
		there[k] = v > 254.5 || v > 100.0 && 254.0 - v > ordered + 0.5 ? 1.0 : 0.0;
	}
	return mix(mix(there.x, there.y, f.x), mix(there.z, there.w, f.x), f.y) > 0.5;
}

// How high above the water this place is; below 0 if the sea is in front of it. As in the original, which draws the sea twice as far away as the ships,
// only waves nearer than half the way hide them, or one would often not see the hull of a ship close by.
float above_water(vec2 c, vec3 p, bool on_it) {
	float height = water + p.y;
	if (height > 6.0) {
		return 9.0;
	}
	float line = c.y + roll * c.x - horizon;
	float side = c.x / FOCUS;
	float z = away * nearness(p.z);
	float free = on_it ? 9.0 : height - sea_at(eye_at + z * (side * rightward + forward)) * RISE;
	for (int k = 0; k < 6; k++) {
		float nearer = z * 0.5 - float(k) * 11.0;
		if (nearer < 3.0) {
			break;
		}
		float ray = eye - nearer * line / FOCUS;
		if (ray - highest * RISE < free) {  // or no wave comes near it
			free = min(free, ray - sea_at(eye_at + nearer * (side * rightward + forward)) * RISE);
		}
	}
	return free;
}

vec3 all_around(vec3 normal) {
	return normal.y > 0.0 ? mix(light_side, light_up, normal.y) : mix(light_side, light_down, -normal.y);
}

vec3 firelight(vec3 normal) {
	float r = 0.0;
	if (lit_by_fire) {
		vec3 n = vec3(dot(normal.xz, vec2(-sight.y, sight.x)), normal.y, dot(normal.xz, sight));
		for (int k = 0; k < 4; k++) {
			vec3 way = bursts[k].xyz - spot;
			float d = max(length(way), 0.01);
			r += bursts[k].w * (0.3 + 0.7 * max(dot(n, way / d), 0.0)) / (1.0 + d * d * 0.04);
		}
	}
	return r * vec3(1.0, 0.45, 0.12);
}

vec3 lamplight(vec3 normal) {
	vec3 r = vec3(0.0);
	if (lamp_light > 0.0) {
		for (int k = 0; k < 3; k++) {
			vec3 way = lamps[k] - inside;
			float d = length(way);
			r += (0.35 + 0.65 * max(dot(normal, way / d), 0.0)) / (1.0 + d * d * 1.1);
		}
	}
	return r * lamp_light * vec3(1.0, 0.42, 0.10) + firelight(normal);
}
