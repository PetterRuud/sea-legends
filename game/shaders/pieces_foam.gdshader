shader_type spatial;
render_mode unshaded, fog_disabled, cull_disabled, blend_premul_alpha, depth_draw_never, shadows_disabled;
// What lies flat on the water: a little foam and shade around each piece, or the spot of foam that the blade of an oar leaves. INSTANCE_CUSTOM.y: how
// much is left of it; .x: which piece, or -1 for an oar.

#include "res://shaders/pieces.gdshaderinc"

uniform sampler2D edges : filter_linear, repeat_disable;  // see art/pieces.py
uniform vec3 foam_colour = vec3(0.8, 0.85, 0.9);
uniform float foam = 0.75;
uniform float shade = 0.3;

const vec2 CELL = vec2(9.6, 4.8);  // metres of the picture for each piece

varying flat vec4 own;
varying vec2 at;  // metres, in the piece
varying vec2 to_viewer;  // the way there

void vertex() {
	own = INSTANCE_CUSTOM;
	BEGIN(MODEL_MATRIX[3].xyz, own.w)
	at = own.x < 0.0 ? VERTEX.xy * 2.0 : VERTEX.xy * CELL;
	mat3 turn = mat3(MODEL_MATRIX);
	vec3 p = turn * vec3(at.x, 0.0, -at.y);
	p.z = -p.z;
	vec3 back = transpose(turn) * vec3(0.0, 0.0, 1.0);
	to_viewer = normalize(vec2(back.x, -back.z));
	float z = away * nearness(p.z);
	p.y = sea_at(eye_at + z * ((across + FOCUS * p.x / z) / FOCUS * rightward + forward)) * RISE - water;
	END(p, MODEL_MATRIX[3].z)
}

float edge(vec2 p) {
	vec2 uv = clamp(p / CELL + 0.5, vec2(0.01), vec2(0.99));
	float kind = floor(own.x + 0.5);
	return (texture(edges, (uv + vec2(mod(kind, 2.0), floor(kind * 0.5))) / vec2(2.0, 5.0)).r - 0.5) * 2.0;
}

void fragment() {
	vec2 c = on_canvas(FRAGCOORD.xy, VIEWPORT_SIZE);
	if (covered(c) || above_water(c, spot, true) < 0.0) {
		discard;
	}
	float white, dark = 0.0;
	if (own.x < 0.0) {
		// A broken ring with a little foam inside.
		vec3 p = vec3(at * 1.1, own.z * 50.0);
		float r = length(at) * (1.0 + 0.9 * (cloudlet(p + 9.0) - 0.5));
		float torn = smoothstep(0.42, 0.72, cloudlet(p * vec3(3.4, 3.4, 1.0)) * 0.6 + cloudlet(p * vec3(9.0, 9.0, 1.0) + 3.0) * 0.4);
		float gaps = smoothstep(0.25, 0.55, cloudlet(p * vec3(1.9, 1.9, 1.0) + 21.0));
		float off = (r - 0.62) / 0.2;  // squared without pow(), which is only defined for numbers above 0
		white = own.y * torn * (exp(-off * off) * gaps + 0.55 * (1.0 - smoothstep(0.1, 0.62, r))) * (1.0 - smoothstep(0.8, 1.0, length(at)));
	} else {
		float d = edge(at);
		float seen_from_here = edge(at - to_viewer * 0.14);  // what lies before the piece from here
		vec3 p = vec3(at * 1.6, own.z * 50.0 + TIME * 0.25);
		float torn = clamp((cloudlet(p * vec3(3.2, 3.2, 1.0)) * 0.45 + cloudlet(p + 5.0) * 0.8 - 0.5) * 4.0, 0.0, 1.0);
		float around = 0.35 * (1.0 - smoothstep(0.02, 0.26, d));
		float before = 0.95 * (1.0 - smoothstep(-0.02, 0.10, seen_from_here)) * smoothstep(-0.06, 0.02, d);
		white = max(around, before) * torn * foam * own.y;
		dark = shade * own.y * (1.0 - smoothstep(-0.05, 0.3, edge(at - to_viewer * 0.1)));
	}
	float haze_now = haze_here();
	ALPHA = white + dark * (1.0 - white);
	ALBEDO = mix(foam_colour, haze_colour, haze_now) * white;
}
