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

void vertex() {
	place = ground_at(VERTEX.xz * PARTS, INSTANCE_CUSTOM);
	VERTEX = place;
	POSITION = seen(place, sign(PROJECTION_MATRIX[1][1]));
}

// One of the grounds, as large as it is and turned and much larger, so that one does not see it repeat; without its own colour, which is in the smallest of its
// pictures. What is smaller than a pixel is left out, or it would glitter.
vec3 laid(float layer, vec2 p, float metres, float strength, out vec2 way) {
	vec2 a = p / metres;
	vec2 b = mat2(vec2(0.36, 0.93), vec2(-0.93, 0.36)) * p / (metres * 5.3) + 0.37;
	vec3 mean = textureLod(ground, vec3(0.5, 0.5, layer), 12.0).rgb;
	float pixel = length(fwidth(p)) / metres;
	way = (texture(ground_way, vec3(a, layer)).xy * 2.0 - 1.0) * vec2(1.0, -1.0) * strength;
	vec3 c = mix(texture(ground, vec3(a, layer)).rgb / mean, vec3(1.0), smoothstep(0.03, 0.2, pixel));
	vec3 d = mix(texture(ground, vec3(b, layer)).rgb / mean, vec3(1.0), smoothstep(0.15, 1.0, pixel));
	return c * mix(vec3(1.0), d, 0.6);
}

void fragment() {
	vec2 xy = texture(slopes, place.xz / ACROSS).xy * 2.0 - 1.0;
	vec3 base = normalize(vec3(xy.x, sqrt(max(1.0 - dot(xy, xy), 0.01)), xy.y));
	vec3 grows = texture(cover, place.xz / ACROSS).rgb;
	float steep = length(base.xz) / base.y;
	float away = length(place - eye_place);
	float high = place.y;
	float pixel = length(fwidth(place.xz));
	float large = mix(cloudy(place.xz / 260.0 + 5.0), 0.5, smoothstep(60.0, 300.0, pixel));
	float small = mix(cloudy(place.xz / 37.0 + 11.0), 0.5, smoothstep(5.0, 30.0, pixel));
	vec2 way;
	vec2 other;
	vec3 c = sand * laid(0.0, place.xz, 30.0, 0.5, way);
	float much = smoothstep(0.25, 0.75, grows.g + (small - 0.5) * 0.5);
	float is_green = large + (small - 0.5) * 0.4;
	c = mix(c, mix(dry, green, smoothstep(0.35, 0.65, is_green)) * laid(1.0, place.xz, 24.0, 1.0, other), much);
	way = mix(way, other, much);
	// Rock is laid on from the side where it is steep.
	float flat_here = smoothstep(0.75, 0.9, base.y);
	vec2 across;
	vec3 stone = mix(laid(2.0, abs(base.x) > abs(base.z) ? vec2(place.z, -high) : vec2(place.x, -high), 46.0, 1.1, other), laid(2.0, place.xz, 46.0, 1.1, across), flat_here);
	other = mix(other, across, flat_here);
	stone = mix(vec3(dot(stone, vec3(0.3, 0.55, 0.15))), stone, 0.35);  // its stones have many colours
	stone *= mix(rock, bare, smoothstep(bare_from * 0.7, bare_from * 1.3, high + (large - 0.5) * bare_from));
	much = max(smoothstep(rock_slope, rock_slope + 0.25, steep + (small - 0.5) * 0.3), smoothstep(bare_from * 0.8, bare_from * 1.2, high + ((large - 0.5) * 0.6 + (small - 0.5) * 0.3) * bare_from) * 0.85) * smoothstep(1.0, 2.2, high);
	c = mix(c, stone, much);
	way = mix(way, other, much);
	// Wet from the waves.
	c = mix(c, wet * c / max(sand, vec3(0.02)), (1.0 - smoothstep(0.15, 0.9, high + (small - 0.5) * 0.4)) * (1.0 - much));
	vec3 normal = normalize(base + vec3(way.x, 0.0, way.y));
	float free = 1.0;
	if (grows.r > 0.01) {
		vec2 p = place.xz / 128.0;
		vec4 crown = texture(ground, vec3(p, 3.0));
		vec4 crown_way = texture(ground_way, vec3(p, 3.0));
		vec3 leaves = wood * mix(vec3(1.0), crown.rgb / textureLod(ground, vec3(0.5, 0.5, 3.0), 12.0).rgb, 0.8) * mix(0.75, 1.25, large) * mix(vec3(1.0), vec3(1.15, 1.05, 0.7), smoothstep(0.5, 0.8, small));
		vec3 turned = crown_way.xyz * 2.0 - 1.0;
		much = smoothstep(0.35, 0.65, grows.r + (crown_way.a - 0.5) * 0.7);
		c = mix(c, leaves, much);
		normal = normalize(mix(normal, normalize(base * turned.z * 0.8 + vec3(turned.x, 0.0, turned.y) * 1.3 + vec3(0.0, 0.15, 0.0)), much));
		float small_now = clamp(length(fwidth(p)) * 40.0, 0.0, 1.0);
		free = mix(1.0, mix(crown.a, 0.62, small_now * 0.5) * mix(1.0, 0.85, small_now), much);
	}
	vec3 r = c * (sun_colour * clamp(dot(normal, sun) * 0.9 + 0.1, 0.0, 1.0) * mix(1.0, free, 0.55) + all_around(normal) * free);
	ALBEDO = hazy(r, away, high);
	ALPHA = smoothstep(-0.9, 0.05, high);  // the ground shines through shallow water
}
