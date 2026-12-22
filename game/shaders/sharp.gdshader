shader_type canvas_item;
// Even, square-looking pixels at any size: each pixel of the original keeps its colour, and only the edges between two
// pixels are blended, over one pixel of the screen.

void fragment() {
	vec2 size = vec2(textureSize(TEXTURE, 0));
	vec2 at = UV * size;
	vec2 corner = floor(at + 0.5);
	vec2 width = max(fwidth(at), vec2(1e-5));
	COLOR = vec4(textureLod(TEXTURE, (corner + clamp((at - corner) / width, -0.5, 0.5)) / size, 0.0).rgb, 1.0);
}
