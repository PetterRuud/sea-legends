shader_type canvas_item;
// The sea of a battle. Its big waves are the original's: the same map of heights seen from the same place, so ships ride on them as before. The mesh is a
// grid from far to near; UV.x is across the picture and UV.y how far down. Small waves, light and foam are made here. It is drawn with fewer pixels
// across than the screen has, but for its farthest part, see NewSky: what is smaller than a line of the screen is left out, and that is many pixels wide.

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
uniform float nearer = 1.0;  // more when the eye is hardly above the waves: the grid has to go on so much nearer to it to reach the lower end of the picture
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

varying vec2 place;  // of the map, from the eye
varying float distance_now;
varying vec2 pixel;

// Where the ground is near.
instance uniform float across = 1.0;  // pixels of the screen in one of these
uniform vec3 clear_water = vec3(0.275, 0.769, 0.737);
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
	for (int i = 0; i < 5 && pixel_size < 1.75; i++) {
		r += (smooth_noise(p) - 0.5) * much * exp(-2.25 * pixel_size * pixel_size);
		p = mat2(vec2(1.6, 1.2), vec2(-1.2, 1.6)) * p + 5.3;
		pixel_size *= 2.0;
		much *= 0.55;
	}
	return r;
}

void vertex() {
	float down = pow(UV.y, 1.5) * 2.4 * (picture.y - horizon) + 0.02;  // lines below the horizon, for a flat sea
	float end = max(UV.y * 2.0 - 1.0, 0.0);
	down *= mix(1.0, nearer, end * end);
	float d = focus_lines * eye / (78.0 * down);
	place = mix(left_end, right_end, UV.x) * d;
	distance_now = d;
	float h = sea_at(eye_at + place) * swell;
	pixel.x = UV.x * picture.x;
	float high = 1.0 - 40.0 * h / eye;
	pixel.y = horizon + down * (UV.y < 1.0 ? high : max(high, 1.0)) - roll * (pixel.x - picture.x * 0.5) / 160.0;  // the last row: also from within a wave
	VERTEX = pixel * vec2(2.0, 2.4);
}

// Sine and cosine of turns, a little less exact and much faster.
float sine(float turns) {
	float t = fract(turns + 0.5) - 0.5;
	float y = t * (8.0 - 16.0 * abs(t));
	return y * (0.775 + 0.225 * abs(y));
}

// One of the small waves: length and height in metres, its way (radians for each metre), across it, where it begins, how fast it goes, and what it adds
// to the crests. One that is smaller than a pixel only makes the water rougher.
#define WAVE(long, tall, along, across, begins, speed, bends, crests) { \
	float f = 3.0 * grain / long; \
	float steep = tall * TURN / long; \
	if (f < 2.6) { \
		float fade = exp(-f * f); \
		float q = (dot(p, along) + begins - TIME * speed + 0.7 * sine((dot(p, across) + bends) / TURN)) / TURN; \
		float e = exp(sine(q) - 1.0) * fade; \
		h += tall * 2.0 * (e - 0.45 * fade); \
		hidden_steep += steep * steep * rough * rough * (1.0 - fade * fade); \
		slope += tall * 2.0 * rough * e * sine(q + 0.25) * along; \
		crest += crests * (e + 0.466 * (1.0 - fade)); \
	} else { \
		hidden_steep += steep * steep * rough * rough; \
		crest += crests * 0.466; \
	} \
}

