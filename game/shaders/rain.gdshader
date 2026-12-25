shader_type canvas_item;
// The rain of a storm: a grey veil over the sky, the sea and the ships, or the drops in front of all that and the deck.

uniform bool near = false;
uniform sampler2D rest : repeat_disable, filter_nearest;  // see NewSky
uniform sampler2D front : repeat_disable, filter_nearest;  // see NewDeck
uniform bool on_deck = false;
uniform vec2 canvas = vec2(1152.0, 480.0);
uniform float horizon = 259.0;
uniform float roll = 0.0;
uniform vec3 light = vec3(0.7);

float dots(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float clouds(vec2 p) {
	vec2 i = floor(p);
	vec2 f = p - i;
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(dots(i), dots(i + vec2(1.0, 0.0)), f.x), mix(dots(i + vec2(0.0, 1.0)), dots(i + 1.0), f.x), f.y);
}

// One drop in each cell. Its trace is as long as the way it falls while one looks.
float drops(vec2 p, vec2 cell, float speed, float tall, float wide, float lean, float pixel, float seed) {
	p.x += p.y * lean;
	float column = floor(p.x / cell.x);
	float own = dots(vec2(column, seed));
	float y = p.y / cell.y - TIME * speed * (0.85 + 0.3 * own) / cell.y + own * 37.0;
	float row = floor(y);
	vec2 where = vec2(dots(vec2(column + 0.5, row + seed)), 0.0);
	float x = (fract(p.x / cell.x) - 0.2 - 0.6 * where.x) * cell.x;
	float thick = max(wide, 0.6 * pixel);
	if (abs(x) >= thick) {
		return 0.0;
	}
	where.y = dots(vec2(column + 7.5, row - seed));
	float length_now = tall * (0.6 + 0.7 * where.y);
	float v = (fract(y) - where.y * (1.0 - length_now / cell.y)) * cell.y;
	return (1.0 - smoothstep(0.0, thick, abs(x))) * wide / thick * smoothstep(0.0, length_now * 0.4, v) * (1.0 - smoothstep(length_now * 0.8, length_now, v)) * (0.45 + 0.55 * where.x);
}

void fragment() {
	vec2 p = vec2(UV.x - 0.5, UV.y) * canvas;
	float over = texture(rest, UV).r;
	float free = on_deck ? 1.0 - step(0.998, over) : 1.0 - step(0.1, over);
	if (near && on_deck) {
		vec2 at = p / vec2(640.0, 480.0) + vec2(0.5, 0.0);
		free = at.x > 0.0 && at.x < 1.0 ? 1.0 - texture(front, at).r : 1.0;
	}
	if (near) {
		float pixel = canvas.y * fwidth(UV.y);
		float a = drops(p, vec2(6.0, 32.0), 420.0, 9.0, 0.5, 0.17, pixel, 1.0) * 0.26;
		a += drops(p, vec2(8.0, 64.0), 760.0, 21.0, 0.5, 0.18, pixel, 2.0) * 0.36;
		a += drops(p, vec2(17.0, 180.0), 1250.0, 46.0, 0.9, 0.16, pixel, 3.0) * 0.30;
		COLOR = vec4(vec3(0.95, 1.0, 1.05) * light * 1.25, clamp(a, 0.0, 0.7) * free);
	} else {
		float line = p.y + roll * p.x - horizon;
		float much = 0.6 + 0.7 * clouds(vec2(p.x * 0.012 + TIME * 0.12, p.y * 0.008 + 3.0));
		float veil = (0.10 + 0.22 * exp(-line * line / 3300.0)) * much;
		COLOR = vec4(vec3(0.72, 0.78, 0.82) * light, veil * free);
	}
}
