shader_type canvas_item;
// TEXTURE holds palette indices. Neighbouring pixels are blended after the palette
// lookup, and only across the edge between them, so non-integer scaling stays sharp and even.

// Off for backgrounds and portraits, on for sprites.
uniform bool zero_is_transparent = false;
uniform sampler2D palette : filter_nearest, repeat_disable;

// Premultiplied, so transparent pixels do not darken the edges they blend with.
vec4 lookup(float value) {
	int index = int(value * 255.0 + 0.5);
	if (zero_is_transparent && index == 0) {
		return vec4(0.0);
	}
	return vec4(texelFetch(palette, ivec2(index, 0), 0).rgb, 1.0);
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
	vec4 top = mix(lookup(texelFetch(TEXTURE, a, 0).r), lookup(texelFetch(TEXTURE, ivec2(b.x, a.y), 0).r), blend.x);
	vec4 bottom = mix(lookup(texelFetch(TEXTURE, ivec2(a.x, b.y), 0).r), lookup(texelFetch(TEXTURE, b, 0).r), blend.x);
	vec4 colour = mix(top, bottom, blend.y);
	COLOR = vec4(colour.rgb / max(colour.a, 0.0001), colour.a);
}
