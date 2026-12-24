shader_type spatial;
render_mode unshaded, fog_disabled, cull_back, shadows_disabled;
// Pieces of a ship on the water: what is above it.

#include "res://shaders/pieces_wood.gdshaderinc"

void fragment() {
	vec2 c = on_canvas(FRAGCOORD.xy, VIEWPORT_SIZE);
	float under = under_water(c, spot);
	if (under > 0.0 || covered(c) || above_water(c, spot, true) < 0.0) {
		discard;
	}
	ALBEDO = lit_wood(COLOR, UV, mix(0.5, 1.0, smoothstep(0.0, 0.2, -under)));  // wet and dark near the water
}
