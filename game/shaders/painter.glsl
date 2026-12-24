#[versions]

copy = "#define COPY";
mask = "#define MASK";
spread = "#define SPREAD";
halve = "#define HALVE";
blur = "#define BLUR";
finish = "#define FINISH";

#[compute]
#version 450
// The steps between the networks when a still picture is painted anew, see src/painter.gd.

VERSION_DEFINES

layout(local_size_x = 8, local_size_y = 8) in;
layout(set = 0, binding = 0, rgba8) uniform readonly image2D from;
layout(set = 0, binding = 1, rgba8) uniform readonly image2D second;
layout(set = 0, binding = 2, rgba8) uniform readonly image2D third;
layout(set = 0, binding = 3, rgba8) uniform readonly image2D cover;
layout(set = 0, binding = 4, rgba8) uniform writeonly image2D to;
// from_at and to_at: where the part begins; area: its size in the new picture; low and high: what may be read, up to but without high.
layout(push_constant, std430) uniform Part { ivec2 from_at; ivec2 to_at; ivec2 area; ivec2 low; ivec2 high; int cut_out; int pad; } part;

const float PI = 3.14159265;

vec4 at(ivec2 p) { return imageLoad(from, clamp(p, part.low, part.high - 1)); }

float lanczos(float x) {
	x = abs(x);
	return x < 0.0001 ? 1.0 : x < 3.0 ? 3.0 * sin(PI * x) * sin(PI * x / 3.0) / (PI * PI * x * x) : 0.0;
}

void main() {
	ivec2 id = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(id, part.area))) {
		return;
	}
	vec4 result = vec4(0.0);
#ifdef COPY
	result = at(part.from_at + id);
#endif
#ifdef MASK
	result = vec4(vec3(at(id).a), 1.0);
#endif
#ifdef SPREAD
	// The colours go one pixel further into what has none, which has an alpha of 0.
	result = at(id);
	if (result.a < 0.5) {
		float n = 0.0;
		vec3 sum = vec3(0.0);
		for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
			vec4 v = at(id + ivec2(x, y));
			if (v.a > 0.5) { sum += v.rgb; n++; }
		}
		result = n > 0.0 ? vec4(sum / n, 1.0) : vec4(0.0);
	}
#endif
#ifdef HALVE
	// Half the size, by Lanczos' method.
	ivec2 first = part.from_at + id * 2 - 5;
	vec3 sum = vec3(0.0);
	float all = 0.0;
	for (int y = 0; y < 12; y++) for (int x = 0; x < 12; x++) {
		ivec2 p = first + ivec2(x, y);
		if (any(lessThan(p, part.low)) || any(greaterThanEqual(p, part.high))) continue;
		float w = lanczos((float(x) - 5.5) / 2.0) * lanczos((float(y) - 5.5) / 2.0);
		sum += imageLoad(from, p).rgb * w;
		all += w;
	}
	result = vec4(clamp(sum / all, 0.0, 1.0), 1.0);
#endif
#if defined(BLUR) || defined(FINISH)
	const float SOFT = 2.2;  // pixels
	vec3 sum = vec3(0.0);
	float all = 0.0;
	for (int i = -6; i <= 6; i++) {
		float w = exp(-float(i * i) / (2.0 * SOFT * SOFT));
#ifdef BLUR
		sum += at(part.to_at + id + ivec2(i, 0)).rgb * w;
#else
		sum += at(part.to_at + id + ivec2(0, i)).rgb * w;
#endif
		all += w;
	}
	result = vec4(sum / all, 1.0);
#endif
#ifdef FINISH
	// from: the blurred one of our network for paintings; second: the same, sharp; third: that at half its size, drawn by the port's network. cover: what is there at all.
	ivec2 here = part.to_at + id;
	vec3 painted = imageLoad(second, here).rgb;
	painted = clamp(painted + 1.1 * (painted - result.rgb), 0.0, 1.0);
	result.rgb = mix(painted, imageLoad(third, here).rgb, 0.5);
	if (part.cut_out != 0) {
		result.a = clamp((dot(imageLoad(cover, here).rgb, vec3(1.0 / 3.0)) - 0.5) * 1.6 + 0.5, 0.0, 1.0);
	}
#endif
	imageStore(to, part.to_at + id, result);
}
