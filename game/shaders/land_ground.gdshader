shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled, depth_draw_always;
// The ground of the new land: sand, what grows on it, rock and woods, by height, steepness and what the map says.

#include "res://shaders/land_ground.gdshaderinc"

uniform sampler2D slopes : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2DArray ground : source_color, filter_linear_mipmap_anisotropic, repeat_enable;  // sand, open land, rock, wood
uniform sampler2DArray ground_way : filter_linear_mipmap_anisotropic, repeat_enable;

uniform vec3 sand : source_color = vec3(0.894, 0.831, 0.690);
uniform vec3 wet : source_color = vec3(0.651, 0.573, 0.447);
uniform vec3 dry : source_color = vec3(0.502, 0.510, 0.275);  // open land
uniform vec3 green : source_color = vec3(0.329, 0.439, 0.173);
uniform vec3 wood : source_color = vec3(0.196, 0.329, 0.125);
uniform vec3 rock : source_color = vec3(0.439, 0.392, 0.329);
uniform vec3 bare : source_color = vec3(0.502, 0.463, 0.408);  // rock high up
uniform float rock_slope = 0.6;  // how steep it is where rock begins
uniform float bare_from = 620.0;  // metres

varying float clouds;  // slow changes of the colours; the squares of the ground are small enough for them

void vertex() {
	place = ground_at(VERTEX.xz * PARTS, INSTANCE_CUSTOM);
	clouds = cloudy(place.xz / 260.0 + 5.0);
	VERTEX = place;
	POSITION = seen(place, sign(PROJECTION_MATRIX[1][1]));
}

// One of the grounds, as large as it is and turned and much larger, so that one does not see it repeat; without its own colour, which is in the smallest of its
// pictures. What is smaller than a pixel is left out, or it would glitter. px, py: how p changes from one pixel to the next; the pictures are only read where
// they are seen, and there the graphics card does not know it.
vec3 laid(float layer, vec2 p, vec2 px, vec2 py, float metres, float strength, out vec2 way) {
	float pixel = length(abs(px) + abs(py)) / metres;
	way = (textureGrad(ground_way, vec3(p / metres, layer), px / metres, py / metres).xy * 2.0 - 1.0) * vec2(1.0, -1.0) * strength;
	if (pixel >= 1.0) {
		return vec3(1.0);
	}
	vec3 mean = textureLod(ground, vec3(0.5, 0.5, layer), 12.0).rgb;
	mat2 turned = mat2(vec2(0.36, 0.93), vec2(-0.93, 0.36)) / (metres * 5.3);
	vec3 c = mix(textureGrad(ground, vec3(turned * p + 0.37, layer), turned * px, turned * py).rgb / mean, vec3(1.0), smoothstep(0.15, 1.0, pixel));
	c = mix(vec3(1.0), c, 0.6);
	if (pixel < 0.2) {
		c *= mix(textureGrad(ground, vec3(p / metres, layer), px / metres, py / metres).rgb / mean, vec3(1.0), smoothstep(0.03, 0.2, pixel));
	}
	return c;
}

