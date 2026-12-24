shader_type canvas_item;
// Boxes, buttons, sunk fields and the ways and knobs of scroll bars, of the same wood as the page: a height for each point, lit from the upper left as in
// art/menu_wood.py. Made for new_pages.gd, which draws each a little larger than it is. All lengths are pixels of the original.

const int BOX = 0;
const int BUTTON = 1;
const int FIELD = 2;
const int WAY = 3;
const int KNOB = 4;
const int SHADOW = 5;  // that a box throws on what lies below it
const int TABLE = 6;  // a raised board without the inner line

uniform sampler2D board : filter_linear_mipmap_anisotropic, repeat_disable;  // the one without lines
instance uniform vec4 part = vec4(0.0, 0.0, 64.0, 64.0);  // where it is on the page
instance uniform int kind = 0;
instance uniform bool pressed = false;
instance uniform bool off = false;  // not possible now
instance uniform vec2 from = vec2(0.0);  // the place of the page whose wood it has, as seen from its own
instance uniform vec4 tone = vec4(1.0);  // of the wood; alpha 0: only this colour
varying vec2 at;
varying vec4 tint;

void vertex() {
	at = VERTEX;
	tint = COLOR;
}

float inset(vec2 p, vec2 size, float corner) {
	vec2 d = min(p, size - p);
	return d.x < corner && d.y < corner ? corner - length(corner - d) : min(d.x, d.y);
}

float height(vec2 p) {
	if (kind == BOX) return 2.0 * smoothstep(0.0, 1.25, inset(p, part.zw, 0.8)) - 1.15 * smoothstep(-0.5, 0.6, inset(p - 7.0, part.zw - 14.0, 0.0));
	if (kind == BUTTON) return (pressed ? -1.0 : 1.35) * smoothstep(-0.1, 0.95, inset(p, part.zw, 0.7));
	if (kind == KNOB) return 2.6 * smoothstep(-0.1, 0.9, inset(p, part.zw, 0.7));
	if (kind == TABLE) return 1.6 * smoothstep(-0.1, 1.1, inset(p, part.zw, 0.8));
	return -1.3 * smoothstep(-0.1, 0.8, inset(p, part.zw, 0.0));
}

float below(float x, float size) { return 0.5 * tanh(0.68 * x) - 0.5 * tanh(0.68 * (x - size)); }

void fragment() {
	vec2 p = at - part.xy;
	float point = max(fwidth(at.x), 1e-4);  // of the screen
	if (kind == SHADOW) {
		vec2 q = p - vec2(1.92);
		COLOR = vec4(vec3(0.0), 0.60 * below(q.x, part.z + 1.28) * below(q.y, part.w + 1.28) * tint.a);
	} else {
		float e = max(0.2, 0.6 * point);
		vec2 slope = vec2(height(p + vec2(e, 0.0)) - height(p - vec2(e, 0.0)), height(p + vec2(0.0, e)) - height(p - vec2(0.0, e))) / (2.0 * e);
		float s = clamp(dot(vec3(-slope, 1.0), vec3(-0.50, -0.58, 0.64)) / sqrt(1.0 + dot(slope, slope)) / 0.64, 0.12, 1.75);
		// Darker close to what is higher.
		if (kind == FIELD || kind == WAY) s *= 1.0 - 0.09 * exp(-inset(p, part.zw, 0.0) / 1.6);
		if (kind == BOX) s *= 1.0 - 0.07 * exp(-max(0.0, inset(p - 7.0, part.zw - 14.0, 0.0)) / 1.6);
		float up = clamp(s - 1.0, 0.0, 1.0);
		float down = clamp(1.0 - s, 0.0, 1.0);
		vec3 light = (1.0 + vec3(0.62, 1.05, 1.35) * up) * (1.0 - vec3(0.62, 0.72, 0.86) * down);
		vec2 w = at + from;
		vec3 c = tone.a > 0.0 ? texture(board, vec2((w.x + 106.667) / 853.333, w.y / 480.0)).rgb * tone.rgb : tone.rgb;
		if (kind == WAY) c *= 0.84;
		c *= light;
		if (off) c = mix(c, vec3(70.0, 40.0, 22.0) / 255.0, 0.41);
		float corner = kind == BOX || kind == TABLE ? 0.8 : kind == FIELD || kind == WAY ? 0.0 : 0.7;
		COLOR = vec4(c, clamp(inset(p, part.zw, corner) / point + 0.5, 0.0, 1.0)) * tint;
	}
}
