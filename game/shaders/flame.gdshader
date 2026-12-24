shader_type canvas_item;
// The flame of a candle. It stands in the lower middle of its square and is as high as half of it.

#include "res://shaders/place_light.gdshaderinc"

uniform float burning = 1.0;
varying flat float number;

void vertex() {
	number = COLOR.r * 255.0;  // so that they do not all move together
}

void fragment() {
	float beat = flicker(number * 1.7);
	float high = 0.5 * (1.0 + 2.2 * (beat - 1.0));
	float v = (0.75 - UV.y) / high;
	float lean = 0.05 * sin(TIME * 2.3 + number * 3.3) + 0.03 * sin(TIME * 5.9 + number);
	float inside = clamp(v, 0.0, 1.0);
	float half_width = 0.215 * sqrt(inside) * pow(1.0 - inside, 0.9);
	float u = abs(UV.x - 0.5 - lean * inside * inside) / max(half_width, 0.002);
	float soft = fwidth(UV.x) / max(half_width, 0.002);
	float on = smoothstep(0.0, 0.04, v) * (1.0 - smoothstep(0.93, 1.0, v));
	float body = on * (1.0 - smoothstep(0.75 - soft, 1.0 + soft, u));
	float core = on * (1.0 - smoothstep(0.15, 0.75, u)) * smoothstep(0.02, 0.25, inside) * (1.0 - smoothstep(0.5, 0.95, inside));
	vec3 c = vec3(1.0, 0.56, 0.12) * (0.35 + 0.65 * smoothstep(0.0, 0.25, inside)) + core * vec3(0.25, 0.42, 0.55);
	COLOR = vec4(min(c, vec3(1.0)) * fade, body * burning);
}
