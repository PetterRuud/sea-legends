shader_type spatial;
// The marbled paper on the first and last page and inside the covers. There it leaves a rim of leather, and the outer corners are held by brass.

uniform sampler2D colour : source_color, filter_linear_mipmap_anisotropic;
uniform float rim = 0.0;
uniform float outer = 0.0;  // on which side the cover ends; on the other one is the back of the book

void fragment() {
	ALBEDO = texture(colour, UV).rgb * vec3(0.7, 0.74, 0.8);
	ROUGHNESS = 0.62;
	SPECULAR = 0.35;
	if (rim > 0.0) {
		vec2 edge = vec2(abs(UV.x - outer), min(UV.y, 1.0 - UV.y) * 1.5);  // in widths of the cover
		float wide = fwidth(edge.x) + fwidth(edge.y);
		float leather = 1.0 - smoothstep(rim - wide, rim + wide, min(edge.x, edge.y));
		float corner = edge.x + edge.y;
		float brass = 1.0 - smoothstep(0.1 - wide, 0.1 + wide, corner);
		float line = 1.0 - smoothstep(0.012, 0.012 + wide, abs(corner - 0.084));
		ALBEDO = mix(ALBEDO, vec3(0.1, 0.028, 0.018), leather);
		ALBEDO = mix(ALBEDO, vec3(0.5, 0.26, 0.09) * (1.0 - 0.45 * line), brass);
		METALLIC = brass;
		ROUGHNESS = mix(ROUGHNESS, 0.5, brass);
	}
}
