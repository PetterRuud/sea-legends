shader_type canvas_item;
// What is left of the original's picture on a page of the menus: everything that lies on the wood and is not drawn anew. As even pixels, see sharp.gdshader.

uniform sampler2D front : filter_nearest, repeat_disable;  // white where the original has to be seen, 640x480
uniform bool page = true;  // without one, only inside of these boxes
uniform vec4 boxes[4];
varying vec2 at;

void vertex() {
	at = UV * vec2(640.0, 480.0);
}

float seen(ivec2 p) { return texelFetch(front, clamp(p, ivec2(0), ivec2(639, 479)), 0).r; }

void fragment() {
	vec2 size = vec2(textureSize(TEXTURE, 0));
	vec2 p = UV * size;
	vec2 corner = floor(p + 0.5);
	COLOR = vec4(textureLod(TEXTURE, (corner + clamp((p - corner) / max(fwidth(p), vec2(1e-5)), -0.5, 0.5)) / size, 0.0).rgb, 1.0);
	vec2 q = at - 0.5;
	ivec2 i = ivec2(floor(q));
	vec2 f = fract(q);
	float a = mix(mix(seen(i), seen(i + ivec2(1, 0)), f.x), mix(seen(i + ivec2(0, 1)), seen(i + ivec2(1, 1)), f.x), f.y);
	bool inside = page;
	for (int k = 0; k < 4 && !page; k++) inside = inside || (all(greaterThan(at, boxes[k].xy)) && all(lessThan(at, boxes[k].xy + boxes[k].zw)));
	COLOR.a = inside ? smoothstep(0.35, 0.65, a) : 0.0;
}
