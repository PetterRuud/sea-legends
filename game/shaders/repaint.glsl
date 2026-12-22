#[versions]

begin = "#define BEGIN\n#define FIRST";
begin_next = "#define BEGIN";
multiply_first = "#define MULTIPLY\n#define IN 1\n#define OUT 16";
multiply = "#define MULTIPLY\n#define IN 16\n#define OUT 16";
multiply_last = "#define MULTIPLY\n#define IN 16\n#define OUT 12";
finish = "#define FINISH";
finish_last = "#define FINISH\n#define LAST";
begin_half = "#define BEGIN\n#define FIRST\n#define HALF";
begin_next_half = "#define BEGIN\n#define HALF";
multiply_first_half = "#define MULTIPLY\n#define IN 1\n#define OUT 16\n#define HALF";
multiply_half = "#define MULTIPLY\n#define IN 16\n#define OUT 16\n#define HALF";
multiply_last_half = "#define MULTIPLY\n#define IN 16\n#define OUT 12\n#define HALF";
finish_half = "#define FINISH\n#define HALF";
finish_last_half = "#define FINISH\n#define LAST\n#define HALF";

#[compute]
#version 450
// The network realesr-animevideov3 (Real-ESRGAN, BSD licence, data/repaint_license.txt), which redraws a picture at four times its
// size: 18 layers of 3x3 convolutions with 64 channels, kept as 16 layers of four in an array of pictures. See src/repaint.gd.
// Each is calculated for blocks of 2x2 pixels by Winograd's method (Lavin and Gray, "Fast Algorithms for Convolutional Neural
// Networks", F(2x2, 3x3)) in three steps, as in the engine ncnn: the 4x4 pixels around a block are transformed; each of these 16
// places is multiplied by a matrix of its own; the products are transformed back. What takes the time is reading pictures.
// Values are not kept in arrays with a changing index, because these do not stay in the fast registers.

VERSION_DEFINES

// Half floats are faster, but Godot cannot say which graphics cards have them.
#ifdef HALF
#extension GL_EXT_shader_explicit_arithmetic_types_float16 : require
#define real float16_t
#define real3 f16vec3
#define real4 f16vec4
#define real4x4 f16mat4
#define unpack unpackFloat2x16
#else
#define real float
#define real3 vec3
#define real4 vec4
#define real4x4 mat4
#define unpack unpackHalf2x16
#endif

layout(local_size_x = 8, local_size_y = 8) in;
layout(set = 0, binding = 0, rgba8) uniform restrict readonly image2D picture;
layout(set = 0, binding = 1, rgba16f) uniform restrict readonly image2DArray from;
#ifdef LAST
layout(set = 0, binding = 2, rgba8) uniform restrict writeonly image2D to;
#else
layout(set = 0, binding = 2, rgba16f) uniform restrict writeonly image2DArray to;
#endif
#ifdef MULTIPLY
// Half floats, for one place: for each four channels in, each four out: a matrix.
layout(set = 0, binding = 3, std140) uniform Weights { uvec4 data[IN * OUT * 2]; } weights;
#else
// Offsets and slopes.
layout(set = 0, binding = 3, std140) uniform Weights { uvec4 data[16]; } weights;
#endif
// start: the first pixel; blocks: how many of 2x2; whole: the picture; grid: how far the 16 places are apart.
layout(push_constant, std430) uniform Part { ivec2 start; ivec2 blocks; ivec2 whole; ivec2 grid; int place; int pad0; int pad1; int pad2; } part;

real4 low(uvec4 v) { return real4(unpack(v.x), unpack(v.y)); }
real4 high(uvec4 v) { return real4(unpack(v.z), unpack(v.w)); }

real4 load(ivec2 at, int i) {
	if (any(lessThan(at, ivec2(0))) || any(greaterThanEqual(at, part.whole))) {
		return real4(real(0.0));
	}
#ifdef FIRST
	return real4(real3(imageLoad(picture, at).rgb), real(0.0));
#else
	return real4(imageLoad(from, ivec3(at, i)));
#endif
}

