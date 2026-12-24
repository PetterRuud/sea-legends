shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;
// Where the deck of the ship hides the land: drawn first and in front of everything, so that nothing is worked out there.

#include "res://shaders/sky.gdshaderinc"

void vertex() {
	POSITION = vec4(VERTEX.x * 2.0 - 1.0, (VERTEX.y * 2.0 - 1.0) * sign(PROJECTION_MATRIX[1][1]), 1.0, 1.0);
	UV = vec2(VERTEX.x, 1.0 - VERTEX.y);
}

void fragment() {
	if (!hidden(UV * picture)) {
		discard;
	}
	ALBEDO = vec3(0.0);
}
