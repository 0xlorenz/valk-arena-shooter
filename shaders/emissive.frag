#version 450
#extension GL_GOOGLE_include_directive : require
#include "common.glsl"

// Unlit geometry; vertex light = radiance, w = kind: 0 solid, 1 windows, 2 hologram board
layout(location = 0) in vec3 v_pos;
layout(location = 1) in vec4 v_normal;
layout(location = 2) in vec4 v_tangent;
layout(location = 3) in vec4 v_uv;
layout(location = 4) in vec4 v_light;
layout(set = 3, binding = 2) uniform MaterialUBO { vec4 base; vec4 pbr; vec4 weather; } m;
layout(location = 0) out vec4 out_color;

void main() {
    vec3 c = v_light.rgb * m.base.rgb;
    float t = f.cam_pos_time.w;
    if (v_light.w > 1.5) {
        float scan = .72 + .28 * sin(v_pos.y * 90. - t * 6.), roll = smoothstep(.12, .0, abs(fract(v_pos.y * .55 - t * .22) - .5) - .02);
        c *= scan * (.35 + .9 * fbm(vec3(v_pos.xy * 1.6, t * .25))) + roll * .5;
        c *= .92 + .08 * step(.06, hash12(vec2(floor(t * 17.), 3.)));
    } else if (v_light.w > .5) {
        vec3 p = v_pos.xzy * vec3(1.333, 1.333, .8) + vec3(.013, .017, .011), cell = floor(p + v_normal.xzy * .01);
        float on = smoothstep(.25, .55, hash13(cell + 17.3)), dirt = smoothstep(.3, .72, fbm(v_pos * 1.3));
        c *= mix(.05, 1., on) * mix(.12, 1., dirt);
        c += vec3(.01, .014, .02);
    }
    vec3 d = v_pos - f.cam_pos_time.xyz;
    float len = length(d);
    out_color = vec4(apply_haze(c, d / len, len), 1);
}
