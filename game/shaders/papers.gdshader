shader_type canvas_item;
// The new papers and maps, but for what lies on top of them in the original's picture: the pointer, and the framed picture as long as there is no new one.

uniform sampler2D front : filter_nearest, repeat_disable;  // see Page in native/papers.h
uniform float middle = 0.0;  // where the 640x480 of the original begin
uniform bool framed = false;  // there is a new framed picture
varying vec2 at;
varying vec4 tint;

void vertex() {
	tint = COLOR;
	at = VERTEX - vec2(middle, 0.0);
}

float on_top(ivec2 p, ivec2 size) {
	if (any(lessThan(p, ivec2(0))) || any(greaterThanEqual(p, size))) {
		return 0.0;
	}
	float v = texelFetch(front, p, 0).r;
	return v > 0.75 || v > 0.25 && !framed ? 1.0 : 0.0;
}

void fragment() {
	COLOR = texture(TEXTURE, UV, -0.5) * tint;
	ivec2 size = textureSize(front, 0);
	vec2 p = at / vec2(640.0, 480.0) * vec2(size) - 0.5;
	ivec2 i = ivec2(floor(p));
	vec2 f = p - floor(p);
	float covered = mix(mix(on_top(i, size), on_top(i + ivec2(1, 0), size), f.x), mix(on_top(i + ivec2(0, 1), size), on_top(i + ivec2(1, 1), size), f.x), f.y);
	COLOR.a *= 1.0 - smoothstep(0.35, 0.65, covered);
}
