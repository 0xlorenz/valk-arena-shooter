#version 450

layout(location = 0) in vec2 v_uv;

layout(set = 2, binding = 0) uniform sampler2D u_src;

layout(set = 3, binding = 0) uniform BloomDownUBO {
    vec4 texel_thresh; // xy = 1/src_size, z = threshold (first pass), w = knee
} u;

layout(location = 0) out vec4 out_color;

vec3 karis_prefilter(vec3 c) {
    float br = max(c.r, max(c.g, c.b));
    float soft = clamp(br - u.texel_thresh.z + u.texel_thresh.w, 0.0, 2.0 * u.texel_thresh.w);
    soft = (soft * soft) / max(4.0 * u.texel_thresh.w, 0.0001);
    float contrib = max(soft, br - u.texel_thresh.z) / max(br, 0.0001);
    return c * contrib;
}

float luma(vec3 c) {
    return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

void main() {
    vec2 t = u.texel_thresh.xy;
    vec3 a = texture(u_src, v_uv + vec2(-2,  2) * t).rgb;
    vec3 b = texture(u_src, v_uv + vec2( 0,  2) * t).rgb;
    vec3 c = texture(u_src, v_uv + vec2( 2,  2) * t).rgb;
    vec3 d = texture(u_src, v_uv + vec2(-2,  0) * t).rgb;
    vec3 e = texture(u_src, v_uv).rgb;
    vec3 f = texture(u_src, v_uv + vec2( 2,  0) * t).rgb;
    vec3 g = texture(u_src, v_uv + vec2(-2, -2) * t).rgb;
    vec3 h = texture(u_src, v_uv + vec2( 0, -2) * t).rgb;
    vec3 i = texture(u_src, v_uv + vec2( 2, -2) * t).rgb;
    vec3 j = texture(u_src, v_uv + vec2(-1,  1) * t).rgb;
    vec3 k = texture(u_src, v_uv + vec2( 1,  1) * t).rgb;
    vec3 l = texture(u_src, v_uv + vec2(-1, -1) * t).rgb;
    vec3 m = texture(u_src, v_uv + vec2( 1, -1) * t).rgb;

    vec3 res;
    if (u.texel_thresh.z > 0.001) {
        vec3 g0 = karis_prefilter((j + k + l + m) * 0.25);
        vec3 g1 = karis_prefilter((a + b + d + e) * 0.25);
        vec3 g2 = karis_prefilter((b + c + e + f) * 0.25);
        vec3 g3 = karis_prefilter((d + e + g + h) * 0.25);
        vec3 g4 = karis_prefilter((e + f + h + i) * 0.25);
        float w0 = 0.5 / (1.0 + luma(g0));
        float w1 = 0.125 / (1.0 + luma(g1));
        float w2 = 0.125 / (1.0 + luma(g2));
        float w3 = 0.125 / (1.0 + luma(g3));
        float w4 = 0.125 / (1.0 + luma(g4));
        res = (g0 * w0 + g1 * w1 + g2 * w2 + g3 * w3 + g4 * w4) / max(w0 + w1 + w2 + w3 + w4, 0.0001);
    } else {
        res = e * 0.125 + (a + c + g + i) * 0.03125 + (b + d + f + h) * 0.0625 + (j + k + l + m) * 0.125;
    }
    out_color = vec4(max(res, vec3(0.0)), 1.0);
}
