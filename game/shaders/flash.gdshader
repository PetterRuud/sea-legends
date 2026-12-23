shader_type spatial;
render_mode unshaded, fog_disabled, cull_disabled, blend_premul_alpha, depth_draw_never, shadows_disabled;
// The flash of a gun, and of a ball that strikes: tongues of flame and a glow.

#include "res://shaders/puff.gdshaderinc"

uniform float large = 2.7;  // metres
uniform float glowing = 1.0;

void vertex() {
	metres = placed(VERTEX.xy);
	POSITION = standing(metres, sign(PROJECTION_MATRIX[1][1]));
}

void fragment() {
	if (covered(on_canvas(FRAGCOORD.xy, VIEWPORT_SIZE))) {
		discard;
	}
	vec2 p = metres / large;
	p += (vec2(cloudlet(vec3(p * 1.7, seed * 9.0)), cloudlet(vec3(p * 1.7 + 20.0, seed * 9.0))) - 0.5) * 1.1;
	float r = length(p);
	float tongue = 0.35 + 1.5 * pow(cloudlet(vec3(p / max(r, 0.001) * 2.6 + 9.0, seed * 7.0)), 1.6);
	float f = clamp(1.25 - r / tongue - 0.45 * cloudlet(vec3(p * 3.0, seed * 9.0 + 3.0)), 0.0, 1.0);
	float glow = exp(-dot(metres, metres) / (large * large * 2.6)) * 0.42 * glowing;
	// Redder at the edges than it is: half covered blue would look green otherwise.
	ALBEDO = (mix(vec3(1.0, 0.15, 0.012), vec3(1.0, 0.80, 0.42), smoothstep(0.15, 0.85, f)) * f * 1.5 + vec3(1.0, 0.23, 0.045) * glow) * much;
	ALPHA = max(f * (2.0 - f), glow * 0.9) * much;
}
