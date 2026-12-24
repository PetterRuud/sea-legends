shader_type canvas_item;
// What the game has drawn over a sword fight, with sharp pixels as in sharp.gdshader.

uniform sampler2D covered : filter_nearest, repeat_disable;

void fragment() {
	vec2 size = vec2(320.0, 200.0);
	vec2 at = UV * size;
	vec2 corner = floor(at + 0.5);
	vec2 width = max(fwidth(at), vec2(1e-5));
	vec2 place = (corner + clamp((at - corner) / width, -0.5, 0.5)) / size;
	COLOR = vec4(textureLod(TEXTURE, place, 0.0).rgb, texelFetch(covered, ivec2(place * size), 0).r);
}
