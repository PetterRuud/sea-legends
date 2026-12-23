shader_type canvas_item;
render_mode blend_premul_alpha;
// Puts the new ships over the sea, and what the water mirrors of them.

uniform sampler2D view : filter_linear, repeat_disable;  // the ships alone, in light as numbers
uniform vec2 canvas = vec2(1152.0, 480.0);
uniform float roll = 0.0;
uniform float bright = 1.0;
uniform sampler2D rest : repeat_disable, filter_nearest;
uniform bool land_on = false;
uniform sampler2D land_far : repeat_disable, filter_nearest;  // see ship.gdshaderinc
uniform int count = 0;
uniform vec4 mirrored[12];  // middle, line of the water, half the width, how much

vec3 shown(vec3 c) {
	return mix(12.92 * c, 1.055 * pow(max(c, vec3(1e-6)), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
}

vec4 ship_at(vec2 uv) {
	vec4 v = texture(view, uv);
	return v.a > 0.002 ? vec4(shown(clamp(v.rgb / v.a, 0.0, 1.0)), v.a) : vec4(0.0);
}

float dots(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float ripple(vec2 p) {
	vec2 i = floor(p);
	vec2 f = p - i;
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(dots(i), dots(i + vec2(1.0, 0.0)), f.x), mix(dots(i + vec2(0.0, 1.0)), dots(i + 1.0), f.x), f.y);
}

void fragment() {
	vec4 c = ship_at(UV);
	c = vec4(c.rgb * c.a, c.a);
	if (c.a < 0.99 && count > 0 && !(land_on && textureLod(land_far, UV, 0.0).r > 0.0)) {
		vec2 at = UV * canvas - vec2(canvas.x * 0.5, 0.0);
		float level = at.y + roll * at.x;
		vec4 below = vec4(0.0);
		for (int i = 0; i < count; i++) {
			vec4 m = mirrored[i];
			float down = level - m.y;
			float tall = m.z * 0.8;
			if (down > 0.0 && down < tall && abs(at.x - m.x) < m.z * 2.0 && texture(rest, UV).r < 0.1) {
				float t = down / tall;
				// The ripples are as large as they look from here: larger when the ship is near.
				float big = max(m.z / 60.0, 0.5);
				vec2 p = vec2((at.x - m.x) * 0.02, at.y) / big;
				float wave = (ripple(vec2(p.x * 2.0, p.y * 0.35 - TIME * 0.5)) - 0.5) * 9.0 + (ripple(vec2(p.x * 5.0 + 7.0, p.y * 1.1 - TIME * 0.9)) - 0.5) * 5.0;
				vec2 from = vec2(at.x + wave * big * (0.12 + 1.2 * t), 0.0);
				vec4 sum = vec4(0.0);
				for (int k = -2; k < 3; k++) {
					from.y = m.y - (down * 2.0 + float(k) * big * (0.6 + 5.0 * t)) - roll * from.x + 1.0;
					vec4 v = ship_at(vec2(from.x / canvas.x + 0.5, from.y / canvas.y));
					sum += vec4(v.rgb * v.a, v.a) * 0.2;
				}
				float broken = smoothstep(0.15, 0.75, ripple(vec2(p.x * 3.0 + 3.0, p.y * 0.8 - TIME * 0.7)) + 0.35 * (1.0 - t));
				below = mix(below, sum * vec4(vec3(0.6), 1.0), m.w * (1.0 - t) * (0.35 + 0.65 * broken) * smoothstep(0.0, 0.02, sum.a));
			}
		}
		c += below * (1.0 - c.a);
	}
	COLOR = vec4(c.rgb * bright, c.a);
}