// Its light as the screen gets it.
vec3 lit(vec3 px, vec3 py) {
	vec2 at = place.xz / ACROSS;
	vec2 xy = textureGrad(slopes, at, px.xz / ACROSS, py.xz / ACROSS).xy * 2.0 - 1.0;
	vec3 base = normalize(vec3(xy.x, sqrt(max(1.0 - dot(xy, xy), 0.01)), xy.y));
	vec3 grows = textureGrad(cover, at, px.xz / ACROSS, py.xz / ACROSS).rgb;
	float steep = length(base.xz) / base.y;
	float high = place.y;
	float pixel = length(abs(px.xz) + abs(py.xz));
	float large = mix(clouds, 0.5, smoothstep(60.0, 300.0, pixel));
	float small = 0.5;
	if (pixel < 30.0 && (grows.r + grows.g > 0.0 || steep > rock_slope - 0.15 || high < 1.1 || high > bare_from * 0.3)) {  // or it changes nothing
		small = mix(cloudy(place.xz / 37.0 + 11.0), 0.5, smoothstep(5.0, 30.0, pixel));
	}
	// How much of each lies over those before it.
	float much_green = smoothstep(0.25, 0.75, grows.g + (small - 0.5) * 0.5);
	float much_rock = max(smoothstep(rock_slope, rock_slope + 0.25, steep + (small - 0.5) * 0.3), smoothstep(bare_from * 0.8, bare_from * 1.2, high + ((large - 0.5) * 0.6 + (small - 0.5) * 0.3) * bare_from) * 0.85) * smoothstep(1.0, 2.2, high);
	float much_wood = 0.0;
	vec2 p = place.xz / 128.0;
	vec4 crown_way;
	if (grows.r > 0.01) {
		crown_way = textureGrad(ground_way, vec3(p, 3.0), px.xz / 128.0, py.xz / 128.0);
		much_wood = smoothstep(0.35, 0.65, grows.r + (crown_way.a - 0.5) * 0.7);
	}
	vec3 c = vec3(0.0);
	vec3 normal = base;
	float free = 1.0;
	if (much_wood < 1.0) {
		vec2 way = vec2(0.0);
		vec2 other;
		if (much_rock < 1.0) {
			if (much_green < 1.0) {
				c = sand * laid(0.0, place.xz, px.xz, py.xz, 30.0, 0.5, way);
			}
			if (much_green > 0.0) {
				float is_green = large + (small - 0.5) * 0.4;
				c = mix(c, mix(dry, green, smoothstep(0.35, 0.65, is_green)) * laid(1.0, place.xz, px.xz, py.xz, 24.0, 1.0, other), much_green);
				way = mix(way, other, much_green);
			}
		}
		if (much_rock > 0.0) {
			// Rock is laid on from the side where it is steep.
			float flat_here = smoothstep(0.75, 0.9, base.y);
			vec3 stone = vec3(0.0);
			vec2 across = vec2(0.0);
			if (flat_here < 1.0) {
				bool east = abs(base.x) > abs(base.z);
				stone = laid(2.0, east ? vec2(place.z, -high) : vec2(place.x, -high), east ? vec2(px.z, -px.y) : vec2(px.x, -px.y), east ? vec2(py.z, -py.y) : vec2(py.x, -py.y), 46.0, 1.1, across);
			}
			if (flat_here > 0.0) {
				stone = mix(stone, laid(2.0, place.xz, px.xz, py.xz, 46.0, 1.1, other), flat_here);
				across = mix(across, other, flat_here);
			}
			stone = mix(vec3(dot(stone, vec3(0.3, 0.55, 0.15))), stone, 0.35);  // its stones have many colours
			stone *= mix(rock, bare, smoothstep(bare_from * 0.7, bare_from * 1.3, high + (large - 0.5) * bare_from));
			c = mix(c, stone, much_rock);
			way = mix(way, across, much_rock);
		}
		// Wet from the waves.
		c = mix(c, wet * c / max(sand, vec3(0.02)), (1.0 - smoothstep(0.15, 0.9, high + (small - 0.5) * 0.4)) * (1.0 - much_rock));
		normal = normalize(base + vec3(way.x, 0.0, way.y));
	}
	if (much_wood > 0.0) {
		vec4 crown = textureGrad(ground, vec3(p, 3.0), px.xz / 128.0, py.xz / 128.0);
		vec3 leaves = wood * mix(vec3(1.0), crown.rgb / textureLod(ground, vec3(0.5, 0.5, 3.0), 12.0).rgb, 0.8) * mix(0.75, 1.25, large) * mix(vec3(1.0), vec3(1.15, 1.05, 0.7), smoothstep(0.5, 0.8, small));
		vec3 turned = crown_way.xyz * 2.0 - 1.0;
		c = mix(c, leaves, much_wood);
		normal = normalize(mix(normal, normalize(base * turned.z * 0.8 + vec3(turned.x, 0.0, turned.y) * 1.3 + vec3(0.0, 0.15, 0.0)), much_wood));
		float small_now = clamp(pixel / 128.0 * 40.0, 0.0, 1.0);
		free = mix(1.0, mix(crown.a, 0.62, small_now * 0.5) * mix(1.0, 0.85, small_now), much_wood);
	}
	vec3 r = c * (sun_colour * clamp(dot(normal, sun) * 0.9 + 0.1, 0.0, 1.0) * mix(1.0, free, 0.55) + all_around(normal) * free);
	return hazy(r, length(place - eye_place), high);
}

void fragment() {
	vec3 px = dFdx(place);
	vec3 py = dFdy(place);
	ALPHA = smoothstep(-0.9, 0.05, place.y);  // the ground shines through shallow water
	ALBEDO = vec3(0.0);
	if (ALPHA > 0.0) {
		ALBEDO = lit(px, py);
	}
}
