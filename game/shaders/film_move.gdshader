shader_type canvas_item;
// A picture between two of a cartoon while its camera moves: both are moved towards each other and mixed. See art/film_moves.py.

uniform sampler2D next : filter_linear;
uniform sampler2D ways : filter_linear;  // from this picture to the next, in pixels of the original, as seen halfway
uniform vec3 zoom = vec3(0.0);  // instead of them, if z is not 0: the place that stands still, and how much everything goes away from it
uniform float part = 0.0;  // of the way

const vec2 SIZE = vec2(320.0, 400.0);

vec2 way(sampler2D from, vec2 at) {
	return zoom.z != 0.0 ? (at - zoom.xy) * zoom.z : texture(from, at / SIZE).rg;
}

void fragment() {
	vec2 at = UV * SIZE;
	vec2 v = way(ways, at);
	for (int i = 0; i < 3; i++) {
		v = way(ways, at + (0.5 - part) * v);
	}
	vec2 from = (at - part * v) / SIZE;
	vec2 to = (at + (1.0 - part) * v) / SIZE;
	// What comes in or goes out at the edges is only in one of them.
	float much = from != clamp(from, 0.0, 1.0) ? 1.0 : to != clamp(to, 0.0, 1.0) ? 0.0 : part;
	COLOR = vec4(mix(texture(TEXTURE, from).rgb, texture(next, to).rgb, much), 1.0);
}
