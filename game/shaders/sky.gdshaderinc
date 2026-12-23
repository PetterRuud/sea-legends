// What the sky and its reflection in the sea share, see new_sky.gd. Directions: x to the east, y up, z to the north.

uniform sampler2D clouds : repeat_enable, filter_linear_mipmap;  // how much, light from the sky, distance: 360 x 45 degrees, see art/sky.py
uniform sampler2D sun_light_a : repeat_enable, filter_linear_mipmap;  // the light on them, from the two places of the sun on either side of where it is
uniform sampler2D sun_light_b : repeat_enable, filter_linear_mipmap;
uniform vec3 channel_a = vec3(0.0, 1.0, 0.0);
uniform vec3 channel_b = vec3(1.0, 0.0, 0.0);
uniform float between = 0.0;
uniform sampler2D rest : repeat_disable, filter_nearest;  // the pixels of the picture that are not sky or sea
uniform vec2 picture = vec2(576.0, 200.0);

uniform vec3 top = vec3(0.15, 0.38, 0.7);
uniform vec3 low = vec3(0.67, 0.8, 0.89);
uniform float gradient = 3.2;
uniform float cloud_haze = 42.0;  // km
uniform vec3 cloud_sun = vec3(0.96, 0.91, 0.84);
uniform vec3 cloud_sky = vec3(0.44, 0.5, 0.59);
uniform vec3 sun = vec3(0.0, 0.7, -0.7);
uniform vec3 glow = vec3(0.0);  // around a low sun
uniform float flash = 0.0;  // of lightning
uniform float flash_at = 0.0;  // where, in turns from north over east
uniform float bright = 1.0;  // less while the picture fades

const float TURN = 6.2831853;

float hash(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

// The finished colour, with a little noise, or the slow changes of a dark sky would show as steps.
vec3 finished(vec3 c, vec2 where) {
	return clamp(c, 0.0, 1.0) * bright + (hash(where) - 0.5) / 170.0;
}

vec3 clear_sky(vec3 way) {
	float up = asin(clamp(way.y, 0.0, 1.0));
	vec3 c = top + (low - top) * exp(-up / 0.6283 * gradient);
	vec2 flat_sun = normalize(sun.xz + vec2(1e-4));
	float towards = dot(normalize(way.xz + vec2(1e-5)), flat_sun) * 0.5 + 0.5;
	return c + glow * pow(towards, 3.0) * exp(-up * 5.0);
}

vec3 sky(vec3 way, float blur) {
	float up = asin(clamp(way.y, 0.0, 1.0));
	vec3 c = clear_sky(way);
	vec2 at = vec2(atan(way.x, way.z) / TURN, 1.0 - clamp(up / (TURN / 8.0), 0.002, 0.998));
	// The derivative of the angle jumps at the north-south line, so the level is chosen here.
	vec4 shape = textureLod(clouds, at, blur);
	float light = mix(dot(textureLod(sun_light_a, at, blur).rgb, channel_a), dot(textureLod(sun_light_b, at, blur).rgb, channel_b), between) * 1.6;
	float haze = 1.0 - exp(-shape.b * 40.0 / cloud_haze);
	float apart = abs(fract(at.x - flash_at + 0.5) - 0.5) * 8.0;
	vec3 lit = light * cloud_sun + shape.g * cloud_sky + flash * exp(-apart * apart) * (0.25 + shape.g) * vec3(0.75, 0.8, 1.0);
	vec3 away = c + (low - c) * 0.6;  // what the farthest clouds fade to
	return c * (1.0 - shape.r) + lit * (1.0 - haze) + away * shape.r * haze;
}

// 1 where sky and sea may be painted. The edges of ships are a line instead of steps.
float free(vec2 pixel) {
	vec2 p = pixel - 0.5;
	vec2 o = floor(p);
	vec2 f = p - o;
	f = f * f * (3.0 - 2.0 * f);
	ivec2 last = ivec2(picture) - 1;
	ivec2 i = ivec2(o);
	float a = texelFetch(rest, clamp(i, ivec2(0), last), 0).r, b = texelFetch(rest, clamp(i + ivec2(1, 0), ivec2(0), last), 0).r;
	float c = texelFetch(rest, clamp(i + ivec2(0, 1), ivec2(0), last), 0).r, d = texelFetch(rest, clamp(i + ivec2(1, 1), ivec2(0), last), 0).r;
	float covered = mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
	return 1.0 - smoothstep(0.42, 0.58, covered);
}
