shader_type spatial;
render_mode unshaded, cull_back, fog_disabled, shadows_disabled;

#include "res://shaders/land.gdshaderinc"

varying vec3 place;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	VERTEX = place;
	POSITION = seen(place, sign(PROJECTION_MATRIX[1][1]));
}

void fragment() {
	if (place.y < 0.0) {
		discard;
	}
	ALBEDO = far_as_colour(place);
}
