shader_type canvas_item;
// TEXTURE holds palette indices. Neighbouring pixels are blended after the palette
// lookup, and only across the edge between them, so non-integer scaling stays sharp and even.

uniform sampler2D palette : filter_nearest, repeat_disable;

vec3 lookup(float index) {
	return texelFetch(palette, ivec2(int(index * 255.0 + 0.5), 0), 0).rgb;
}

void fragment() {
	ivec2 last = textureSize(TEXTURE, 0) - 1;
	vec2 pixels = UV * vec2(last + 1);
	vec2 width = max(fwidth(pixels), vec2(0.0001));
	vec2 position = pixels - 0.5;
	ivec2 base = ivec2(floor(position));
	ivec2 a = clamp(base, ivec2(0), last);
	ivec2 b = clamp(base + 1, ivec2(0), last);
	vec2 blend = clamp((fract(position) - 0.5) / width + 0.5, 0.0, 1.0);
	vec3 top = mix(lookup(texelFetch(TEXTURE, a, 0).r), lookup(texelFetch(TEXTURE, ivec2(b.x, a.y), 0).r), blend.x);
	vec3 bottom = mix(lookup(texelFetch(TEXTURE, ivec2(a.x, b.y), 0).r), lookup(texelFetch(TEXTURE, b, 0).r), blend.x);
	COLOR = vec4(mix(top, bottom, blend.y), 1.0);
}