void main() {
	ivec3 id = ivec3(gl_GlobalInvocationID);
	if (any(greaterThanEqual(id.xy, part.blocks))) {
		return;
	}
	ivec2 at = part.start + id.xy * 2;
#ifdef BEGIN
#define NEAR(n, x, y) real4 n = load(at + ivec2(x, y), id.z);
	NEAR(n0, -1, -1) NEAR(n1, 0, -1) NEAR(n2, 1, -1) NEAR(n3, 2, -1)
	NEAR(n4, -1, 0) NEAR(n5, 0, 0) NEAR(n6, 1, 0) NEAR(n7, 2, 0)
	NEAR(n8, -1, 1) NEAR(n9, 0, 1) NEAR(n10, 1, 1) NEAR(n11, 2, 1)
	NEAR(n12, -1, 2) NEAR(n13, 0, 2) NEAR(n14, 1, 2) NEAR(n15, 2, 2)
	// Rows, then columns.
#define TURN(p, q, r, s) { real4 t0 = p - r, t1 = q + r, t2 = r - q, t3 = s - q; p = t0; q = t1; r = t2; s = t3; }
	TURN(n0, n1, n2, n3) TURN(n4, n5, n6, n7) TURN(n8, n9, n10, n11) TURN(n12, n13, n14, n15)
	TURN(n0, n4, n8, n12) TURN(n1, n5, n9, n13) TURN(n2, n6, n10, n14) TURN(n3, n7, n11, n15)
#define PUT(n, x, y) imageStore(to, ivec3(id.xy + ivec2(x, y) * part.grid, id.z), vec4(n));
	PUT(n0, 0, 0) PUT(n1, 1, 0) PUT(n2, 2, 0) PUT(n3, 3, 0)
	PUT(n4, 0, 1) PUT(n5, 1, 1) PUT(n6, 2, 1) PUT(n7, 3, 1)
	PUT(n8, 0, 2) PUT(n9, 1, 2) PUT(n10, 2, 2) PUT(n11, 3, 2)
	PUT(n12, 0, 3) PUT(n13, 1, 3) PUT(n14, 2, 3) PUT(n15, 3, 3)
#endif
#ifdef MULTIPLY
	ivec2 here = id.xy + ivec2(part.place % 4, part.place / 4) * part.grid;
	real4 s0 = real4(real(0.0)); real4 s1 = real4(real(0.0)); real4 s2 = real4(real(0.0)); real4 s3 = real4(real(0.0));
	real4 s4 = real4(real(0.0)); real4 s5 = real4(real(0.0)); real4 s6 = real4(real(0.0)); real4 s7 = real4(real(0.0));
	real4 s8 = real4(real(0.0)); real4 s9 = real4(real(0.0)); real4 s10 = real4(real(0.0)); real4 s11 = real4(real(0.0));
#if OUT == 16
	real4 s12 = real4(real(0.0)); real4 s13 = real4(real(0.0)); real4 s14 = real4(real(0.0)); real4 s15 = real4(real(0.0));
#endif
	int w = 0;
	for (int i = 0; i < IN; i++) {
		real4 v = real4(imageLoad(from, ivec3(here, i)));
#define ADD(s, o) s += real4x4(low(weights.data[w + o * 2]), high(weights.data[w + o * 2]), low(weights.data[w + o * 2 + 1]), high(weights.data[w + o * 2 + 1])) * v;
		ADD(s0, 0) ADD(s1, 1) ADD(s2, 2) ADD(s3, 3)
		ADD(s4, 4) ADD(s5, 5) ADD(s6, 6) ADD(s7, 7)
		ADD(s8, 8) ADD(s9, 9) ADD(s10, 10) ADD(s11, 11)
#if OUT == 16
		ADD(s12, 12) ADD(s13, 13) ADD(s14, 14) ADD(s15, 15)
#endif
		w += OUT * 2;
	}
	imageStore(to, ivec3(here, 0), vec4(s0)); imageStore(to, ivec3(here, 1), vec4(s1)); imageStore(to, ivec3(here, 2), vec4(s2)); imageStore(to, ivec3(here, 3), vec4(s3));
	imageStore(to, ivec3(here, 4), vec4(s4)); imageStore(to, ivec3(here, 5), vec4(s5)); imageStore(to, ivec3(here, 6), vec4(s6)); imageStore(to, ivec3(here, 7), vec4(s7));
	imageStore(to, ivec3(here, 8), vec4(s8)); imageStore(to, ivec3(here, 9), vec4(s9)); imageStore(to, ivec3(here, 10), vec4(s10)); imageStore(to, ivec3(here, 11), vec4(s11));
#if OUT == 16
	imageStore(to, ivec3(here, 12), vec4(s12)); imageStore(to, ivec3(here, 13), vec4(s13)); imageStore(to, ivec3(here, 14), vec4(s14)); imageStore(to, ivec3(here, 15), vec4(s15));
#endif
#endif
#ifdef FINISH
#define GET(n, x, y, i) real4 n = real4(imageLoad(from, ivec3(id.xy + ivec2(x, y) * part.grid, i)));
#define BACK(layer, p0, p1, p2, p3) real4 p0, p1, p2, p3; { \
	GET(m0, 0, 0, layer) GET(m1, 1, 0, layer) GET(m2, 2, 0, layer) GET(m3, 3, 0, layer) \
	GET(m4, 0, 1, layer) GET(m5, 1, 1, layer) GET(m6, 2, 1, layer) GET(m7, 3, 1, layer) \
	GET(m8, 0, 2, layer) GET(m9, 1, 2, layer) GET(m10, 2, 2, layer) GET(m11, 3, 2, layer) \
	GET(m12, 0, 3, layer) GET(m13, 1, 3, layer) GET(m14, 2, 3, layer) GET(m15, 3, 3, layer) \
	real4 even0 = m0 + m1 + m2, odd0 = m1 - m2 + m3; \
	real4 even1 = m4 + m5 + m6, odd1 = m5 - m6 + m7; \
	real4 even2 = m8 + m9 + m10, odd2 = m9 - m10 + m11; \
	real4 even3 = m12 + m13 + m14, odd3 = m13 - m14 + m15; \
	real4 offset = low(weights.data[layer]); \
	p0 = even0 + even1 + even2 + offset; p1 = odd0 + odd1 + odd2 + offset; p2 = even1 - even2 + even3 + offset; p3 = odd1 - odd2 + odd3 + offset; }
