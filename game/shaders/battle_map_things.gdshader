shader_type canvas_item;
// Ships, boats, forts and houses on the map of a battle, from above: their light, always from the upper left, a thin dark edge, their shadow, and round the
// chosen ship a yellow line. The texture has a cell for each; UV goes from 0 to 1 in it and a little further. COLOR tells: red a pixel of the original, as a part
// of the cell; green which cell; blue whether there is a yellow line.

uniform sampler2D way : filter_linear_mipmap, repeat_disable;
uniform vec2 grid = vec2(7.0, 3.0);
uniform vec4 line : source_color = vec4(1.0, 1.0, 0.33, 1.0);
uniform vec4 edge : source_color = vec4(0.07, 0.05, 0.04, 0.9);
uniform float shadow = 0.5;
varying flat vec4 told;

void vertex() {
	told = COLOR;
}

vec2 in_cell(vec2 p) {
	float cell = floor(told.g * 32.0 + 0.5);
	return (vec2(mod(cell, grid.x), floor(cell / grid.x)) + clamp(p, 0.002, 0.998)) / grid;
}

// How much of the thing is at a place, as soft as lod makes it; nothing beside its cell.
float covered(sampler2D things, vec2 p, float lod) {
	float soft = exp2(lod) * grid.x / float(textureSize(things, 0).x);
	vec2 inside = clamp((0.5 - abs(p - 0.5)) / soft + 0.5, 0.0, 1.0);
	return textureLod(things, in_cell(clamp(p, 0.5 * soft, 1.0 - 0.5 * soft)), lod).a * inside.x * inside.y;
}

void fragment() {
	vec2 right = dFdx(UV);
	vec2 down = dFdy(UV);
	float pixel = length(right);
	right /= pixel;
	down /= length(down);
	float one = told.r;
	vec2 cells = vec2(textureSize(TEXTURE, 0)) / grid;
	float lod = max(log2(pixel * cells.x) - 0.35, 0.0);
	vec4 c = textureLod(TEXTURE, in_cell(UV), lod);
	vec2 turned = (textureLod(way, in_cell(UV), lod).xy * 2.0 - 1.0) * vec2(1.0, -1.0);
	vec3 n = vec3(dot(turned, right), dot(turned, down), 0.0);
	n.z = sqrt(max(1.0 - dot(n.xy, n.xy), 0.0));
	c.rgb *= 0.62 + 0.75 * max(dot(n, vec3(-0.48, -0.56, 0.675)), 0.0);
	float near = 0.0;
	float far = 0.0;
	for (int i = 0; i < 12; i++) {
		float a = float(i) * 0.5235988;
		vec2 to = vec2(cos(a), sin(a));
		near = max(near, covered(TEXTURE, UV + to * max(0.42 * one, 0.8 * pixel), lod));
		if (told.b > 0.0) {
			far = max(far, covered(TEXTURE, UV + to * 1.9 * one, lod));
		}
	}
	vec2 behind = UV - (right * 1.3 + down * 1.6) * one;
	float soft = max(log2(0.8 * one * cells.x), lod);
	float dark = 0.0;
	for (int i = 0; i < 4; i++) {
		dark += shadow * 0.25 * covered(TEXTURE, behind + (right * (float(i & 1) - 0.5) + down * (float(i >> 1) - 0.5)) * 1.1 * one, soft);
	}
	vec4 o = vec4(0.05, 0.04, 0.03, dark);
	float yellow = told.b * smoothstep(0.3, 0.7, far);
	o = mix(o, vec4(line.rgb, 1.0), yellow);
	near = smoothstep(0.15, 0.75, near) * edge.a;
	o = vec4(mix(o.rgb, edge.rgb, near), near + o.a * (1.0 - near));
	COLOR = vec4(mix(o.rgb, c.rgb, c.a), c.a + o.a * (1.0 - c.a));
}
