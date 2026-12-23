// What all parts of the new land share, see new_land.gd: how it is seen, which is as the ships are, and its light. Metres from the north-western corner of the
// map and above the sea; x to the east, y up, z to the south.

uniform vec3 eye_place;
uniform vec2 forward = vec2(0.0, -1.0);  // x and z
uniform float horizon = 259.0;  // in the units of the picture: 2x2.4 is one pixel of the original
uniform float roll = 0.0;  // of the picture, in units for each unit to the right
uniform vec2 canvas = vec2(1152.0, 480.0);

// Light, as numbers and not as the screen shows them.
uniform vec3 sun = vec3(0.3, 0.8, 0.3);
uniform vec3 sun_colour = vec3(0.8);
uniform vec3 light_up = vec3(0.3);
uniform vec3 light_side = vec3(0.35);
uniform vec3 light_down = vec3(0.1);
uniform vec3 haze_colour = vec3(0.4, 0.5, 0.6);
uniform float haze_far = 9000.0;
uniform float haze_most = 0.85;

const float FOCUS = 320.0;
const float NEAR = 0.5;

// up is 1 or -1, as this system counts the lines of the picture.
vec4 seen(vec3 place, float up) {
	vec3 p = place - eye_place;
	float ahead = dot(p.xz, forward);
	float side = dot(p.xz, vec2(-forward.y, forward.x));
	float line = horizon * ahead - FOCUS * p.y - roll * FOCUS * side;
	return vec4(2.0 * FOCUS * side / canvas.x, up * (ahead - 2.0 * line / canvas.y), NEAR, ahead);
}

vec3 all_around(vec3 normal) {
	return normal.y > 0.0 ? mix(light_side, light_up, normal.y) : mix(light_side, light_down, -normal.y);
}

vec3 hazy(vec3 c, float away, float high) {
	return mix(c, haze_colour, (1.0 - exp(-away / haze_far)) * haze_most * mix(1.0, 0.72, smoothstep(0.0, 900.0, high)));
}

// How far away it is, for the ships and the smoke behind it, see covered() in ship.gdshaderinc. In hundreds of metres; 0 is no land.
vec3 far_as_colour(vec3 place) {
	return vec3(max(dot(place.xz - eye_place.xz, forward), 1.0) * 0.01);
}

float number(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float smooth_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = p - i;
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(number(i), number(i + vec2(1.0, 0.0)), f.x), mix(number(i + vec2(0.0, 1.0)), number(i + 1.0), f.x), f.y);
}

float cloudy(vec2 p) {
	return smooth_noise(p) * 0.5 + smooth_noise(p * 2.1 + 7.0) * 0.27 + smooth_noise(p * 4.3 + 3.0) * 0.15 + smooth_noise(p * 8.7 + 9.0) * 0.08;
}
