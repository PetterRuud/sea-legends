shader_type spatial;
render_mode unshaded, fog_disabled, cull_disabled, blend_premul_alpha, depth_draw_never, shadows_disabled;
// A cannonball, some small ones, or a bomb with its burning fuse.

#include "res://shaders/puff.gdshaderinc"

uniform int kind = 0;  // 0 ball, 1 grapeshot, 2 bomb
uniform float round_size = 0.85;
uniform vec3 sunward = vec3(0.0, 1.0, 0.0);  // the way to the sun: right, up, to the viewer

void vertex() {
	metres = placed(VERTEX.xy);
	spot = vec3(metres.x, metres.y + high, 0.0);
	POSITION = standing(metres, sign(PROJECTION_MATRIX[1][1]));
}

void fragment() {
	vec2 c = on_canvas(FRAGCOORD.xy, VIEWPORT_SIZE);
	if (covered(c) || above_water(c, spot, false) < 0.0) {
		discard;
	}
	float pixel = canvas.y / VIEWPORT_SIZE.y * away / FOCUS;  // metres
	vec4 sum = vec4(0.0);
	int balls = kind == 1 ? 7 : 1;
	for (int k = 0; k < balls; k++) {
		vec2 at = metres;
		float r = 0.5 * round_size;
		if (kind == 1) {
			at -= (vec2(number(vec2(seed, float(k))), number(vec2(float(k), seed + 4.0))) - 0.5) * round_size * 3.4;
			r *= 0.36;
		}
		r = max(r, pixel * 0.8);  // never too small to be seen
		float d = length(at) / r;
		float soft = pixel / r;
		float covers = 1.0 - smoothstep(1.0 - soft, 1.0 + soft, d);
		vec3 normal = vec3(at / r, sqrt(max(1.0 - d * d, 0.0)));
		vec3 light = sun_colour * max(dot(normal, sunward), 0.0) + mix(light_side, normal.y > 0.0 ? light_up : light_down, abs(normal.y));
		vec4 one = vec4(vec3(0.035, 0.036, 0.04) * light * 1.6 + pow(max(dot(normal, normalize(sunward + vec3(0.0, 0.0, 1.0))), 0.0), 24.0) * sun_colour * 0.12, 1.0) * covers;
		sum = one + sum * (1.0 - one.a);
	}
	sum.rgb = mix(sum.rgb, haze_colour * sum.a, haze);
	if (kind == 2) {
		vec2 at = metres - vec2(0.12, 0.5) * round_size;
		float r = max(0.32 * round_size, pixel * 1.2) * (0.8 + 0.4 * number(vec2(floor(TIME * 24.0), seed)));
		float d = dot(at, at) / (r * r);
		sum += vec4(vec3(1.0, 0.45, 0.10) * exp(-d * 1.4) + vec3(0.6, 0.5, 0.3) * exp(-d * 9.0), exp(-d * 1.4));
	}
	ALPHA = min(sum.a, 1.0) * much;
	ALBEDO = sum.rgb * much;
}
