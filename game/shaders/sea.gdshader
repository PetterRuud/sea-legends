shader_type canvas_item;
// The sea of a battle. Its big waves are the original's: the same map of heights seen from the same place, so ships ride on them as before. The mesh is a
// grid from far to near; UV.x is across the picture and UV.y how far down. Small waves, light and foam are made here.

#include "res://shaders/sky.gdshaderinc"
#include "res://shaders/waves.gdshaderinc"

uniform vec2 left_end;  // from the eye to both ends of a strip, at distance 1
uniform vec2 right_end;
uniform vec2 world;  // the eye in the whole sea, in places, for the small waves
uniform float eye = 560.0;
uniform float focus_lines = 240.0;
uniform float horizon = 108.0;
uniform float roll = 0.0;
uniform float swell = 1.0;
uniform float rough = 1.0;

uniform vec3 deep = vec3(0.04, 0.17, 0.31);
uniform vec3 mid = vec3(0.12, 0.36, 0.55);
uniform vec3 shallow = vec3(0.27, 0.63, 0.67);
uniform vec3 glint = vec3(0.98, 0.92, 0.84);
uniform vec3 foam_colour = vec3(0.91, 0.94, 0.96);
uniform vec3 far_colour = vec3(0.51, 0.67, 0.8);
uniform float slope_from = 0.55;
uniform float slope_range = 0.45;
uniform float shining = 0.55;
uniform float gloss = 260.0;
uniform float foam_from = 0.8;

// Length and height in metres, direction, and where it begins.
const vec4 WAVES[12] = { vec4(64.0, 0.7040, 0.361, 5.468), vec4(41.0, 0.4920, -0.047, 5.769), vec4(27.0, 0.3240, 0.944, 3.842),
	vec4(17.0, 0.2210, 0.433, 3.256), vec4(11.0, 0.1430, -0.402, 1.179), vec4(7.3, 0.0949, 0.590, 4.637),
	vec4(4.7, 0.0611, 0.121, 0.994), vec4(3.1, 0.0372, 1.490, 1.721), vec4(2.0, 0.0240, -0.143, 1.859),
	vec4(1.3, 0.0156, 0.664, 3.641), vec4(0.83, 0.0091, 1.150, 1.669), vec4(0.55, 0.0055, 0.092, 1.593) };

varying vec2 place;  // of the map, from the eye
varying float distance_now;
varying vec2 pixel;

// Where the ground is near.
uniform vec3 clear_water : source_color = vec3(0.275, 0.769, 0.737);
uniform float clear_to = 4.5;  // metres of water through which one sees the ground
uniform float clear_much = 0.85;

float smooth_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = p - i;
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + 1.0), f.x), f.y);
}

// Noise of five sizes; what is smaller than a pixel is left out.
float cloudy(vec2 p, float pixel_size) {
	float r = 0.5;
	float much = 0.55;
	for (int i = 0; i < 5; i++) {
		r += (smooth_noise(p) - 0.5) * much * exp(-pow(1.5 * pixel_size, 2.0));
		p = mat2(vec2(1.6, 1.2), vec2(-1.2, 1.6)) * p + 5.3;
		pixel_size *= 2.0;
		much *= 0.55;
	}
	return r;
}

void vertex() {
	float down = pow(UV.y, 1.5) * 2.4 * (picture.y - horizon) + 0.02;  // lines below the horizon, for a flat sea
	float d = focus_lines * eye / (78.0 * down);
	place = mix(left_end, right_end, UV.x) * d;
	distance_now = d;
	float h = sea_at(eye_at + place) * swell;
	pixel.x = UV.x * picture.x;
	pixel.y = horizon + down * (1.0 - 40.0 * h / eye) - roll * (pixel.x - picture.x * 0.5) / 160.0;
	VERTEX = pixel * vec2(2.0, 2.4);
}

