// Trees and bushes: pictures from four sides (art/land_trees.py) that always turn to the eye.

#include "res://shaders/land.gdshaderinc"

uniform sampler2D leaves : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 rects[64];  // of each side of each kind: corner and size in the picture
uniform vec4 sizes[64];  // the same in metres, and where the stem stands
uniform float reach = 2500.0;  // how far away they are seen

varying vec3 place;
varying vec3 right;
varying vec3 back;
varying float shade;

// plant: kind, the way it faces, how light it is, its size. Returns where in the picture.
vec2 stand(mat4 at, vec4 plant, vec2 corner, out vec3 where, out vec3 rightward, out vec3 backward) {
	vec3 foot = at[3].xyz;
	vec2 to = foot.xz - eye_place.xz;
	float away = length(to);
	to /= max(away, 0.1);
	backward = vec3(-to.x, 0.0, -to.y);
	rightward = vec3(-to.y, 0.0, to.x);
	int i = int(plant.x + 0.5) * 4 + int(floor(fract(atan(to.y, to.x) / TAU + plant.y) * 4.0));
	vec2 p = (corner * sizes[i].xy - sizes[i].zw) * plant.w * (1.0 - smoothstep(reach * 0.85, reach, away));
	p.x += 0.0012 * p.y * p.y * sin(TIME * 1.1 + foot.x * 0.05 + foot.z * 0.03);
	where = foot + rightward * p.x + vec3(0.0, p.y, 0.0);
	return rects[i].xy + vec2(corner.x, 1.0 - corner.y) * rects[i].zw;
}
