shader_type canvas_item;
// A town or room: the original's painting, or the one made of it, in the light of the hour. See-through where the sky is.

#include "res://shaders/place_light.gdshaderinc"

uniform sampler2D original : filter_linear, repeat_disable;  // 640x480, in the colours of the day; black and see-through where the sky is
uniform sampler2D painted : filter_linear_mipmap, repeat_disable;
uniform float ready = 0.0;  // how far the painted one is blended in
uniform sampler2D thing : filter_linear, repeat_disable;  // something that lies there, with what is around it: a flag, a bottle
uniform sampler2D thing_painted : filter_linear_mipmap, repeat_disable;
uniform vec4 thing_at = vec4(0.0);  // position and size, in pixels; without a size there is none
uniform float thing_ready = 0.0;
uniform sampler2D marks : filter_linear, repeat_disable;  // red: far hills; green: windows with a lamp behind them; blue: how bright these are, times green; alpha: 0 on windows of a room that the day shines through
uniform sampler2D glow : filter_linear, repeat_disable;  // the light around the green ones
uniform vec4 hills_like[3];  // their colours, and how much another may differ from it
uniform int hills_count = 0;  // 0: all that is marked
uniform vec3 horizon_light = vec3(0.0);  // colour of the sky there
uniform vec3 pane_light = vec3(1.0);  // on windows of a room by day
uniform float lamp = 0.0;  // how bright the windows are

const vec2 SIZE = vec2(640.0, 480.0);

// The original's even, square-looking pixels, as in sharp.gdshader, or the painted ones. Multiplied with their alpha.
vec4 drawn(sampler2D old, sampler2D new, vec2 at, vec2 width, vec2 size, float how) {
	vec2 corner = floor(at + 0.5);
	vec4 c = textureLod(old, (corner + clamp((at - corner) / width, -0.5, 0.5)) / size, 0.0);
	if (how > 0.0) {
		vec4 now = texture(new, at / size, -0.5);
		c = mix(c, vec4(now.rgb * now.a, now.a), how);
	}
	return c;
}

void fragment() {
	vec2 at = UV * SIZE;
	vec2 width = max(fwidth(at), vec2(1e-5));
	vec4 c = drawn(original, painted, at, width, SIZE, ready);
	vec2 inside = min(at - thing_at.xy, thing_at.xy + thing_at.zw - at);
	if (min(inside.x, inside.y) > 0.0) {
		c = mix(c, drawn(thing, thing_painted, at - thing_at.xy, width, thing_at.zw, thing_ready), smoothstep(0.0, 4.0, min(inside.x, inside.y)));
	}
	c.rgb /= max(c.a, 0.01);
	vec4 mark = texture(marks, UV);
	vec3 light = lit(c.rgb, at);
	float pane = (1.0 - mark.a) * smoothstep(0.18, 0.5, dot(c.rgb, vec3(0.2126, 0.7152, 0.0722)));
	light = mix(light, c.rgb * pane_light, pane);
	// Far hills lie in the air: a part of them has the colour of the horizon.
	float far = mark.r;
	if (hills_count > 0 && far > 0.0) {
		float like = 0.0;
		for (int i = 0; i < hills_count; i++) {
			vec3 off = abs(c.rgb - hills_like[i].rgb);
			like = max(like, 1.0 - smoothstep(hills_like[i].a * 0.6, hills_like[i].a, (off.r + off.g + off.b) / 3.0));
		}
		far *= like;
	}
	light = mix(light, horizon_light * 0.9, far);
	float around = lamp > 0.0 ? texture(glow, UV).r : 0.0;
	if (lamp > 0.0 && mark.g + around > 0.0) {
		// Between the bars it is lit, and these stay dark before it. Blue says up to how bright the panes are painted, or, from the middle down, from how bright on.
		float red = ready > 0.5 ? textureLod(painted, UV, 1.0).r : c.r;
		float limit = mark.b / max(mark.g, 0.01) * 2.0 - 1.0;
		float open = limit > 0.0 ? 1.0 - 0.93 * smoothstep(limit * 0.35, limit, red) : 0.07 + 0.93 * smoothstep(-limit * 0.6, max(-limit, 0.01), red);
		light += lamp * (mark.g * open * vec3(0.95, 0.57, 0.19) + around * (vec3(0.05, 0.025, 0.008) + c.rgb * vec3(0.5, 0.275, 0.1)));
	}
	for (int i = 0; i < lamp_count; i++) {  // the air around candles
		vec2 way = (at - lamps[i].xy) / (lamps[i].z * 0.38);
		light += vec3(0.17, 0.094, 0.034) * lamps[i].w * flicker(float(i)) * exp(-dot(way, way));
	}
	COLOR = vec4(clamp(light, 0.0, 1.0) * fade, c.a);
}
