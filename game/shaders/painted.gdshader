shader_type canvas_item;
// Edge-adaptive upscaling for the painted scenes: EASU from AMD FidelityFX Super Resolution 1.0, adapted to Godot.
//
// Copyright (c) 2021 Advanced Micro Devices, Inc. All rights reserved.
// Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation
// files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy,
// modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the
// Software is furnished to do so, subject to the following conditions:
// The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
// WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
// COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE,
// ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

vec3 tap(sampler2D tex, ivec2 at, ivec2 last) {
	return texelFetch(tex, clamp(at, ivec2(0), last), 0).rgb;
}

float luma(vec3 c) {
	return c.b * 0.5 + c.r * 0.5 + c.g;
}

// Adds the direction and strength of the edge at the middle one of five pixels.
void edge(inout vec2 dir, inout float len, float w, float a, float b, float c, float d, float e) {
	vec2 along = vec2(d - b, e - a);
	vec2 most = max(vec2(max(abs(d - c), abs(c - b)), max(abs(e - c), abs(c - a))), vec2(1e-5));
	vec2 l = clamp(abs(along) / most, 0.0, 1.0);
	dir += along * w;
	len += dot(l * l, vec2(w));
}

void add(inout vec4 sum, vec2 offset, vec2 dir, vec2 len, float lobe, float clip, vec3 c) {
	vec2 v = vec2(dot(offset, dir), dot(offset, vec2(-dir.y, dir.x))) * len;
	float d2 = min(dot(v, v), clip);
	float b = 0.4 * d2 - 1.0;
	float a = lobe * d2 - 1.0;
	float w = (25.0 / 16.0 * b * b - 9.0 / 16.0) * a * a;
	sum += vec4(c * w, w);
}

void fragment() {
	ivec2 size = textureSize(TEXTURE, 0);
	ivec2 last = size - 1;
	vec2 p = UV * vec2(size) - 0.5;
	ivec2 o = ivec2(floor(p));
	p -= vec2(o);
	//   b c
	// e f g h
	// i j k l
	//   n o
	vec3 b = tap(TEXTURE, o + ivec2(0, -1), last), c = tap(TEXTURE, o + ivec2(1, -1), last);
	vec3 e = tap(TEXTURE, o + ivec2(-1, 0), last), f = tap(TEXTURE, o, last), g = tap(TEXTURE, o + ivec2(1, 0), last), h = tap(TEXTURE, o + ivec2(2, 0), last);
	vec3 i = tap(TEXTURE, o + ivec2(-1, 1), last), j = tap(TEXTURE, o + ivec2(0, 1), last), k = tap(TEXTURE, o + ivec2(1, 1), last), l = tap(TEXTURE, o + ivec2(2, 1), last);
	vec3 n = tap(TEXTURE, o + ivec2(0, 2), last), q = tap(TEXTURE, o + ivec2(1, 2), last);
	float bl = luma(b), cl = luma(c), el = luma(e), fl = luma(f), gl = luma(g), hl = luma(h);
	float il = luma(i), jl = luma(j), kl = luma(k), ll = luma(l), nl = luma(n), ql = luma(q);
	vec2 dir = vec2(0.0);
	float len = 0.0;
	edge(dir, len, (1.0 - p.x) * (1.0 - p.y), bl, el, fl, gl, jl);
	edge(dir, len, p.x * (1.0 - p.y), cl, fl, gl, hl, kl);
	edge(dir, len, (1.0 - p.x) * p.y, fl, il, jl, kl, nl);
	edge(dir, len, p.x * p.y, gl, jl, kl, ll, ql);
	float d2 = dot(dir, dir);
	dir = d2 < 1.0 / 32768.0 ? vec2(1.0, 0.0) : dir / sqrt(d2);
	len = len * len * 0.25;
	float stretch = 1.0 / max(abs(dir.x), abs(dir.y));
	vec2 len2 = vec2(1.0 + (stretch - 1.0) * len, 1.0 - 0.5 * len);
	float lobe = 0.5 - 0.29 * len;
	float clip = 1.0 / lobe;
	vec4 sum = vec4(0.0);
	add(sum, vec2(0.0, -1.0) - p, dir, len2, lobe, clip, b);
	add(sum, vec2(1.0, -1.0) - p, dir, len2, lobe, clip, c);
	add(sum, vec2(-1.0, 1.0) - p, dir, len2, lobe, clip, i);
	add(sum, vec2(0.0, 1.0) - p, dir, len2, lobe, clip, j);
	add(sum, vec2(0.0, 0.0) - p, dir, len2, lobe, clip, f);
	add(sum, vec2(-1.0, 0.0) - p, dir, len2, lobe, clip, e);
	add(sum, vec2(1.0, 1.0) - p, dir, len2, lobe, clip, k);
	add(sum, vec2(2.0, 1.0) - p, dir, len2, lobe, clip, l);
	add(sum, vec2(2.0, 0.0) - p, dir, len2, lobe, clip, h);
	add(sum, vec2(1.0, 0.0) - p, dir, len2, lobe, clip, g);
	add(sum, vec2(1.0, 2.0) - p, dir, len2, lobe, clip, q);
	add(sum, vec2(0.0, 2.0) - p, dir, len2, lobe, clip, n);
	COLOR = vec4(clamp(sum.rgb / sum.a, min(min(f, g), min(j, k)), max(max(f, g), max(j, k))), 1.0);
}
