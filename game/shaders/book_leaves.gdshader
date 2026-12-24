shader_type spatial;
// The edges of the pages of the closed book.

float random(float x) {
	return fract(sin(x * 91.7) * 43758.5);
}

void fragment() {
	float at = UV.y * 90.0;
	float line = abs(fract(at) - 0.5) * 2.0;
	float seen = clamp(1.5 - fwidth(at), 0.0, 1.0);
	ALBEDO = vec3(0.52, 0.46, 0.33) * (0.82 + 0.18 * random(floor(at))) * (1.0 - 0.35 * seen * smoothstep(0.55, 1.0, line));
	ROUGHNESS = 0.9;
}