#ifdef LAST
	// One line of the 4x4 pixels made from each: its red, green and blue.
	BACK(id.z, r0, r1, r2, r3)
	BACK(id.z + 4, g0, g1, g2, g3)
	BACK(id.z + 8, b0, b1, b2, b3)
#define PUT(p, r, g, b) if (all(lessThan(p, part.whole))) { \
	vec3 old = imageLoad(picture, p).rgb; \
	for (int x = 0; x < 4; x++) imageStore(to, p * 4 + ivec2(x, id.z), vec4(clamp(old + vec3(r[x], g[x], b[x]), 0.0, 1.0), 1.0)); }
	PUT(at, r0, g0, b0)
	PUT((at + ivec2(1, 0)), r1, g1, b1)
	PUT((at + ivec2(0, 1)), r2, g2, b2)
	PUT((at + ivec2(1, 1)), r3, g3, b3)
#else
	BACK(id.z, v0, v1, v2, v3)
	real4 slope = high(weights.data[id.z]);
#define PUT(p, v) imageStore(to, ivec3(p, id.z), vec4(mix(v * slope, v, greaterThan(v, real4(real(0.0))))));
	PUT(at, v0) PUT(at + ivec2(1, 0), v1) PUT(at + ivec2(0, 1), v2) PUT(at + ivec2(1, 1), v3)
#endif
#endif
}
