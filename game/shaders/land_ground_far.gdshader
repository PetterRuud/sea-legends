shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;
// How far away the ground is.

#include "res://shaders/land_ground.gdshaderinc"

void vertex() {
	place = ground_at(VERTEX.xz * PARTS, INSTANCE_CUSTOM);
	VERTEX = place;
	POSITION = seen(place, sign(PROJECTION_MATRIX[1][1]));
}

void fragment() {
	if (place.y < 0.0) {
		discard;
	}
	ALBEDO = far_as_colour(place);
}
