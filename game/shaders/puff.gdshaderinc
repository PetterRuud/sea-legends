// What smoke, shots, splashes and flames share, see new_smoke.gd: pictures that stand at a place on the sea and look at the viewer, as big as they are
// there. `across`, `away` and `water` of ship.gdshaderinc are those of the place.

#include "res://shaders/ship.gdshaderinc"

uniform vec2 size = vec2(10.0);  // metres
uniform vec2 middle = vec2(0.0);  // of the picture, from the place
uniform float mirror = 1.0;  // or -1
uniform float high = 0.0;  // the place above the water
uniform float deep = 0.5;  // where it is among the ships and their parts, as the depth of the picture
uniform float much = 1.0;
uniform float seed = 0.0;

varying vec2 metres;  // from the place

vec2 placed(vec2 corner) {
	return corner * size + vec2(middle.x * mirror, middle.y);
}

vec4 standing(vec2 at, float up) {
	vec4 p = seen(vec3(at.x, at.y + high, 0.0), up);
	p.z = p.w * deep;
	return p;
}

// Moving pictures: sheets of cells, and how things move from one picture to the next (see art/smoke/sheets.py), so that there is always one in between.
uniform vec2 cells = vec2(6.0);
uniform sampler2D ways : filter_linear, repeat_disable;

vec2 in_cell(vec2 uv, float number_of) {
	return (vec2(mod(number_of, cells.x), floor(number_of / cells.x)) + clamp(uv, 0.004, 0.996)) / cells;
}

// Where to look in the picture before and the one after.
void between(vec2 uv, float frame, out vec2 before, out vec2 after, out float part) {
	float one = floor(frame);
	part = frame - one;
	float two = min(one + 1.0, cells.x * cells.y - 1.0);
	vec2 moved = (texture(ways, in_cell(uv, one)).rg - 0.50196) * 0.25;
	before = in_cell(uv - moved * part, one);
	after = in_cell(uv + moved * (1.0 - part), two);
}
