shader_type spatial;
render_mode unshaded, fog_disabled, cull_disabled, blend_premul_alpha, depth_draw_never, shadows_disabled;
// Smoke, dust, water and burning smoke. The pictures say how it looks with light from each of six sides, so it can be lit by the sun of any hour.

#include "res://shaders/puff.gdshaderinc"

uniform sampler2D one : filter_linear_mipmap, repeat_disable;  // light from the right, the left and above; how much is covered
uniform sampler2D two : filter_linear_mipmap, repeat_disable;  // from below, behind and before
uniform sampler2D three : filter_linear_mipmap, repeat_disable;  // light of flames
uniform float frame = 0.0;
uniform float again = -1.0;  // a second picture over it, so that a fire goes round without a jump
uniform float mixed = 0.0;
uniform vec3 sunward = vec3(0.0, 1.0, 0.0);  // the way to the sun: right, up, to the viewer
uniform vec3 colour = vec3(1.0);
uniform float strength = 1.25;
uniform float flames = 0.0;
uniform float soft = 1.6;  // how high above the water it begins
uniform bool on_water = false;
uniform float edge = 0.07;  // of the picture, where it fades; not below
uniform vec4 lights[4];  // of shots and fires, from the place: right, up, away; how strong
uniform float dark = 0.0;  // 1 at night
uniform float bent = 0.0;  // metres by which it is pulled out of shape, so that no two are alike

void vertex() {
	metres = placed(VERTEX.xy);
	spot = vec3(metres.x, metres.y + high, 0.0);
	if (mirror < 0.0) {
		UV.x = 1.0 - UV.x;
	}
	POSITION = standing(metres, sign(PROJECTION_MATRIX[1][1]));
}

void look(vec2 uv, float at, out vec4 a, out vec3 b, out vec3 f) {
	vec2 before, after;
	float part;
	between(uv, at, before, after, part);
	a = mix(texture(one, before), texture(one, after), part);
	b = mix(texture(two, before), texture(two, after), part).rgb;
	f = flames > 0.0 ? mix(texture(three, before), texture(three, after), part).rgb : vec3(0.0);
}

void fragment() {
	vec2 c = on_canvas(FRAGCOORD.xy, VIEWPORT_SIZE);
	vec2 rim = smoothstep(vec2(0.0), vec2(edge), UV) * smoothstep(vec2(0.0), vec2(edge, 0.07), 1.0 - UV);
	float shown = on_water ? much : much * rim.x * rim.y;
	if (shown < 0.004 || covered(c)) {
		discard;
	}
	vec2 at = UV;
	if (bent > 0.0) {
		vec3 p = vec3(metres * 0.16, seed * 5.0);
		at += (vec2(cloudlet(p), cloudlet(p + 17.0)) - 0.5) * bent / size;
	}
	vec4 a;
	vec3 b, f;
	look(at, frame, a, b, f);
	if (again >= 0.0) {
		vec4 a2;
		vec3 b2, f2;
		look(at, again, a2, b2, f2);
		a = mix(a, a2, mixed);
		b = mix(b, b2, mixed);
		f = mix(f, f2, mixed);
	}
	if (a.a < 0.004 && f.r < 0.01) {
		discard;
	}
	float rises = smoothstep(0.0, soft, above_water(c, spot, on_water));
	shown *= rises;
	vec3 first = a.rgb * a.rgb;
	vec3 second = b * b;
	if (mirror < 0.0) {
		first = first.grb;
	}
	vec3 w = sunward * sunward;
	float direct = (sunward.x > 0.0 ? first.r : first.g) * w.x + (sunward.y > 0.0 ? first.b : second.r) * w.y + (sunward.z > 0.0 ? second.b : second.g) * w.z;
	vec3 light = sun_colour * direct + light_up * (first.b * 0.9 + 0.1 * second.b) + light_side * (first.r + first.g + second.g + second.b) * 0.42 + light_down * second.r;
	light *= strength * colour;
	float near = 0.0;
	for (int k = 0; k < 4; k++) {
		vec3 from = vec3(metres, 0.0) - lights[k].xyz;
		float d = dot(from, from);
		near += lights[k].w * (exp(-d / 6.2) + (0.05 + 0.55 * dark) * exp(-d / 130.0));
	}
	light = mix(light, vec3(1.0, 0.36, 0.07) * (0.35 + 0.9 * first.b + 0.3 * second.b) * min(colour + 0.25, vec3(1.0)), min(near, 1.0) * 0.85);
	light = mix(light, haze_colour, haze);
	ALPHA = a.a * shown;
	ALBEDO = light * ALPHA + f * f * 4.0 * flames * shown * rises;
}
