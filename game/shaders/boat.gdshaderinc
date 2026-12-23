// What the parts of a rowing boat share.

#include "res://shaders/ship.gdshaderinc"

const float LONG = 9.4;

varying vec3 eye_in;  // where the eye is, in the boat

// The lines of the hull, as in art/boats.py; t: 0 at the stern, 1 at the bow.
float half_wide(float t) {
	return t < 0.45 ? 1.275 * (1.0 - 0.40 * pow((0.45 - t) / 0.45, 2.1)) : 0.035 + 1.24 * pow(max(1.0 - pow(min((t - 0.45) / 0.55, 1.0), 2.4), 0.0), 0.86);
}

float rail(float t) {
	return 0.60 + 0.32 * pow(max(0.0, (0.42 - t) / 0.42), 2.0) + 0.52 * pow(max(0.0, (t - 0.42) / 0.58), 2.0);
}

vec3 eye_from(mat4 model) {
	vec3 e = vec3(0.0, eye - water, -max(away, nearest));
	vec3 w = vec3(-sight.y * e.x + sight.x * e.z, e.y, sight.x * e.x + sight.y * e.z);
	return transpose(mat3(model)) * w;
}

// What is inside the boat is seen only over the rail. Without this it would show through where the water hides the side of the boat; and the sea never
// stands inside, whatever the waves do.
bool behind_the_side() {
	vec3 way = eye_in - inside;
	way *= 0.22 / max(length(way.xz), 0.01);
	vec3 p = inside;
	for (int k = 0; k < 44; k++) {
		vec3 q = p + way;
		float t = 0.5 - q.z / LONG;
		if (t < 0.0 || t > 1.0 || abs(q.x) > half_wide(t)) {
			for (int j = 0; j < 4; j++) {
				way *= 0.5;
				q = p + way;
				t = 0.5 - q.z / LONG;
				p = t < 0.0 || t > 1.0 || abs(q.x) > half_wide(t) ? p : q;
			}
			return p.y < rail(clamp(0.5 - p.z / LONG, 0.0, 1.0)) - 0.03;
		}
		p = q;
	}
	return false;
}

bool within() {
	float t = 0.5 - inside.z / LONG;
	return t > 0.0 && t < 1.0 && abs(inside.x) < half_wide(t);
}
