shader_type canvas_item;
// What lies on top of a town or room in the original's picture and has no new picture: signs, a person who is still being painted, the pointer.

uniform sampler2D front : filter_nearest, repeat_disable;  // 1 for each of its pixels

float covered(ivec2 p) {
	return texelFetch(front, clamp(p, ivec2(0), ivec2(639, 479)), 0).r;
}

void fragment() {
	vec2 size = vec2(640.0, 480.0);
	vec2 at = UV * size;
	vec2 corner = floor(at + 0.5);
	vec2 width = max(fwidth(at), vec2(1e-5));
	vec2 p = corner + clamp((at - corner) / width, -0.5, 0.5);
	vec3 c = textureLod(TEXTURE, p / size, 0.0).rgb;
	p -= 0.5;
	ivec2 i = ivec2(floor(p));
	vec2 f = fract(p);
	COLOR = vec4(c, mix(mix(covered(i), covered(i + ivec2(1, 0)), f.x), mix(covered(i + ivec2(0, 1)), covered(i + ivec2(1, 1)), f.x), f.y));
}
