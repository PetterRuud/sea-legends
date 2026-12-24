shader_type canvas_item;
// A map of the book: ink on its paper, and more and more in colours.

uniform sampler2D ink : filter_linear_mipmap;  // both maps side by side
uniform float side = 0.0;
uniform float much = 0.0;

void fragment() {
	float dark = texture(ink, vec2((clamp(UV.x, 0.001, 0.999) + side) * 0.5, UV.y)).r * 0.93;
	vec3 colour = texture(TEXTURE, UV).rgb;
	// The paper shows wherever there is no ink.
	float cover = mix(dark, 1.0, much);
	COLOR = vec4(mix(vec3(0.085, 0.08, 0.062) * dark, colour, much) / max(cover, 0.001), cover);
}
