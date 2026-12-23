#version 450

layout(location = 0) in vec2 v_uv;

layout(set = 2, binding = 0) uniform sampler2D u_hdr;
layout(set = 2, binding = 1) uniform sampler2D u_bloom;
layout(set = 3, binding = 0) uniform TonemapUBO {
    vec4 params;      // exposure, bloom, chroma kick, flash
    vec4 flash_time;  // rgb = flash tint, a = time
    vec4 shadows;     // rgb = split-tone tint, a = black level
    vec4 highs;       // rgb = split-tone tint, a = saturation
} u;
layout(location = 0) out vec4 out_color;

float luma(vec3 c) { return dot(c, vec3(.299, .587, .114)); }

// Exposure, ACES, vignette, crushed blacks, S-curve and split toning -> display-referred
vec3 grade(vec3 x, vec2 uv) {
    x = max(x, 0.) * u.params.x;
    x = clamp((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0., 1.);
    vec2 c = uv - .5;
    x *= clamp(1.06 - (c.x * c.x + c.y * c.y * .8) * 1.05, .45, 1.);
    vec3 y = pow(x, vec3(1. / 2.2));
    y = pow(clamp((y - u.shadows.a * 1.6) / (1. - u.shadows.a * 1.6), 0., 1.), vec3(1.10));
    y += .40 * (y * y * (3. - 2. * y) - y);
    float l = luma(y);
    y = l + (y - l) * u.highs.a;
    return y * mix(u.shadows.rgb, u.highs.rgb, l);
}

void main() {
    vec2 px = 1. / vec2(textureSize(u_hdr, 0)), c = v_uv - .5;
    vec3 glow = texture(u_bloom, v_uv).rgb * u.params.y + u.flash_time.rgb * u.params.w;
    vec2 k = c * dot(c, c) * (u.params.z * .75 + .002);
    vec3 hdr = vec3(texture(u_hdr, v_uv + k).r, texture(u_hdr, v_uv).g, texture(u_hdr, v_uv - k).b);
    vec3 mid = grade(hdr + glow, v_uv);

    vec3 nw = grade(texture(u_hdr, v_uv + vec2(-1, -1) * px).rgb + glow, v_uv), ne = grade(texture(u_hdr, v_uv + vec2(1, -1) * px).rgb + glow, v_uv);
    vec3 sw = grade(texture(u_hdr, v_uv + vec2(-1, 1) * px).rgb + glow, v_uv), se = grade(texture(u_hdr, v_uv + vec2(1, 1) * px).rgb + glow, v_uv);
    float a = luma(nw), b = luma(ne), d = luma(sw), e = luma(se), m = luma(mid);
    float lo = min(m, min(min(a, b), min(d, e))), hi = max(m, max(max(a, b), max(d, e)));
    // Sharpen low-contrast texture detail, smooth the hard edges the MSAA resolve leaves behind
    float edge = smoothstep(.10, .30, hi - lo);
    vec3 sharp = mid + .42 * (mid - (nw + ne + sw + se) * .25), smooth_ = mid;
    if (edge > 0.) {
        vec2 dir = vec2(-((a + b) - (d + e)), (a + d) - (b + e));
        dir = clamp(dir / (min(abs(dir.x), abs(dir.y)) + .02), -3., 3.) * px;
        smooth_ = .5 * (grade(texture(u_hdr, v_uv - dir / 6.).rgb + glow, v_uv) + grade(texture(u_hdr, v_uv + dir / 6.).rgb + glow, v_uv));
    }
    vec3 y = mix(sharp, smooth_, edge);
    float g = fract(52.9829189 * fract(dot(gl_FragCoord.xy + fract(u.flash_time.a * 7.13) * 97., vec2(.06711056, .00583715))));
    y += (g - .5) * .026 * (1. - m * .6);
    out_color = vec4(clamp(y, 0., 1.), 1);
}
