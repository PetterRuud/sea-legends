shader_type canvas_item;
// A new deck or gun over a sea battle. Where the game has drawn something on top of its own deck, this one has a hole, and the picture shows through.
// At night the lanterns at the stern are lit.

uniform sampler2D broken : filter_linear_mipmap, repeat_disable;  // the same view of the deck, all of it shot to pieces
uniform sampler2D damage : filter_linear, repeat_disable;  // how much of that shows where
uniform bool damaged = false;
uniform sampler2D front : filter_nearest, repeat_disable;  // the middle 320x200 pixels of the original
uniform vec2 middle;  // of the picture, where 2x2.4 is one pixel
uniform float painting = 0.288;  // from the pixels of the paintings, 4000 wide, to this
uniform vec4 lamps[3];  // the middle of the glass in the painting, half its width and height
uniform vec3 burning = vec3(0.0);  // how bright each of them is
uniform vec3 light = vec3(1.0);  // of the hour, with which the painting is multiplied already

varying vec2 at;
varying vec2 place;

void vertex() {
	at = (VERTEX - middle) / vec2(640.0, 480.0) + 0.5;
	place = vec2((VERTEX.x - middle.x) / painting + 2000.0, VERTEX.y / painting);
}

void fragment() {
	bool deck = TEXTURE_PIXEL_SIZE.x < 0.001;  // and not a gun, which is less than 1000 wide
	if (deck && damaged) {
		vec4 whole = texture(TEXTURE, UV);
		vec4 other = texture(broken, UV);
		float share = texture(damage, UV).r;
		float a = mix(whole.a, other.a, share);
		COLOR = vec4(mix(whole.rgb * whole.a, other.rgb * other.a, share) / max(a, 0.001) * light, a);
	}
	if (burning.x + burning.y + burning.z > 0.0) {
		vec3 c = COLOR.rgb;
		vec3 own = c / max(light, vec3(0.01));
		float bright = dot(own, vec3(0.333));
		float wood = 0.15 + 0.85 * clamp((c.r - c.b + 0.012) / 0.03, 0.0, 1.0);  // and not metal
		float warm = 0.0;
		float halo = 0.0;
		for (int i = 0; i < 3; i++) {
			float size = lamps[i].z / 100.0;  // the middle one is the largest
			vec2 d = place - lamps[i].xy;
			float flicker = burning[i] * (1.0 + 0.05 * sin(TIME * 7.0 + float(i) * 2.0) * sin(TIME * 4.3 + float(i)));
			float far = length(d * vec2(1.0, 1.1)) / mix(170.0, 396.0, size);
			warm += flicker * mix(0.9, 1.9, size) / pow(1.0 + far * far, 1.25);
			float r = length(d);
			float reach = mix(60.0, 220.0, size);
			halo = 1.0 - (1.0 - halo) * (1.0 - clamp((0.42 * exp(-r * r / (reach * reach)) + 0.20 * exp(-r / (reach * 2.3))) * flicker, 0.0, 1.0));
		}
		c = c * (1.0 + warm * wood * vec3(1.5, 0.86, 0.30)) + warm * wood * vec3(0.030, 0.014, 0.003);
		for (int i = 0; i < 3; i++) {
			vec2 v = (place - lamps[i].xy) / lamps[i].zw;
			v.x /= 1.0 - 0.15 * v.y;
			if (abs(v.x) < 1.0 && abs(v.y) < 1.0) {
				float glass = smoothstep(0.30, 0.44, bright) * burning[i];
				float hot = exp(-(v.x * v.x * 0.81 + (v.y - 0.12) * (v.y - 0.12) * 0.72) * 3.3);
				vec3 flame = (vec3(0.98, 0.50, 0.12) * (0.62 + 0.38 * hot) + vec3(0.02, 0.42, 0.55) * hot) * (0.82 + 0.35 * bright);
				c = mix(c * (1.0 + vec3(1.1, 0.55, 0.15) * burning[i]), flame, glass);
			}
		}
		// The shine around them also lies before the sky.
		halo *= 1.0 - 0.45 * COLOR.a;
		if (!deck) {  // the deck around a gun has the shine already
			halo *= COLOR.a;
		}
		float a = COLOR.a + halo - COLOR.a * halo;
		c = (vec3(1.0, 0.55, 0.18) * halo + c * COLOR.a * (1.0 - halo)) / max(a, 0.001);
		COLOR = vec4(c, a);
	}
	if (at.x > 0.0 && at.x < 1.0) {
		COLOR.a *= 1.0 - texture(front, at).r;
	}
}
