shader_type spatial;
render_mode unshaded, fog_disabled, cull_back, blend_mix, depth_draw_never, shadows_disabled;
// Pieces of a ship on the water: what is below it, seen through it.

#include "res://shaders/pieces_wood.gdshaderinc"

uniform vec3 tint = vec3(0.24, 0.58, 1.0);
uniform float see = 0.5;  // how much of it one sees right below the water
uniform float murky = 1.5;  // for each metre

void fragment() {
	vec2 c = on_canvas(FRAGCOORD.xy, VIEWPORT_SIZE);
	float under = under_water(c, spot);
	if (under <= 0.0 || covered(c) || above_water(c, spot, true) < 0.0) {
		discard;
	}
	ALBEDO = lit_wood(COLOR, UV, 0.6) * tint;
	ALPHA = see * exp(-under * murky);
}
