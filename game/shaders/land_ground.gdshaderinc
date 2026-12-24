// The shape of the ground, for its picture and for how far away it is. One square of 64x64 parts is used for all pieces, small ones near the eye and large
// ones far away; towards its end each piece goes over into the shape of the next larger one, so that one never sees them change.

#include "res://shaders/land.gdshaderinc"

uniform sampler2D heights : filter_linear_mipmap, repeat_disable;  // metres
uniform sampler2D cover : filter_linear_mipmap, repeat_disable;  // wood, everything that grows, how far away buildings are
uniform float crowns = 7.0;  // how high the wood far away, where no single trees stand, lifts the ground

const float ACROSS = 25920.0;  // metres of the whole map
const float STEP = 8.1;  // metres between two heights
const float PARTS = 64.0;

varying vec3 place;

// piece: its corner and size in metres, and how far away it is used.
vec3 ground_at(vec2 grid, vec4 piece) {
	float cell = piece.z / PARTS;
	vec2 at = piece.xy + grid * cell;
	float away = length(at - eye_place.xz);
	float over = clamp((away - 0.85 * piece.w) / (0.13 * piece.w), 0.0, 1.0);
	at -= mod(grid, 2.0) * cell * over;
	float level = log2(cell / STEP) + over;
	vec3 r = vec3(at.x, textureLod(heights, at / ACROSS, level).r, at.y);
	float wooded = away > 200.0 ? textureLod(cover, at / ACROSS, max(level - 1.0, 0.0)).r : 0.0;
	if (wooded > 0.0) {
		r.y += wooded * crowns * (0.35 + 1.3 * cloudy(at / 23.0)) * smoothstep(200.0, 1500.0, away);
	}
	return r;
}
