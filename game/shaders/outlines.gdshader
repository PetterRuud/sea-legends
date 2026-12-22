shader_type canvas_item;
// Smooth outlines for the low-resolution pictures (battle, fencing, animations), adapted to Godot.
//
// Hyllian's xBR-lv2 Shader
//
// Copyright (C) 2011-2022 Hyllian - sergiogdb@gmail.com
//
// Permission is hereby granted, free of charge, to any person obtaining a
// copy of this software and associated documentation files (the
// "Software"), to deal in the Software without restriction, including
// without limitation the rights to use, copy, modify, merge, publish,
// distribute, sublicense, and/or sell copies of the Software, and to permit
// persons to whom the Software is furnished to do so, subject to the
// following conditions:
//
// The above copyright notice and this permission notice shall be included in
// all copies or substantial portions of the Software.
//
// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
// IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
// FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL
// THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
// LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
// FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
// DEALINGS IN THE SOFTWARE.
//
// Incorporates some of the ideas from SABR shader. Thanks to Joshua Street.

uniform float equal_below = 0.32;
const float LV2 = 2.3;

const vec4 Ao = vec4( 1.0, -1.0, -1.0, 1.0 );
const vec4 Bo = vec4( 1.0,  1.0, -1.0,-1.0 );
const vec4 Co = vec4( 1.5,  0.5, -0.5, 0.5 );
const vec4 Ax = vec4( 1.0, -1.0, -1.0, 1.0 );
const vec4 Bx = vec4( 0.5,  2.0, -0.5,-2.0 );
const vec4 Cx = vec4( 1.0,  1.0, -0.5, 0.0 );
const vec4 Ay = vec4( 1.0, -1.0, -1.0, 1.0 );
const vec4 By = vec4( 2.0,  0.5, -2.0,-0.5 );
const vec4 Cy = vec4( 2.0,  0.0, -1.0, 0.5 );
const vec4 Ci = vec4(0.25, 0.25, 0.25, 0.25);

const vec3 v2f = vec3(65536.0, 256.0, 1.0); // vec to float encode
const vec3 Y = vec3(0.2627, 0.6780, 0.0593);


vec4 sat(vec4 a) { return clamp(a, 0.0, 1.0); }
struct Four { vec4 r; vec4 g; vec4 b; };

Four four(vec3 a, vec3 b, vec3 c, vec3 d) {
	return Four(vec4(a.r, b.r, c.r, d.r), vec4(a.g, b.g, c.g, d.g), vec4(a.b, b.b, c.b, d.b));
}
vec4 number(Four a) { return a.r * v2f.x + a.g * v2f.y + a.b * v2f.z; }
vec4 dist4(Four a, Four b) { return abs(a.r - b.r) * Y.x + abs(a.g - b.g) * Y.y + abs(a.b - b.b) * Y.z; }
float dist(vec3 a, vec3 b) { return dot(abs(a - b), Y); }
vec4 diff(vec4 a, vec4 b) { return vec4(notEqual(a, b)); }
vec4 LT(vec4 a, vec4 b) { return vec4(lessThan(a, b)); }
vec4 eq(Four a, Four b) { return step(dist4(a, b), vec4(equal_below)); }
vec4 neq(Four a, Four b) { return 1.0 - eq(a, b); }
vec4 weighted_distance(Four a, Four b, Four c, Four d, Four e, Four f, Four g, Four h) {
	return dist4(a, b) + dist4(a, c) + dist4(d, e) + dist4(d, f) + 4.0 * dist4(g, h);
}
vec3 tap(sampler2D tex, ivec2 at, ivec2 last) {
	return texelFetch(tex, clamp(at, ivec2(0), last), 0).rgb;
}

