shader_type sky;
// What the brass and the leather of the book mirror: a dark room, a warm window at the upper left and a cool one at the right.

void sky() {
	vec3 d = EYEDIR;
	vec3 room = mix(vec3(0.03, 0.028, 0.03), vec3(0.13, 0.12, 0.12), smoothstep(-0.6, 0.9, d.y));
	float warm = smoothstep(0.7, 0.97, dot(d, normalize(vec3(-0.35, 0.45, 0.85))));
	float cool = smoothstep(0.75, 0.98, dot(d, normalize(vec3(0.9, 0.1, 0.45))));
	COLOR = room + vec3(2.2, 1.75, 1.2) * warm + vec3(0.35, 0.6, 1.0) * cool;
}