// The last three: how much of the ground a pixel of the screen covers, as a level of the map of the ground; how large it is on the water in metres; and
// the line of the picture below the horizon of a flat sea.
vec3 water(float level, float grain, float line) {
	float side = (pixel.x - picture.x * 0.5) / 160.0;
	float depth = land_on ? depth_of_water(place, level) : 17.0;
	float waves_left = left_of_waves(depth);
	vec3 big = surface(eye_at + place) * swell * waves_left;
	vec2 p = (world + place) * METRES;
	float far = length(place) * METRES;
	vec2 slope = big.yz * RISE / METRES;
	float hidden_steep = 0.0;  // how steep the waves are that were left out
	float crest = 0.0;
	float h = 0.0;
	WAVE(64.0, 0.7040, vec2(0.0346763061, 0.0918468253), vec2(0.0284725159, -0.0107496549), 5.468, 0.784698770, 3.8376294, 0.0)
	WAVE(41.0, 0.4920, vec2(-0.00720002434, 0.153079190), vec2(0.0474545490, 0.00223200755), 5.769, 0.980394871, 4.7406294, 0.0)
	WAVE(27.0, 0.3240, vec2(0.188474798, 0.136497100), vec2(0.0423141011, -0.0584271873), 3.842, 1.20812279, 5.2428147, 1.0 / 6.0)
	WAVE(17.0, 0.2210, vec2(0.155082252, 0.335489219), vec2(0.104001658, -0.0480754982), 3.256, 1.52253925, 3.4848147, 1.0 / 6.0)
	WAVE(11.0, 0.1430, vec2(-0.223487009, 0.525662887), vec2(0.162955495, 0.0692809727), 1.179, 1.89276465, 3.5370000, 1.0 / 6.0)
	WAVE(7.3, 0.0949, vec2(0.478865671, 0.715199214), vec2(0.221711756, -0.148448358), 4.637, 2.32344036, 1.3446294, 1.0 / 6.0)
	WAVE(4.7, 0.0611, vec2(0.161364171, 1.32707348), vec2(0.411392777, -0.0500228931), 0.994, 2.89563642, 2.9820000, 1.0 / 6.0)
	WAVE(3.1, 0.0372, vec2(2.02022193, 0.163582625), vec2(0.0507106137, -0.626268799), 1.721, 3.56543162, 5.1630000, 1.0 / 6.0)
	WAVE(2.0, 0.0240, vec2(-0.447718202, 3.10952614), vec2(0.963953102, 0.138792643), 1.859, 4.43892657, 5.5770000, 0.0)
	WAVE(1.3, 0.0156, vec2(2.97857738, 3.80632200), vec2(1.17995982, -0.923358987), 3.641, 5.50581079, 4.6398147, 0.0)
	WAVE(0.83, 0.0091, vec2(6.90971683, 3.09229191), vec2(0.958610492, -2.14201222), 1.669, 6.89055038, 5.0070000, 0.0)
	WAVE(0.55, 0.0055, vec2(1.04952355, 11.3756611), vec2(3.52645494, -0.325352300), 1.593, 8.46470084, 4.7790000, 0.0)
	slope *= mix(0.45, 1.0, waves_left);
	// The map is laid out like a map: its y goes south.
	vec3 normal = normalize(vec3(-slope.x, 1.0, slope.y));
	vec3 view = normalize(vec3(-place.x, length(place) * line / 133.33 / sqrt(1.0 + side * side), place.y));
	// One never sees the back of a wave, and of many small ones mostly the sides that are turned here.
	float facing = dot(normal, view);
	facing = min(0.5 * (facing + sqrt(facing * facing + 0.006 + 0.8 * hidden_steep)), 1.0);
	float mirror = 1.0 - facing;
	mirror = 0.02 + 0.98 * mirror * mirror * mirror * mirror * mirror;
	float near = exp(-far / 900.0);
	mirror = mirror * 0.62 * near + min(mirror, 0.5) * (1.0 - near);
	vec3 bounce = 2.0 * facing * normal - view;
	// Many small waves mirror a tall piece of the sky, mixed.
	bounce.y = 0.5 * (bounce.y + sqrt(bounce.y * bounce.y + 0.004 + hidden_steep));
	float blur = clamp(0.5 * log2(hidden_steep + 1e-5) + 9.5, 3.0, 6.0);
	float cover;
	vec3 reflected = sky(normalize(bounce), blur, cover);
	float towards = clamp((dot(normal, sun) - slope_from) / slope_range, 0.0, 1.0);
	float lift = clamp(h / 0.9 + 0.5 + (big.x - 1.6) * 0.18, 0.0, 1.0);
	vec3 body = mix(deep, mid, towards);
	body += (shallow - body) * clamp((lift - 0.35) * 1.1 * towards * (1.0 - facing * 0.6), 0.0, 1.0) * 0.55;
	if (depth < 16.0) {
		float seen_through = exp(-max(depth, 0.0) / clear_to) * clear_much;
		vec3 light_water = clear_water * mix(vec3(dot(far_colour, vec3(0.333))), far_colour, 0.35) * 1.45 * (0.8 + 0.4 * towards);
		// Weed and stones on the ground here and there.
		if (depth > 0.8) {
			light_water *= mix(1.0, 0.62, smoothstep(0.52, 0.62, cloudy(p / 60.0, grain / 60.0)) * smoothstep(0.8, 3.0, depth));
		}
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
		float patches = cloudy(torn * 0.45 + 3.0, grain * 0.45) - 0.5;
		float much = smoothstep(0.0, 0.16, white + patches * 0.35);
		float behind = smoothstep(-0.12, 0.05, white + patches * 0.3);
		if (much + behind > 0.0) {
			float threads = 1.0 - abs(2.0 * cloudy(torn * 0.8 + 17.0, grain * 0.8) - 1.0);
			float foam = much * (0.45 + 0.55 * smoothstep(0.6, 0.95, threads));
			foam += 0.35 * smoothstep(0.82, 1.0, threads) * behind * (1.0 - foam);
			c = mix(c, foam_colour, clamp(foam, 0.0, 1.0) * 0.85 * exp(-far / 500.0));
		}
	}
	if (depth < 1.9) {
		// Breakers run ashore and die.
		float uneven = cloudy(p / 45.0 + 9.0, grain / 45.0) * 2.4 + cloudy(p / 9.0, grain / 9.0) * 0.5;
		float run = depth * 2.6 + TIME * 0.35 + uneven;
		float front = smoothstep(0.0, 0.10, fract(run)) * (1.0 - smoothstep(0.10, 0.55, fract(run))) * (1.0 - smoothstep(0.9, 1.9, depth)) * smoothstep(-0.05, 0.15, depth);
		float edge = 1.0 - smoothstep(0.0, 0.22 + 0.12 * sin(TIME * 0.5 + uneven * 3.0), depth);
		if (front + edge > 0.0) {
			float torn = 0.35 + 0.65 * smoothstep(0.35, 0.65, cloudy(p * 0.35 + vec2(0.0, TIME * 0.2), grain * 0.35));
			float alive = front > 0.0 ? smoothstep(0.35, 0.6, cloudy(vec2(p.x + p.y, p.x - p.y) / 80.0 + floor(run) * 3.7, grain / 80.0)) : 0.0;
			c = mix(c, foam_colour, clamp(front * torn * alive + edge * 0.75 * torn, 0.0, 1.0) * exp(-far / 2500.0));
		}
	}
	c = mix(c, far_colour, (1.0 - exp(-far / 5000.0)) * 0.75);
	return c + flash * vec3(0.10, 0.11, 0.14);
}

