shader_type canvas_item;
// As sharp.gdshader, for a picture with see-through parts.

void fragment() {
	vec2 size = vec2(textureSize(TEXTURE, 0));
	vec2 at = UV * size;
	vec2 corner = floor(at + 0.5);
	vec2 width = max(fwidth(at), vec2(1e-5));
	COLOR = textureLod(TEXTURE, (corner + clamp((at - corner) / width, -0.5, 0.5)) / size, 0.0);
}
