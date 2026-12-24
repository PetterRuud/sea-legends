// The pieces themselves, above the water or below it. Colour: with alpha 1 for the picture of the wood, with 0 it is the colour itself.

#include "res://shaders/pieces.gdshaderinc"

uniform sampler2D colours : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float strength = 2.0;

varying vec3 way_up;

void vertex() {
	vec4 own = INSTANCE_CUSTOM;
	BEGIN(MODEL_MATRIX[3].xyz, own.w)
	vec3 p = mat3(MODEL_MATRIX) * VERTEX;
	vec3 n = mat3(MODEL_MATRIX) * NORMAL;
	p.z = -p.z;
	n.z = -n.z;
	if (own.x > 0.5) {
		// It lies on the waves as they are there.
		p.y += dot(leaning, p.xz) + own.y;
		n.xz -= leaning * n.y;
	} else {
		p.y += max(own.y - water, 0.0);
	}
	inside = VERTEX;
	way_up = to_eye(normalize(n));
	END(p, MODEL_MATRIX[3].z)
}

vec3 lit_wood(vec4 colour, vec2 uv, float wet) {
	vec3 c = mix(colour.rgb, texture(colours, uv).rgb * colour.rgb * strength, colour.a) * wet;
	float haze_now = haze_here();
	return mix(c * light_on(normalize(way_up)), haze_colour, haze_now);
}
