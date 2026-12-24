// The light in a town or room at one hour, for its painting and for the people in it, see new_places.gd. Positions are pixels of the original's 640x480.

const int LAMPS = 6;
uniform vec3 bright_light = vec3(1.0);  // on what is bright in the painting: the colour of the sun
uniform vec3 dark_light = vec3(1.0);  // on what is dark: that of the sky. In a closed room both are the same
uniform vec4 lamps[LAMPS];  // of candles that stand together: middle, how far their light reaches, and how strong it is
uniform int lamp_count = 0;
uniform float fade = 1.0;  // less while the picture fades

const vec3 CANDLE = vec3(1.25, 0.78, 0.40);

// A candle is never quite still.
float flicker(float number) {
	return 1.0 + 0.030 * sin(TIME * 7.3 + number * 2.1) + 0.022 * sin(TIME * 12.7 + number * 4.7) + 0.018 * sin(TIME * 3.1 + number);
}

vec3 by_candles(vec2 at) {
	vec3 sum = vec3(0.0);
	for (int i = 0; i < lamp_count; i++) {
		vec2 way = (at - lamps[i].xy) * vec2(1.0, 1.15) / lamps[i].z;
		sum += CANDLE * lamps[i].w * flicker(float(i)) / (1.0 + dot(way, way));
	}
	return sum;
}

vec3 lit(vec3 c, vec2 at) {
	float light = smoothstep(0.12, 0.62, dot(c, vec3(0.2126, 0.7152, 0.0722)));
	return c * (mix(dark_light, bright_light, light) + by_candles(at));
}
