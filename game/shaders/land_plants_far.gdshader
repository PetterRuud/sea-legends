shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;

#include "res://shaders/land_plant.gdshaderinc"

void vertex() {
	vec3 where;
	vec3 rightward;
	vec3 backward;
	UV = stand(MODEL_MATRIX, INSTANCE_CUSTOM, VERTEX.xy, where, rightward, backward);
	place = where;
	right = rightward;
	back = backward;
	shade = INSTANCE_CUSTOM.z;
	VERTEX = where;
	POSITION = seen(where, sign(PROJECTION_MATRIX[1][1]));
}

void fragment() {
	if (texture(leaves, UV).a < 0.4) {
		discard;
	}
	ALBEDO = far_as_colour(place);
}
