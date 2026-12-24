shader_type canvas_item;
// The board of the menus with what the game changes on it: the lighter rim of the chosen half, the pale picture of each half, and the wood in shadow left and right
// of the page. Made for new_pages.gd; all lengths are pixels of the original, whose page is 640x480.

const vec3 WOOD = vec3(190.0, 113.0, 77.0) / 255.0;  // its middle tone, as in art/menu_wood.py
const vec3 RIM = vec3(222.0, 164.0, 112.0) / 255.0;
const vec3 STAIN = vec3(0.145, 0.17, 0.33);  // how much darker a pale picture is
const float BESIDE = 106.667;  // what the board has left and right of the page

uniform sampler2D board : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D left_picture : filter_linear_mipmap, repeat_disable, hint_default_black;
uniform sampler2D right_picture : filter_linear_mipmap, repeat_disable, hint_default_black;
uniform sampler2D tile : filter_linear_mipmap, repeat_enable, hint_default_black;
uniform vec2 chosen;  // 1 for the half that is in use: left, right
uniform vec2 bare;  // 1 for a panel without the line under its head
uniform bool tiled;  // the waiting page: bare wood with the same small picture everywhere
varying vec2 at;
varying vec4 tint;

void vertex() {
	at = VERTEX;
	tint = COLOR;
}

float rise(float a, float b, float x) { return smoothstep(a, b, x); }
float inset(vec2 p, vec4 r) { vec2 d = min(p - r.xy, r.zw - p); return min(d.x, d.y); }
vec3 stain(float t) { return 1.0 - clamp(t * 1.25, 0.0, 1.25) * STAIN; }
vec3 wood(vec2 p) { return texture(board, vec2((p.x + BESIDE) / (640.0 + 2.0 * BESIDE), p.y / 480.0)).rgb; }

void fragment() {
	// Beyond its end the board goes on mirrored.
	float beside = max(-at.x, at.x - 640.0);
	vec2 p = at;
	if (beside > 6.0) {
		float d = mod(beside - 6.0, 200.0);
		d = 6.0 + (d > 100.0 ? 200.0 - d : d);
		p.x = at.x < 0.0 ? -d : 640.0 + d;
	}
	float shade = beside > 0.0 ? 0.60 - 0.22 * rise(0.0, 100.0, beside) - 0.28 * exp(-beside / 3.5) : 1.0;
	vec3 c;
	if (tiled) {
		vec2 q = abs(mod(at, vec2(1240.0, 860.0)) - vec2(620.0, 430.0)) + vec2(10.0, 22.0);  // a part without the chain and its stones
		c = wood(q) * (beside > 0.0 ? vec3(1.0) : stain(texture(tile, at / vec2(64.0, 48.0)).r));
	} else {
		c = wood(p);
		vec2 half_ = vec2(float(at.x < 320.0), float(at.x >= 320.0));
		float x = at.x < 320.0 ? 0.0 : 320.0;
		if (dot(bare, half_) > 0.5 && at.x > x + 8.0 && at.x < x + 313.0)
			c = mix(c, wood(p + vec2(0.0, 6.0)), rise(124.0, 125.2, at.y) * (1.0 - rise(128.8, 130.0, at.y)));
		if (dot(chosen, half_) > 0.5) {
			float outer = inset(at, vec4(x + 3.6, 91.6, x + 316.4, 477.0));
			float inner = inset(at, vec4(x + 7.5, 96.5, x + 313.5, 474.5));
			vec2 far = min(min(abs(at - 1.9), abs(at - vec2(638.1, 478.1))), vec2(abs(at.x - 320.0), 99.0));
			float chain = 1.0 - rise(4.2, 5.2, min(far.x, far.y));
			float rim = rise(-0.1, 0.5, outer) * (1.0 - rise(-0.6, 0.1, inner)) * (1.0 - chain);
			c = mix(c, RIM * pow(clamp(c / WOOD, 0.2, 2.0), vec3(0.75)), rim);
		}
		vec2 q = (at - vec2(x + 8.0, 97.0)) / vec2(305.0, 377.0);
		if (q.x > 0.0 && q.y > 0.0 && q.x < 1.0 && q.y < 1.0)
			c *= stain(at.x < 320.0 ? texture(left_picture, q).r : texture(right_picture, q).r);
	}
	COLOR = vec4(c * shade, 1.0) * tint;
}
