// The map of the heights of the big waves, which the sea and the ships in it share.

uniform sampler2D heights : repeat_enable, filter_nearest;  // 80x80 places
uniform vec2 eye_at;  // where the eye is among them
uniform float height_scale = 255.0;  // 1 when the map has the heights themselves
const float METRES = 16.2;  // in a place of the map, as large as it looks
const float RISE = 0.571;  // metres in one step of a height

// Smooth between the 16 places around p: value, and how it changes to the right and down.
vec3 surface(vec2 p) {
	vec2 o = floor(p);
	vec2 f = p - o;
	vec2 g = 1.0 - f;
	vec4 wx = vec4(g.x * g.x * g.x, 4.0 - 3.0 * f.x * f.x * (2.0 - f.x), 4.0 - 3.0 * g.x * g.x * (2.0 - g.x), f.x * f.x * f.x) / 6.0;
	vec4 wy = vec4(g.y * g.y * g.y, 4.0 - 3.0 * f.y * f.y * (2.0 - f.y), 4.0 - 3.0 * g.y * g.y * (2.0 - g.y), f.y * f.y * f.y) / 6.0;
	vec4 dx = vec4(-0.5 * g.x * g.x, f.x * (1.5 * f.x - 2.0), g.x * (2.0 - 1.5 * g.x), 0.5 * f.x * f.x);
	vec4 dy = vec4(-0.5 * g.y * g.y, f.y * (1.5 * f.y - 2.0), g.y * (2.0 - 1.5 * g.y), 0.5 * f.y * f.y);
	o -= 80.0 * floor(o / 80.0);
	mat4 rows;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	ivec2 i = ivec2(o) + 79;
	for (int y = 0; y < 4; y++) {
		for (int x = 0; x < 4; x++) {
			rows[y][x] = texelFetch(heights, (i + ivec2(x, y)) % 80, 0).r;
		}
	}
#else
	// Four places at a time.
	vec4 a = textureGather(heights, o / 80.0);
	vec4 b = textureGather(heights, (o + vec2(2.0, 0.0)) / 80.0);
	vec4 c = textureGather(heights, (o + vec2(0.0, 2.0)) / 80.0);
	vec4 d = textureGather(heights, (o + 2.0) / 80.0);
	rows = mat4(vec4(a.wz, b.wz), vec4(a.xy, b.xy), vec4(c.wz, d.wz), vec4(c.xy, d.xy));
#endif
	vec4 columns = rows * wy;
	return vec3(dot(columns, wx), dot(columns, dx), dot(rows * dy, wx)) * height_scale;
}

// Near the shore the waves die down.
uniform bool land_on = false;
uniform sampler2D ground_heights : filter_linear_mipmap, repeat_disable;  // metres above the sea, see new_land.gd
uniform vec2 land_eye;  // the eye in places of the map of the land, which are twice as wide

float depth_of_water(vec2 from_eye, float level) {
	vec2 uv = (land_eye + from_eye * 0.5) / 800.0;
	return any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0))) ? 17.0 : -textureLod(ground_heights, uv, level).r;
}

float left_of_waves(float depth) {
	return smoothstep(0.3, 9.0, depth);
}

// How high the sea is at a place of the map, in steps.
float sea_at(vec2 p) {
	return surface(p).x * (land_on ? left_of_waves(depth_of_water(p - eye_at, 2.0)) : 1.0);
}
