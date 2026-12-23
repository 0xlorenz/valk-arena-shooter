#version 450
#extension GL_GOOGLE_include_directive : require
#include "common.glsl"

// Additive energy: vertex light = radiance, w = kind: 0 field shell, 1 light shaft (uv.y = 0 at the lamp),
// 2 jump pad skirt (uv.y = 0 at the pad)
layout(location = 0) in vec3 v_pos;
layout(location = 1) in vec4 v_normal;
layout(location = 2) in vec4 v_tangent;
layout(location = 3) in vec4 v_uv;
layout(location = 4) in vec4 v_light;
layout(set = 3, binding = 2) uniform MaterialUBO { vec4 base; vec4 pbr; vec4 weather; } m;
layout(location = 0) out vec4 out_color;

void main() {
    vec3 V = f.cam_pos_time.xyz - v_pos;
    float dist = length(V), nv = abs(dot(normalize(v_normal.xyz), V / dist)), t = f.cam_pos_time.w;
    vec3 c = v_light.rgb * m.base.rgb;
    if (v_light.w > 1.5) {
        // Soft ring of light with slow pulses rising out of the pad
        float h = v_uv.y, pulse = fract(h * 1.3 - t * .75), wisp = fbm(vec3(v_normal.xz * 2.2, v_pos.y * 1.6 - t * 1.2));
        c *= (1. - h) * (1. - h) * (.22 + .75 * smoothstep(.55, 1., pulse) * smoothstep(1., .93, pulse) + .35 * wisp);
    } else if (v_light.w > .5) {
        float dust = .55 + .9 * fbm(vec3(v_pos.x * .55, v_pos.y * .35 + t * .05, v_pos.z * .55 + t * .08));
        c *= vec3(.42, .56, .72) * pow(nv, 2.6) * exp(-v_uv.y * 1.9) * smoothstep(1., .62, v_uv.y) * smoothstep(.0, .03, v_uv.y) * dust * smoothstep(.4, 3., dist);
    } else {
        float n = fbm(vec3(v_normal.xz * 1.7, v_pos.y * 1.5 - t * 2.4)), veins = smoothstep(.10, .0, abs(fbm(vec3(v_normal.xz * 2.3, v_pos.y * .9 - t * 1.3)) - .5));
        c *= pow(1. - nv, 1.6) * mix(.15, 1., smoothstep(.35, .7, n)) + veins * .35 * (1. - nv * .6);
        c *= smoothstep(.1, 1.2, dist);
    }
    out_color = vec4(c, 0);
}
