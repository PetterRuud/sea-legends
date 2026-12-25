shader_type canvas_item;
// The sky of a sea battle: clouds from pictures of the whole horizon, colours by the hour, sun, moon, stars and lightning.

#include "res://shaders/sky.gdshaderinc"

uniform float heading = 0.0;  // turns from north over east
uniform float horizon = 108.0;  // line of the picture, in the middle
uniform float roll = 0.0;  // lines at the sides
uniform float sea_to = 0.0;  // lines below the horizon to which the sea hides everything
uniform float goes_on = 10.0;  // lines below the horizon to which the colours still change, where the sea hides that; 0 without a sea
uniform vec2 pixel_size = vec2(2.0, 2.4);  // of the picture, on the canvas
uniform float stars = 0.0;
uniform vec3 disc = vec3(0.0);  // the sun or the moon itself
uniform float moon = 0.0;
uniform float bolt = 0.0;
uniform float seed = 0.0;

float line_noise(float x, float s) {
	float i = floor(x);
	return mix(hash(vec2(i, s)), hash(vec2(i + 1.0, s)), x - i) - 0.5;
}

float bolt_at(float x, float up, float s) {
	float way = line_noise(up * 9.0, s) * 0.09 + line_noise(up * 31.0, s + 3.0) * 0.03 + line_noise(up * 90.0, s + 7.0) * 0.01;
	return abs(x - way);
}

varying vec2 looks;  // where one looks: turns from north over east, and radians up, less than 0 below the horizon
varying vec3 clear;  // the sky without clouds; both change so slowly that the corners of a grid are enough

// off: from the sun, on the screen. The last three: how much these change from one pixel of the screen to the next; way is only there for stars and lightning.
vec3 painted(vec3 way, vec2 off, float apart, float way_changes, float apart_changes, float turn_changes) {
	float cover;
	vec3 c = clouded(clear, looks.x, max(looks.y, 0.0), 0.0, cover);
	float open = 1.0 - smoothstep(0.0, 0.75, cover);
	if (stars > 0.0) {
		vec2 grid = vec2(atan(way.x, way.z), asin(way.y)) * 60.0;
		vec2 cell = floor(grid);
		float h = hash(cell + 7.0);
		if (h >= 0.8) {
			vec2 place = 0.2 + 0.6 * vec2(hash(cell + 1.3), hash(cell + 9.1));
			float far = length(fract(grid) - place) / max(way_changes * 33.0, 0.035);  // not of the grid, which jumps in the south
			c += exp(-far * far) * (0.25 + 0.75 * hash(cell + 4.0)) * (0.8 + 0.2 * sin(TIME * (1.0 + 3.0 * h) + h * 90.0)) * stars * open * smoothstep(0.02, 0.2, way.y);
		}
	}
	float radius = mix(0.022, 0.034, moon);
	float edge = max(apart_changes, 0.0008);
	if (apart < radius + edge) {
		vec3 face = disc;
		if (moon > 0.0) {
			vec2 spot = off / radius;
			face *= 0.86 + 0.14 * sin(spot.x * 3.1 + 1.0) * sin(spot.y * 2.7 + 0.5) - 0.1 * (1.0 - smoothstep(0.0, 0.5, length(spot - vec2(0.3, 0.2))));
		}
		c = mix(c, max(c, face), (1.0 - smoothstep(radius - edge, radius + edge, apart)) * mix(open, 1.0, 0.12) * step(0.001, dot(disc, vec3(1.0))));
	}
	c += disc * (exp(-apart * 16.0) * 0.35 + exp(-apart * 4.0) * 0.12) * mix(0.4, 1.0, open);
	if (bolt > 0.0) {
		float x = (fract(atan(way.x, way.z) / TURN - flash_at + 0.5) - 0.5) * TURN;
		float up = asin(way.y);
		float ceiling = 0.36;
		float d = bolt_at(x, up, seed);
		float w = max(turn_changes, 0.0012);
		float shine = exp(-d * d / (w * w * 1.6)) + 0.22 * exp(-d * 45.0);
		for (float i = 1.0; i < 4.0; i++) {  // branches
			float from = 0.12 + 0.07 * i;
			float lean = (hash(vec2(seed, i)) - 0.5) * 1.6;
			float down = from - up;
			if (down > 0.0 && down < 0.11) {
				float e = bolt_at(x - lean * down, up, seed) + abs(line_noise(up * 50.0, seed + i)) * 0.015 * step(0.004, down);
				shine += (exp(-e * e / (w * w)) * 0.6 + 0.08 * exp(-e * 60.0)) * (1.0 - down / 0.11);
			}
		}
		c += vec3(0.85, 0.88, 1.0) * shine * bolt * (1.0 - smoothstep(ceiling - 0.05, ceiling, up));
	}
	return c;
}

void vertex() {
	vec2 pixel = UV * picture;
	VERTEX = pixel * pixel_size;
	float side = (pixel.x - picture.x * 0.5) / 160.0;
	float high = max(horizon - pixel.y - roll * side, -goes_on) / 133.33;
	looks = vec2(heading + atan(side) / TURN, atan(high / sqrt(1.0 + side * side)));
	float angle = heading * TURN;
	clear = clear_sky(vec3(sin(angle) + cos(angle) * side, high, cos(angle) - sin(angle) * side), looks.y);
}

void fragment() {
	vec2 pixel = UV * picture;
	float side = (pixel.x - picture.x * 0.5) / 160.0;
	float line = pixel.y + roll * side - horizon;
	float angle = heading * TURN;
	vec3 ahead = vec3(sin(angle), 0.0, cos(angle));
	// Round on the screen, also far from the middle, where everything else is drawn out.
	float before = dot(sun, ahead);
	vec2 off = vec2(side, -line / 133.33) - vec2(dot(sun, vec3(ahead.z, 0.0, -ahead.x)), sun.y) / max(before, 0.05);
	float apart = before > 0.05 ? length(off) : 9.0;
	float apart_changes = fwidth(apart);
	vec3 way = vec3(0.0);
	float way_changes = 0.0;
	float turn_changes = 0.0;
	if (stars > 0.0 || bolt > 0.0) {
		way = normalize(vec3(ahead.x + ahead.z * side, max(-line, 0.0) / 133.33, ahead.z - ahead.x * side));
		vec3 across = dFdx(way);
		vec3 down = dFdy(way);
		way_changes = length(abs(across) + abs(down));
		turn_changes = (abs(way.z * across.x - way.x * across.z) + abs(way.z * down.x - way.x * down.z)) / dot(way.xz, way.xz);
	}
	if (all_free && line > max(fwidth(line), 0.05) * 1.5 + 0.1 && line < sea_to || hidden(pixel)) {
		COLOR = vec4(0.0);
	} else {
		COLOR = vec4(finished(painted(way, off, apart, way_changes, apart_changes, turn_changes), FRAGCOORD.xy), free(pixel));
	}
}