// Also what lies beside it is seen through it.
bool all_hidden() {
	vec2 step_right = vec2(dFdx(pixel.x), 0.0);
	return hidden(pixel) && (across == 1.0 || hidden(pixel - step_right * 1.3) && hidden(pixel + step_right * 1.3) && hidden(pixel - step_right * 0.65) && hidden(pixel + step_right * 0.65));
}

void fragment() {
	float line = max(pixel.y + roll * (pixel.x - picture.x * 0.5) / 160.0 - horizon, 0.03);
	float lines = max(fwidth(pixel.y), 0.05);
	float level = max(log2(max(length(abs(dFdx(place)) / across + abs(dFdy(place))), 1e-4) * 0.5), 0.0);
	if (all_hidden()) {
		COLOR = vec4(0.0);
	} else {
		// How large a pixel of the screen is on the water; waves smaller than that are left out.
		float grain = length(place) * METRES * lines / line;
		// The last of the sea goes over into the haze above it.
		COLOR = vec4(clamp(water(level, grain, line), 0.0, 1.0) * bright, smoothstep(0.0, 1.2 * lines, line));
		if (across == 1.0) {
			COLOR += vec4(vec3(noise(FRAGCOORD.xy)), 0.0);
			COLOR.a *= free(pixel);
		}
	}
}
