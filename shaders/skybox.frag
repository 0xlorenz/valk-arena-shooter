#version 450
#extension GL_GOOGLE_include_directive : require
#include "common.glsl"

layout(location = 0) in vec2 v_uv;
layout(set = 2, binding = 0) uniform sampler2D u_sky;
layout(set = 3, binding = 2) uniform SkyUBO { mat4 inv_view_proj; } s;
layout(location = 0) out vec4 out_color;

void main() {
    vec4 p = s.inv_view_proj * vec4(v_uv.x * 2. - 1., 1. - v_uv.y * 2., 1., 1.);
    vec3 d = normalize(p.xyz / p.w);
    vec3 c = textureLod(u_sky, vec2(atan(d.x, -d.z) / (2. * PI) + .5, .5 - asin(clamp(d.y, -1., 1.)) / PI), 0.).rgb;
    out_color = vec4(apply_haze(c, d, 90.), 1);
}
