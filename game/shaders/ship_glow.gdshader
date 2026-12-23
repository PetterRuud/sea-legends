shader_type spatial;
render_mode unshaded, fog_disabled, cull_disabled, blend_mix, depth_draw_never, shadows_disabled;
// The light around a lantern: four corners at one place, which are pulled apart here.

#include "res://shaders/ship.gdshaderinc"

varying vec2 corner;

void vertex() {
	spot = spot_of((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
	corner = UV * 2.0 - 1.0;
	float pixel = away * nearness(spot.z) / FOCUS;
	float size = lamp_light > 0.0 ? max(3.2, 7.0 * pixel) : 0.0;
	POSITION = seen(spot + vec3(corner * size, -0.6), sign(PROJECTION_MATRIX[1][1]));
}

void fragment() {
	vec2 c = on_canvas(FRAGCOORD.xy, VIEWPORT_SIZE);
	if (covered(c)) {
		discard;
	}
	float d = length(corner);
	float g = (0.42 * exp(-d * d * 30.0) + 0.30 * exp(-d * 5.5)) * (1.0 - smoothstep(0.7, 1.0, d));
	float core = exp(-d * d * 420.0);
	ALBEDO = mix(vec3(1.0, 0.36, 0.07), vec3(1.0, 0.86, 0.45), core);
	ALPHA = clamp(g + core, 0.0, 1.0) * lamp_light;
}
