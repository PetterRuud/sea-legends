shader_type canvas_item;
// The sky of a sea battle: clouds from pictures of the whole horizon, colours by the hour, sun, moon, stars and lightning.

#include "res://shaders/sky.gdshaderinc"

uniform float heading = 0.0;  // turns from north over east
uniform float horizon = 108.0;  // line of the picture, in the middle
uniform float roll = 0.0;  // lines at the sides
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

void fragment() {
	vec2 pixel = UV * picture;
	float side = (pixel.x - picture.x * 0.5) / 160.0;
	float line = pixel.y + roll * side - horizon;
	float angle = heading * TURN;
	vec3 way = normalize(vec3(sin(angle) + cos(angle) * side, max(-line, 0.0) / 133.33, cos(angle) - sin(angle) * side));
	vec3 c = sky(way, 0.0);
	float cover = textureLod(clouds, vec2(atan(way.x, way.z) / TURN, 1.0 - clamp(asin(way.y) / (TURN / 8.0), 0.002, 0.998)), 0.0).r;
	float open = 1.0 - smoothstep(0.0, 0.75, cover);
	if (stars > 0.0) {
		vec2 grid = vec2(atan(way.x, way.z), asin(way.y)) * 60.0;
		vec2 cell = floor(grid);
		float h = hash(cell + 7.0);
		vec2 place = 0.2 + 0.6 * vec2(hash(cell + 1.3), hash(cell + 9.1));
		float far = length(fract(grid) - place) / max(length(fwidth(way)) * 33.0, 0.035);  // not of the grid, which jumps in the south
		c += step(0.8, h) * exp(-far * far) * (0.25 + 0.75 * hash(cell + 4.0)) * (0.8 + 0.2 * sin(TIME * (1.0 + 3.0 * h) + h * 90.0)) * stars * open * smoothstep(0.02, 0.2, way.y);
	}
	// Round on the screen, also far from the middle, where everything else is drawn out.
	vec3 ahead = vec3(sin(angle), 0.0, cos(angle));
	float before = dot(sun, ahead);
	vec2 off = vec2(side, -line / 133.33) - vec2(dot(sun, vec3(ahead.z, 0.0, -ahead.x)), sun.y) / max(before, 0.05);
	float apart = before > 0.05 ? length(off) : 9.0;
	float radius = mix(0.022, 0.034, moon);
	float edge = max(fwidth(apart), 0.0008);
	vec3 face = disc;
	if (moon > 0.0) {
		vec2 spot = off / radius;
		face *= 0.86 + 0.14 * sin(spot.x * 3.1 + 1.0) * sin(spot.y * 2.7 + 0.5) - 0.1 * smoothstep(0.5, 0.0, length(spot - vec2(0.3, 0.2)));
	}
	float seen = mix(open, 1.0, 0.12);
	c = mix(c, max(c, face), (1.0 - smoothstep(radius - edge, radius + edge, apart)) * seen * step(0.001, dot(disc, vec3(1.0))));
	c += disc * (exp(-apart * 16.0) * 0.35 + exp(-apart * 4.0) * 0.12) * mix(0.4, 1.0, open);
	if (bolt > 0.0) {
		float x = (fract(atan(way.x, way.z) / TURN - flash_at + 0.5) - 0.5) * TURN;
		float up = asin(way.y);
		float ceiling = 0.36;
		float d = bolt_at(x, up, seed);
		float w = max(fwidth(x), 0.0012);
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
	COLOR = vec4(finished(c, FRAGCOORD.xy), free(pixel));
}
