shader_type canvas_item;
// The ground of the map of a battle (new_battle_map.gd), large or small: a colour for each height, as in the original, with soft light from the upper left on the
// hills and on the waves. All of it, the coast too, comes from the original's own heights: native/land.h has ridges, gullies and sandbanks between them, which
// belong to the view from the deck but would only mislead here.

uniform sampler2D map : filter_linear_mipmap, repeat_disable;  // the original's heights for each of its 800x800 places; the land begins at 40
uniform sampler2D ramp : filter_linear, repeat_disable;  // the colours for the original's heights
uniform sampler2D grain : filter_linear_mipmap, repeat_enable;  // the light on waves, sand and woods
uniform bool land = true;  // there is some; or it is all deep sea
uniform vec2 middle;  // of the world, in points of the heights
uniform vec4 area;  // the corner and the size of what is drawn, in points of the heights from the middle
uniform float zoom = 1.0;  // 1 when a pixel of the original is 200 units of the world
uniform float relief = 0.07;  // how much light and shadow the hills have
uniform bool large = false;  // on the large map all water is as in the original's picture of the sea: light at the upper left, dark at the lower right
uniform float detail = 1.0;  // how much one sees of the waves and the grain
uniform vec4 limits = vec4(-1.0, -1.0, 1e6, 1e6);  // where the battle can be, in the same points; darker outside

const float POINTS = 3200.0;  // as many as native/land.h has
const float STEP = 8.1;  // metres between them
const float PLACE = 4.0;  // points
const float COAST = 39.5;
const float METRES = 0.42;  // in one step of the original's heights

vec3 of_height(float h) {
	return texture(ramp, vec2(h / 255.0, 0.5)).rgb;
}

// The colour of the original's picture of the sea at a place of the large map, without its waves: fitted to it.
vec3 open_sea(vec2 at) {
	return (vec3(74.7, 162.1, 197.7) + at.x * vec3(-40.3, -59.0, -70.0) + at.y * vec3(-33.1, -47.1, -56.0) + at.x * at.y * vec3(29.4, 40.7, 47.8)
			+ at.x * at.x * vec3(5.5, 5.4, 7.9) + at.y * at.y * vec3(2.4, 0.9, 2.0)) / 255.0;
}

// Heights as a smooth surface (cubic B-splines): x and y how fast they rise from one point to the next, and z the height.
vec3 smooth_ground(sampler2D from, vec2 at, float lod) {
	float points = float(textureSize(from, 0).x) * exp2(-lod);
	vec2 p = at * points - 0.5;
	vec2 i = floor(p);
	vec2 f = p - i;
	vec2 g = 1.0 - f;
	vec2 near = g * g * g / 6.0;
	vec2 far = f * f * f / 6.0;
	vec2 a = near + (4.0 - 6.0 * f * f + 3.0 * f * f * f) / 6.0;  // the weight of the first two, and where between them
	vec2 b = 1.0 - a;
	vec2 pa = (i + 0.5 - near / a) / points;
	vec2 pb = (i + 1.5 + far / b) / points;
	vec2 da = -g * g / 2.0 + f * (3.0 * f - 4.0) / 2.0;  // the same for how fast it rises; the other two have the opposite weight
	vec2 qa = (i - 0.5 + f * (3.0 * f - 4.0) / 2.0 / da) / points;
	vec2 qb = (i + 1.5 + f * f / 2.0 / -da) / points;
	float high = a.y * (a.x * textureLod(from, vec2(pa.x, pa.y), lod).r + b.x * textureLod(from, vec2(pb.x, pa.y), lod).r) + b.y * (a.x * textureLod(from, vec2(pa.x, pb.y), lod).r + b.x * textureLod(from, vec2(pb.x, pb.y), lod).r);
	float x = -da.x * (a.y * (textureLod(from, vec2(qb.x, pa.y), lod).r - textureLod(from, vec2(qa.x, pa.y), lod).r) + b.y * (textureLod(from, vec2(qb.x, pb.y), lod).r - textureLod(from, vec2(qa.x, pb.y), lod).r));
	float y = -da.y * (a.x * (textureLod(from, vec2(pa.x, qb.y), lod).r - textureLod(from, vec2(pa.x, qa.y), lod).r) + b.x * (textureLod(from, vec2(pb.x, qb.y), lod).r - textureLod(from, vec2(pb.x, qa.y), lod).r));
	return vec3(x, y, high);
}

