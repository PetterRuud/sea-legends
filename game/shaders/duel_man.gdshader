shader_type canvas_item;
// One of the two of a sword fight, at a place between two pictures: a grid is bent along the bones of the nearer one. Where that would show a part of it twice, for example where
// the arm was, there is nothing, or the body of the other picture.
// The painted pictures get round forms by the light of the hour. All places are pixels of the original's picture of the man.

const int BONES = 13;
// Both ends of each bone as it is now and in the picture, y as it looks (1.2 times the lines): of the nearer picture, and of the other one.
uniform vec4 now_1[BONES];
uniform vec4 there_1[BONES];
uniform vec4 now_2[BONES];
uniform vec4 there_2[BONES];
uniform float thick[BONES];  // 0: not used
uniform bool bent = false;

// Painted: colours times alpha, and the forms (native/fencers.h). part: where it is in the original's picture.
uniform sampler2D colour_1 : filter_linear_mipmap, repeat_disable;
uniform sampler2D form_1 : filter_linear_mipmap, repeat_disable;
uniform vec4 part_1 = vec4(0.0, 0.0, 1.0, 1.0);
uniform sampler2D colour_2 : filter_linear_mipmap, repeat_disable;
uniform sampler2D form_2 : filter_linear_mipmap, repeat_disable;
uniform vec4 part_2 = vec4(0.0, 0.0, 1.0, 1.0);
// Or the original's, with its 256 colours.
uniform bool painted = false;
uniform sampler2D old : filter_nearest, repeat_disable;
uniform sampler2D colours : filter_nearest, repeat_disable;
uniform vec2 old_size = vec2(1.0);

uniform vec3 sun = vec3(-0.5, -0.55, 0.67);  // the way to it: right, down, to us
uniform vec3 sun_light = vec3(1.0, 0.95, 0.87);
uniform vec3 sky_light = vec3(0.8, 0.88, 1.0);
uniform vec3 around = vec3(1.0);  // on faces and hands, which stay as they are painted

// Where this is in both pictures; how far off one comes when one goes back from there, and how far it is from the bones, in their thickness: from all, and from those of the body.
varying vec4 in_1;
varying vec4 in_2;
varying float body;

const float BODY = 8.0;  // bones of the body and the legs are thicker

vec4 place_in(vec2 p, vec4 from[BONES], vec4 to[BONES]) {
	vec2 sum = vec2(0.0);
	float all = 0.0;
	vec2 near = vec2(99.0);
	for (int i = 0; i < BONES; i++) {
		if (thick[i] <= 0.0) {
			continue;
		}
		vec2 d = from[i].zw - from[i].xy;
		float len = max(length(d), 0.01);
		vec2 e = to[i].zw - to[i].xy;
		float along = dot(p - from[i].xy, d) / (len * len);
		float side = dot(p - from[i].xy, vec2(-d.y, d.x)) / len;
		float far = length(p - from[i].xy - clamp(along, 0.0, 1.0) * d) / thick[i];
		near = min(near, vec2(far, thick[i] > BODY ? far : 99.0));
		float w = pow(far * far + 0.05, -2.2);
		sum += w * (to[i].xy + along * e + side * vec2(-e.y, e.x) / max(length(e), 0.01));
		all += w;
	}
	return vec4(sum / all, near);
}

void vertex() {
	vec2 tall = vec2(1.0, 1.2);
	in_1 = vec4(VERTEX, 0.0, 0.0);
	in_2 = in_1;
	body = 0.0;
	if (bent) {
		vec2 p = VERTEX * tall;
		vec4 a = place_in(p, now_1, there_1);
		vec4 b = place_in(p, now_2, there_2);
		in_1 = vec4(a.xy / tall, distance(p, place_in(a.xy, there_1, now_1).xy), a.z);
		in_2 = vec4(b.xy / tall, distance(p, place_in(b.xy, there_2, now_2).xy), b.z);
		body = b.w;
	}
	VERTEX *= 2.0 * tall;
}

float seen(vec4 from) {
	return 1.0 - clamp((from.z - 1.5) / 1.5, 0.0, 1.0) * clamp((from.w - 0.8) / 0.4, 0.0, 1.0);
}

vec4 sharp(vec2 p) {
	vec2 corner = floor(p + 0.5);
	vec2 q0 = corner + clamp((p - corner) / max(fwidth(p), vec2(1e-5)), -0.5, 0.5) - 0.5;
	ivec2 i = ivec2(floor(q0));
	vec2 f = q0 - floor(q0);
	vec4 sum = vec4(0.0);
	for (int k = 0; k < 4; k++) {
		ivec2 o = ivec2(k & 1, k >> 1);
		ivec2 q = i + o;
		if (any(lessThan(q, ivec2(0))) || any(greaterThanEqual(q, ivec2(old_size)))) {
			continue;
		}
		int c = int(texelFetch(old, q, 0).r * 255.0 + 0.5);
		if (c > 0) {
			sum += vec4(texelFetch(colours, ivec2(c, 0), 0).rgb, 1.0) * (o.x == 1 ? f.x : 1.0 - f.x) * (o.y == 1 ? f.y : 1.0 - f.y);
		}
	}
	return sum;
}

// The paintings end behind the panel; where they are lifted above it, their last line goes on.
vec4 look(sampler2D from, vec4 part, vec2 p) {
	vec2 uv = (vec2(p.x, min(p.y, part.y + part.w - 1.0)) - part.xy) / part.zw;
	vec2 inside = step(vec2(0.0), uv) * step(uv, vec2(1.0));
	return texture(from, uv, -0.5) * inside.x * inside.y;
}

void fragment() {
	if (!painted) {
		vec4 c = sharp(in_1.xy);
		COLOR = vec4(c.rgb / max(c.a, 0.001) * around, c.a);
	} else {
		vec4 c = look(colour_1, part_1, in_1.xy);
		vec4 f = look(form_1, part_1, in_1.xy);
		if (bent) {
			float first = seen(in_1);
			float second = (1.0 - first) * seen(in_2) * (1.0 - clamp((body - 0.8) / 0.4, 0.0, 1.0));
			c = c * first + look(colour_2, part_2, in_2.xy) * second;
			f = f * first + look(form_2, part_2, in_2.xy) * second;
			c = vec4(c.rgb / max(c.a, 0.001), clamp((c.a - 0.25) / 0.5, 0.0, 1.0));
		} else {
			c.rgb /= max(c.a, 0.001);
		}
		vec3 lit = pow(clamp(c.rgb, 0.0, 1.0), vec3(2.2));
		vec2 n = (f.rg / max(f.a, 0.001) * 255.0 - 128.0) / 127.0;
		vec3 up = vec3(n, sqrt(max(1.0 - dot(n, n), 0.0)));
		vec3 light = max(dot(up, normalize(sun)), 0.0) * sun_light * 1.22 + (0.5 - 0.5 * up.y) * sky_light * 0.42;
		lit *= mix(pow(around, vec3(2.2)), light, f.b / max(f.a, 0.001));
		COLOR = vec4(pow(lit, vec3(1.0 / 2.2)), c.a);
	}
}