void fragment() {
	ivec2 size = textureSize(TEXTURE, 0);
	ivec2 last = size - 1;
	vec2 at = UV * vec2(size);
	ivec2 o = ivec2(floor(at));
	vec2 fp = at - vec2(o);
	float aa_factor = 2.0 * max(fwidth(at.x), fwidth(at.y));
	vec3 A1 = tap(TEXTURE, o + ivec2(-1, -2), last);
	vec3 B1 = tap(TEXTURE, o + ivec2(0, -2), last);
	vec3 C1 = tap(TEXTURE, o + ivec2(1, -2), last);
	vec3 A = tap(TEXTURE, o + ivec2(-1, -1), last);
	vec3 B = tap(TEXTURE, o + ivec2(0, -1), last);
	vec3 C = tap(TEXTURE, o + ivec2(1, -1), last);
	vec3 D = tap(TEXTURE, o + ivec2(-1, 0), last);
	vec3 M = tap(TEXTURE, o + ivec2(0, 0), last);
	vec3 F = tap(TEXTURE, o + ivec2(1, 0), last);
	vec3 G = tap(TEXTURE, o + ivec2(-1, 1), last);
	vec3 H = tap(TEXTURE, o + ivec2(0, 1), last);
	vec3 I = tap(TEXTURE, o + ivec2(1, 1), last);
	vec3 G5 = tap(TEXTURE, o + ivec2(-1, 2), last);
	vec3 H5 = tap(TEXTURE, o + ivec2(0, 2), last);
	vec3 I5 = tap(TEXTURE, o + ivec2(1, 2), last);
	vec3 A0 = tap(TEXTURE, o + ivec2(-2, -1), last);
	vec3 D0 = tap(TEXTURE, o + ivec2(-2, 0), last);
	vec3 G0 = tap(TEXTURE, o + ivec2(-2, 1), last);
	vec3 C4 = tap(TEXTURE, o + ivec2(2, -1), last);
	vec3 F4 = tap(TEXTURE, o + ivec2(2, 0), last);
	vec3 I4 = tap(TEXTURE, o + ivec2(2, 1), last);
	vec4 edri, edr, edr_l, edr_u, px;
	vec4 irlv0, irlv1, irlv2l, irlv2u;
	vec4 fx, fx_l, fx_u;
	vec3 res1, res2;
	vec4 fx45i, fx45, fx30, fx60;
	Four b = four(B, D, H, F);
	Four c = four(C, A, G, I);
	Four d = four(D, H, F, B);
	Four e = four(M, M, M, M);
	Four f = four(F, B, D, H);
	Four g = four(G, I, C, A);
	Four h = four(H, F, B, D);
	Four i = four(I, C, A, G);

	Four i4 = four(I4, C1, A0, G5);
	Four i5 = four(I5, C4, A1, G0);
	Four h5 = four(H5, F4, B1, D0);
	Four f4 = four(F4, B1, D0, H5);

	vec4 b_   = number(b);
	vec4 c_   = number(c);
	vec4 d_   = b_.yzwx;
	vec4 e_   = number(e);
	vec4 f_   = b_.wxyz;
	vec4 g_   = c_.zwxy;
	vec4 h_   = b_.zwxy;
	vec4 i_   = c_.wxyz;

	vec4 i4_  = number(i4);
	vec4 i5_  = number(i5);
	vec4 h5_  = number(h5);
	vec4 f4_  = h5_.yzwx;

	// These inequations define the line below which interpolation occurs.
	fx    = ( Ao*fp.y + Bo*fp.x );
	fx_l  = ( Ax*fp.y + Bx*fp.x );
	fx_u  = ( Ay*fp.y + By*fp.x );

	irlv0 = diff(e_,f_) * diff(e_,h_);
	irlv1 = irlv0;

	irlv1     = sat(irlv0  * ( neq(f,b) * neq(f,c) + neq(h,d) * neq(h,g) + eq(e,i) * (neq(f,f4) * neq(f,i4) + neq(h,h5) * neq(h,i5)) + eq(e,g) + eq(e,c)) );

	irlv2l = diff(e_,g_) * diff( d_, g_);
	irlv2u = diff(e_,c_) * diff( b_, c_);

	vec4 delta  = vec4(aa_factor);
	vec4 deltaL = vec4(0.5, 1.0, 0.5, 1.0) * aa_factor;
	vec4 deltaU = deltaL.yxwz;

	fx45i = sat( 0.5 + (fx   - Co - Ci) / delta  );
	fx45  = sat( 0.5 + (fx   - Co     ) / delta  );
	fx30  = sat( 0.5 + (fx_l - Cx     ) / deltaL );
	fx60  = sat( 0.5 + (fx_u - Cy     ) / deltaU );
	   
	vec4 wd1 = weighted_distance( e, c,  g, i, h5, f4, h, f);
	vec4 wd2 = weighted_distance( h, d, i5, f, i4,  b, e, i);

	vec4 d_fg = dist4(f, g);
	vec4 d_hc = dist4(h, c);

	edri      = step(wd1, wd2) * irlv0;
	edr       = LT( wd1, wd2) * irlv1 * (1.0 - edri.yzwx * edri.wxyz);
	edr_l     = step( LV2 * d_fg, d_hc ) * irlv2l * edr * ((1.0 - edri.yzwx) * eq(e, c));
	edr_u     = step( LV2 * d_hc, d_fg ) * irlv2u * edr * ((1.0 - edri.wxyz) * eq(e, g));

	fx45i = edri   * fx45i;
	fx45  = edr    * fx45;
	fx30  = edr_l  * fx30;
	fx60  = edr_u  * fx60;

	px = step(dist4(e,f), dist4(e,h));

	vec4 maximos = max(max(fx30, fx60), max(fx45, fx45i));

	res1 = mix(M, mix(H, F, px.x), maximos.x);
	res2 = mix(M, mix(B, D, px.z), maximos.z);

	vec3 res1a = mix(res1, res2, step(dist(M, res1), dist(M, res2)));

	res1 = mix(M, mix(F, B, px.y), maximos.y);
	res2 = mix(M, mix(D, H, px.w), maximos.w);

	vec3 res1b = mix(res1, res2, step(dist(M, res1), dist(M, res2)));

	vec3 res = mix(res1a, res1b, step(dist(M, res1a), dist(M, res1b)));

	COLOR = vec4(res, 1.0);
}