void fragment() {
	float side = (pixel.x - picture.x * 0.5) / 160.0;
	float depth = land_on ? depth_of_water(place, max(log2(max(length(fwidth(place)), 1e-4) * 0.5), 0.0)) : 17.0;
	float waves_left = left_of_waves(depth);
	vec3 big = surface(eye_at + place) * swell * waves_left;
	vec2 p = (world + place) * METRES;
	float far = length(place) * METRES;
	// How large a pixel of the screen is on the water; waves smaller than that are left out.
	float line = max(pixel.y + roll * side - horizon, 0.03);
	float lines = max(fwidth(pixel.y), 0.05);
	float grain = far * lines / line;
	vec2 slope = big.yz * RISE / METRES;
	float hidden = 0.0;  // how steep the waves are that were left out
	float crest = 0.0;
	float h = 0.0;
	for (int i = 0; i < 12; i++) {
		vec4 w = WAVES[i];
		float k = TURN / w.x;
		vec2 dir = vec2(sin(w.z), cos(w.z));
		float q = dot(p, dir) * k + w.w - TIME * sqrt(9.8 * k) * 0.8 + 0.7 * sin((p.x * dir.y - p.y * dir.x) * k * 0.31 + w.w * 3.0);
		float fade = exp(-pow(3.0 * grain / w.x, 2.0));
		float e = exp(sin(q) - 1.0) * fade;
		h += w.y * 2.0 * (e - 0.45 * fade);
		hidden += pow(w.y * k * rough, 2.0) * (1.0 - fade * fade);
		slope += w.y * 2.0 * e * cos(q) * k * dir * rough;
		crest += i > 1 && i < 8 ? (e + 0.466 * (1.0 - fade)) / 6.0 : 0.0;
	}
	slope *= mix(0.45, 1.0, waves_left);
	// The map is laid out like a map: its y goes south.
	vec3 normal = normalize(vec3(-slope.x, 1.0, slope.y));
	vec3 view = normalize(vec3(-place.x, length(place) * line / 133.33 / sqrt(1.0 + side * side), place.y));
	// One never sees the back of a wave, and of many small ones mostly the sides that are turned here.
	float facing = dot(normal, view);
	facing = min(0.5 * (facing + sqrt(facing * facing + 0.006 + 0.8 * hidden)), 1.0);
	float mirror = 0.02 + 0.98 * pow(1.0 - facing, 5.0);
	float near = exp(-far / 900.0);
	mirror = mirror * 0.62 * near + min(mirror, 0.5) * (1.0 - near);
	vec3 bounce = 2.0 * facing * normal - view;
	// Many small waves mirror a tall piece of the sky, mixed.
	bounce.y = 0.5 * (bounce.y + sqrt(bounce.y * bounce.y + 0.004 + hidden));
	float blur = clamp(0.5 * log2(hidden + 1e-5) + 9.5, 3.0, 6.0);
	vec3 reflected = sky(normalize(bounce), blur);
	float towards = clamp((dot(normal, sun) - slope_from) / slope_range, 0.0, 1.0);
	float lift = clamp(h / 0.9 + 0.5 + (big.x - 1.6) * 0.18, 0.0, 1.0);
	vec3 body = mix(deep, mid, towards);
	body += (shallow - body) * clamp((lift - 0.35) * 1.1 * towards * (1.0 - facing * 0.6), 0.0, 1.0) * 0.55;
	if (depth < 16.0) {
		float seen_through = exp(-max(depth, 0.0) / clear_to) * clear_much;
		vec3 light_water = clear_water * mix(vec3(dot(far_colour, vec3(0.333))), far_colour, 0.35) * 1.45 * (0.8 + 0.4 * towards);
		// Weed and stones on the ground here and there.
		light_water *= mix(1.0, 0.62, smoothstep(0.52, 0.62, cloudy(p / 60.0, grain / 60.0)) * smoothstep(0.8, 3.0, depth));
		body = mix(body, light_water, seen_through);
		mirror *= mix(1.0, 0.75, seen_through);
	}
	vec3 c = mix(body, reflected, mirror);
	float spark = pow(clamp(dot(normal, normalize(view + sun)), 0.0, 1.0), gloss);
	c += glint * spark * shining;
	// Foam lies on the steepest crests, torn, with threads of it behind them.
	float white = crest + max(big.x - 3.0, 0.0) * 0.02 - foam_from;
	if (white > -0.12) {
		vec2 torn = p + 0.35 * vec2(sin(p.y * 1.7 + TIME * 0.6), sin(p.x * 1.3 - TIME * 0.5));
		float patches = cloudy(torn * 0.45 + 3.0, grain * 0.45);
		float threads = 1.0 - abs(2.0 * cloudy(torn * 0.8 + 17.0, grain * 0.8) - 1.0);
		float foam = smoothstep(0.0, 0.16, white + (patches - 0.5) * 0.35) * (0.45 + 0.55 * smoothstep(0.6, 0.95, threads));
		foam += 0.35 * smoothstep(0.82, 1.0, threads) * smoothstep(-0.12, 0.05, white + (patches - 0.5) * 0.3) * (1.0 - foam);
		c = mix(c, foam_colour, clamp(foam, 0.0, 1.0) * 0.85 * exp(-far / 500.0));
	}
	if (depth < 3.0) {
		// Breakers run ashore and die.
		float uneven = cloudy(p / 45.0 + 9.0, grain / 45.0) * 2.4 + cloudy(p / 9.0, grain / 9.0) * 0.5;
		float run = depth * 2.6 + TIME * 0.35 + uneven;
		float front = smoothstep(0.0, 0.10, fract(run)) * (1.0 - smoothstep(0.10, 0.55, fract(run)));
		float torn = 0.35 + 0.65 * smoothstep(0.35, 0.65, cloudy(p * 0.35 + vec2(0.0, TIME * 0.2), grain * 0.35));
		float alive = smoothstep(0.35, 0.6, cloudy(vec2(p.x + p.y, p.x - p.y) / 80.0 + floor(run) * 3.7, grain / 80.0));
		float breaker = front * torn * alive * (1.0 - smoothstep(0.9, 1.9, depth)) * smoothstep(-0.05, 0.15, depth);
		float edge = 1.0 - smoothstep(0.0, 0.22 + 0.12 * sin(TIME * 0.5 + uneven * 3.0), depth);
		c = mix(c, foam_colour, clamp(breaker + edge * 0.75 * torn, 0.0, 1.0) * exp(-far / 2500.0));
	}
	c = mix(c, far_colour, (1.0 - exp(-far / 5000.0)) * 0.75);
	c += flash * vec3(0.10, 0.11, 0.14);
	// The last of the sea goes over into the haze above it.
	COLOR = vec4(finished(c, FRAGCOORD.xy), free(pixel) * smoothstep(0.0, 1.2 * lines, line));
}
