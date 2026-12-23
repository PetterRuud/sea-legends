shader_type spatial;
render_mode unshaded, fog_disabled, cull_disabled, blend_premul_alpha, depth_draw_never, shadows_disabled;
// Wood that flies off where a ball strikes a ship.

#include "res://shaders/puff.gdshaderinc"

uniform sampler2D one : source_color, filter_linear_mipmap, repeat_disable;
uniform float frame = 0.0;

void vertex() {
	metres = placed(VERTEX.xy);
	spot = vec3(metres.x, metres.y + high, 0.0);
	if (mirror < 0.0) {
		UV.x = 1.0 - UV.x;
	}
	POSITION = standing(metres, sign(PROJECTION_MATRIX[1][1]));
}

void fragment() {
	vec2 c = on_canvas(FRAGCOORD.xy, VIEWPORT_SIZE);
	vec4 p = texture(one, in_cell(UV, floor(frame)));
	if (p.a < 0.01 || covered(c) || above_water(c, spot, true) < 0.0) {
		discard;
	}
	ALPHA = p.a * much;
	ALBEDO = mix(p.rgb * (light_up * 0.45 + light_side * 0.45 + sun_colour * 0.7) * 1.7, haze_colour, haze) * ALPHA;
}
