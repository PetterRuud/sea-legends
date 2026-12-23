shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled, alpha_to_coverage_and_one;

#include "res://shaders/land_plant.gdshaderinc"

uniform sampler2D leaves_way : filter_linear_mipmap_anisotropic, repeat_disable;  // which way they face, how open they lie to the sky, 1 for leaves
uniform vec3 leaf_colour : source_color = vec3(0.471, 0.620, 0.243);
uniform float leaf_much = 0.35;
uniform float strength = 1.6;
uniform vec2 atlas = vec2(4096.0, 2048.0);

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
	vec4 c = texture(leaves, UV);
	vec4 s = texture(leaves_way, UV);
	vec2 xy = s.xy * 2.0 - 1.0;
	vec3 normal = normalize(right * xy.x + vec3(0.0, xy.y, 0.0) + back * sqrt(max(1.0 - dot(xy, xy), 0.02)));
	vec3 own = c.rgb * strength;
	own = mix(own, leaf_colour * dot(own, vec3(0.3, 0.6, 0.1)) * 7.5, leaf_much * s.a) * shade;
	float light = clamp(dot(normal, sun) * 0.75 + 0.25, 0.0, 1.0) * mix(1.0, s.b, 0.7);
	light += s.a * s.b * 0.35 * clamp(0.4 - dot(back, sun) * 0.6, 0.0, 1.0);  // the sun shines through leaves
	ALBEDO = hazy(own * (sun_colour * light + all_around(normal) * s.b), length(place - eye_place), place.y);
	// Smaller pictures of leaves cover less.
	float level = max(log2(max(length(dFdx(UV * atlas)), length(dFdy(UV * atlas)))), 0.0);
	ALPHA = clamp(c.a * (1.0 + level * 0.22), 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.4;
	ALPHA_ANTIALIASING_EDGE = 0.6;
	ALPHA_TEXTURE_COORDINATE = UV * atlas;
}