// How light a slope is, with the light from the upper left; 1 on level ground.
float lit(vec2 rise) {
	vec3 n = normalize(vec3(rise, 1.0));
	return (n.x * 0.5 + n.y * 0.55 + 0.72 * n.z) / 0.72;
}

void fragment() {
	vec2 p = middle + area.xy + UV * area.zw;
	float pixel = fwidth(p.x) * STEP;  // metres
	// The pattern keeps its size on the screen, but stays where it is when the map moves: two sizes, one going over into the other.
	float size = log2(zoom);
	vec2 q = p * (512.0 / 200.0 / 128.0);
	vec3 light = mix(texture(grain, q * exp2(-floor(size))), texture(grain, q * exp2(-floor(size) - 1.0) + 0.37), smoothstep(0.0, 1.0, fract(size))).rgb * 2.0 - 1.0;
	light *= detail;
	vec2 within = POINTS - abs(POINTS - abs(p));  // beyond the end of the world: the same the other way round
	float shade = any(lessThan(p, vec2(0.0))) || any(greaterThan(p, vec2(POINTS))) ? 0.72 : 1.0;
	float h = 0.0;  // smooth, for the hills
	float exact = 0.0;  // sharper, for the coast and the sea: the smallest islands and ponds stay as large as they are
	vec2 rise = vec2(0.0);  // for each place
	vec2 exact_rise = vec2(0.0);
	if (land) {
		// The original has its heights at the upper left corners of the places. They are whole numbers, so half of it is smoothed a little more.
		vec2 at = (within + 0.5 * PLACE) / POINTS;
		float lod = floor(max(log2(pixel / (STEP * PLACE)), 0.0));
		vec3 near = 255.0 * smooth_ground(map, at, lod) / vec3(exp2(lod), exp2(lod), 1.0);
		vec3 soft = 255.0 * smooth_ground(map, at, lod + 1.0) / vec3(exp2(lod + 1.0), exp2(lod + 1.0), 1.0);
		h = mix(near.z, soft.z, 0.5);
		rise = soft.xy;
		exact = near.z + 0.6 * (near.z - soft.z);
		exact_rise = near.xy + 0.6 * (near.xy - soft.xy);
	}
	vec3 sea = (large ? open_sea(UV) : of_height(clamp(exact + light.r * 0.8, 0.0, 39.6))) * (1.0 + 0.17 * light.r);
	vec3 c = sea;
	if (exact > COAST - 3.0) {
		float hills = smoothstep(44.0, 56.0, h);
		float woods = smoothstep(140.0, 155.0, h);
		vec3 dry = of_height(max(h + 0.8 * mix(light.g, light.b, woods), 40.0));
		dry *= mix(1.0, clamp(lit(rise * relief / (1.0 + 0.12 * length(rise))), 0.82, 1.18), mix(0.4, 1.0, hills));
		dry *= 1.0 + mix(0.07 * light.g, 0.08 * light.b, woods);
		float over = (exact - COAST) * METRES;
		float slope = length(exact_rise) * METRES / (STEP * PLACE);
		float steep = max(slope, 0.006) * pixel;  // how much higher the next pixel is, in metres
		float wash = light.r * min(0.10, slope * 3.0 * zoom);  // the waves on the beach, a pixel of the original at most
		float away = max(over - wash, 0.0) / max(slope, 0.002);  // metres from the water
		dry = mix(dry, vec3(1.0, 0.94, 0.85), 0.42 * detail * exp(-pow(away / (13.0 * zoom), 2.0)));  // the light edge where the waves end, equally wide everywhere
		c = mix(sea, dry, smoothstep(-0.6, 0.6, (over - wash) / steep));
	}
	if (any(lessThan(p, limits.xy)) || any(greaterThan(p, limits.zw))) {
		shade *= 0.62;
	}
	COLOR = vec4(c * shade, 1.0) * COLOR;
}
