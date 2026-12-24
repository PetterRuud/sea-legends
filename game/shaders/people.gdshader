shader_type canvas_item;
// The new people, portraits and the glass behind the words. Leaves out what something else of the original's picture is in front of.

#include "res://shaders/place_light.gdshaderinc"

uniform bool figure = false;
uniform bool in_place = false;  // the figures stand in the light of the new painting of the place, and not in the original's
uniform sampler2D front : filter_nearest, repeat_disable;  // for each of its pixels a bit for each layer: 8 in red and 8 in green
uniform int layer;
// Where the picture is, as in new_icons.gdshader.
uniform vec2 origin;
uniform vec2 size = vec2(640.0, 480.0);
varying vec2 at;
varying vec4 tint;

void vertex() {
	tint = COLOR;
	at = ((MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy - origin) / size;
}

float covered(ivec2 p) {
	ivec2 bits = ivec2(texelFetch(front, clamp(p, ivec2(0), ivec2(639, 479)), 0).rg * 255.0 + 0.5);
	return float((layer < 8 ? bits.x >> layer : bits.y >> (layer - 8)) & 1);
}

void fragment() {
	vec2 p = at * vec2(640.0, 480.0);
	COLOR = texture(TEXTURE, UV, -0.5);
	COLOR = vec4(figure && in_place ? lit(COLOR.rgb, p) * fade : COLOR.rgb * tint.rgb, COLOR.a * tint.a);
	p -= 0.5;
	ivec2 i = ivec2(floor(p));
	vec2 f = fract(p);
	float c = mix(mix(covered(i), covered(i + ivec2(1, 0)), f.x), mix(covered(i + ivec2(0, 1)), covered(i + ivec2(1, 1)), f.x), f.y);
	COLOR.a *= 1.0 - smoothstep(0.35, 0.65, c);
}
