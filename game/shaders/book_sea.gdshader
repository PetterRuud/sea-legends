shader_type canvas_item;
// A picture of the book: first an engraving on its paper, then more and more in colours. The lines swell with the shade; in the dark there are a second and a third layer across.

uniform vec2 size = vec2(400.0, 322.0);  // of the picture, in units of the page
uniform float much = 0.0;

float lightness(sampler2D picture, vec2 at) {
	vec3 c = texture(picture, clamp(at, 0.001, 0.999)).rgb;
	// The blue of the sky is light, too.
	return min(dot(c, vec3(0.3, 0.52, 0.18)) + 0.28 * max(c.b - max(c.r, c.g) * 0.75, 0.0), 1.0);
}

float layer(vec2 p, float angle, float gap, float dark, float from, float to, float bend, float pixel) {
	float a = radians(angle);
	float u = (p.y * cos(a) + p.x * sin(a) + bend) / gap;
	float between = abs(fract(u) - 0.5) * 2.0;
	float wide = clamp((dark - from) / (to - from), 0.0, 1.0) * 0.86;
	return clamp((wide - between) * gap * 0.5 / pixel + 0.5, 0.0, 1.0) * step(0.035, wide);
}

void fragment() {
	vec3 colour = texture(TEXTURE, UV).rgb;
	if (much < 1.0) {
		vec2 p = UV * size;
		float pixel = max(fwidth(p.x), 0.05);
		vec2 unit = 1.0 / size;
		// Near and wide means of what is there.
		float here = lightness(TEXTURE, UV) * 0.4;
		float fine = 0.0;
		float wide = 0.0;
		float soft = 0.0;
		for (int i = 0; i < 8; i++) {
			vec2 d = vec2(cos(float(i) * 0.7854), sin(float(i) * 0.7854));
			here += lightness(TEXTURE, UV + d * unit * 0.4) * 0.075;
			fine += lightness(TEXTURE, UV + d * unit * 0.6) / 8.0;
			wide += lightness(TEXTURE, UV + d.yx * unit * 1.3) / 8.0;
			soft += (lightness(TEXTURE, UV + d * unit * 4.0) + lightness(TEXTURE, UV + d.yx * unit * 7.5)) / 16.0;
		}
		float bright = clamp((here - 0.08) / 0.72, 0.0, 1.0);
		float dark = 1.0 - pow(bright, 0.9);
		float gap = max(2.5, 3.4 * pixel);
		float bend = soft * 13.0;
		float ink = layer(p, 3.0, gap, dark, 0.1, 1.0, bend, pixel);
		ink = max(ink, layer(p, -38.0, gap * 1.05, dark, 0.48, 1.12, bend * 0.6, pixel));
		ink = max(ink, layer(p, 52.0, gap * 1.1, dark, 0.74, 1.25, bend * 0.4, pixel));
		ink = max(ink, clamp((wide - fine - 0.01) / 0.045, 0.0, 1.0) * 0.95);
		ink *= 0.93;
		float cover = mix(ink, 1.0, much);
		COLOR = vec4(mix(vec3(0.085, 0.08, 0.062) * ink, colour, much) / max(cover, 0.001), cover);
	} else {
		COLOR = vec4(colour, 1.0);
	}
}
