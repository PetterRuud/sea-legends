shader_type canvas_item;
// A new blade, from the hilt (UV.x = 0) to the point; UV.y goes across, 0 in its middle, in pixels of the original.

uniform vec3 around = vec3(1.0);

// Not pow(), which is only defined for numbers above 0.
float bell(float x) {
	return exp(-x * x);
}

void fragment() {
	float t = UV.x;
	float thick = mix(1.15, 0.5, clamp(t, 0.0, 1.0));
	float cover = clamp((thick - abs(UV.y)) / max(fwidth(UV.y), 0.001) + 0.5, 0.0, 1.0) * clamp((1.0 - t) / max(fwidth(t), 0.0001) * 0.4, 0.0, 1.0) * step(0.0, t);
	float u = clamp(UV.y / thick, -1.0, 1.0);
	float c = (u < 0.0 ? 0.86 : 0.5) + 0.12 * bell((t - 0.35) / 0.1) + 0.1 * bell((t - 0.75) / 0.06) - 0.1 * step(0.8, abs(u));
	COLOR = vec4(vec3(c * 0.94, c * 0.98, c * 1.04) * around, cover);
}
