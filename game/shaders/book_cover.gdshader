shader_type spatial;
// Leather and brass of the book's covers, from art/book.py.

uniform sampler2D colour : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D ways : filter_linear_mipmap_anisotropic;  // red and green: where the surface looks; blue: up to 0.5 leather, from there metal, more is smoother
uniform vec4 plain = vec4(0.0);  // a part whose words are left out: leather from below them is shown there

void fragment() {
	vec2 at = UV;
	if (plain.z > 0.0 && all(greaterThan(at, plain.xy)) && all(lessThan(at, plain.zw))) at.y += plain.w - plain.y;
	vec3 way = texture(ways, at).rgb;
	float metal = step(0.5, way.b);
	ALBEDO = texture(colour, at).rgb;
	METALLIC = metal;
	ROUGHNESS = 1.0 - (way.b - 0.5 * metal) * 2.0;
	NORMAL_MAP = vec3(way.rg, 1.0);
}
