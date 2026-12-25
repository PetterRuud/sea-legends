shader_type spatial;
render_mode ambient_light_disabled, specular_disabled, fog_disabled, cull_disabled;
// Sails, flags and pennants. The sun shines through them a little.

#include "res://shaders/ship.gdshaderinc"

uniform sampler2D canvas_cloth : source_color, filter_linear_mipmap_anisotropic, repeat_enable;  // in alpha: where it tears first
uniform sampler2D flags : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform int kind = 0;  // 0 sail, 1 flag of a country, 2 pennant
uniform int country = 0;  // less than 0: no flag
uniform vec3 colour : source_color = vec3(1.0);
uniform float wind = 0.5;  // where it blows to, from the bow to starboard
uniform float poles[5];  // how far behind the middle those of the flags stand (highest mast, stern) and of the pennants (each mast)

varying float lost;
varying float seed;
varying float crossed;

void vertex() {
	lost = COLOR.r;
	seed = COLOR.g;
	crossed = COLOR.b;
	UV.y = 1.0 - UV.y;  // the models count from below
	if (kind > 0) {  // in the wind
		float t = TIME * (kind == 1 ? 5.0 : 6.5) - UV.x * (kind == 1 ? 7.0 : 13.0) + seed * 20.0;
		VERTEX += NORMAL * sin(t) * (kind == 1 ? 0.28 : 0.22) * UV.x;
		VERTEX.y += cos(t * 0.8) * 0.12 * UV.x;
		// They turn around their poles. In the models all of them blow ahead and a little to starboard, as in the original's pictures.
		int pole = kind == 1 ? int(seed > 0.5) : clamp(int(round((seed - 0.1) / 0.3)), 0, 2) + 2;
		float turn = wind - (kind == 2 ? 0.45 : pole == 0 ? 0.5 : 0.55);
		mat2 turned = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn)));
		VERTEX.xz = turned * (VERTEX.xz - vec2(0.0, poles[pole])) + vec2(0.0, poles[pole]);
		NORMAL.xz = turned * NORMAL.xz;
	}
	vec4 world = MODEL_MATRIX * vec4(VERTEX, 1.0);
	spot = spot_of(world.xyz);
	inside = VERTEX;
	if (!IN_SHADOW_PASS) {
		POSITION = seen(spot, sign(PROJECTION_MATRIX[1][1]));
	}
}

// A cross with arms that get wider to their ends, in metres from its middle.
float cross_at(vec2 p, float size) {
	p = abs(p) / size;
	float far = max(p.x, p.y);
	float off = min(p.x, p.y);
	float wide = 0.09 + 0.30 * far * far;
	float soft = max(fwidth(off), 0.01);
	return (1.0 - smoothstep(wide - soft, wide + soft, off)) * (1.0 - smoothstep(1.0 - soft, 1.0 + soft, far));
}

void fragment() {
	if (lost < 0.995 && lost <= damage + 0.01 || country < 0) {
		discard;
	}
	if (!IN_SHADOW_PASS) {
		vec2 c = on_canvas(FRAGCOORD.xy, VIEWPORT_SIZE);
		if (above_water(c, spot, false) < 0.0 || covered(c)) {
			discard;
		}
	}
	vec3 c = colour;
	if (kind == 0) {
		vec2 at = UV * vec2(1.0, 0.96) + vec2(floor(seed * 11.0) / 11.0, 0.02);
		vec4 cloth = texture(canvas_cloth, at);
		c *= cloth.rgb;
		if (damage > 0.0) {
			float torn = texture(canvas_cloth, UV * 0.8 + vec2(seed * 7.3, seed * 3.1)).a;
			float limit = damage * (0.16 + 0.26 * number(vec2(seed, 3.0)));
			if (torn < limit) {
				discard;
			}
			c *= mix(0.35, 1.0, smoothstep(limit, limit + 0.05, torn));
		}
		if (crossed > 0.5) {
			vec3 a = dFdx(inside), b = dFdy(inside);
			vec2 u = dFdx(UV), v = dFdy(UV);
			float turn = u.x * v.y - u.y * v.x;
			vec2 size = vec2(length(a * v.y - b * u.y), length(b * u.x - a * v.x)) / max(abs(turn), 1e-9);
			float red = cross_at((UV - vec2(0.5, 0.52)) * size, min(size.x, size.y) * 0.36);
			c = mix(c, vec3(0.50, 0.012, 0.012) * (0.4 + 0.7 * cloth.g), red * 0.92);
		}
	} else if (kind == 1) {
		vec2 at = clamp(UV, 0.01, 0.99);
		c = texture(flags, (vec2(float(country % 3), float(country / 3)) + at) / vec2(3.0, 2.0)).rgb;
	} else {
		c *= mix(1.0, 0.55, UV.x);
	}
	ALBEDO = c;
	vec3 up = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	EMISSION = ALBEDO * (all_around(up) + lamplight(up)) * (1.0 - haze) + haze_colour * haze;
	ALBEDO *= 1.0 - haze;
}

void light() {
	float n = dot(NORMAL, LIGHT);
	DIFFUSE_LIGHT += (max(n, 0.0) + 0.42 * max(-n, 0.0)) * ATTENUATION * sun_colour;
}
