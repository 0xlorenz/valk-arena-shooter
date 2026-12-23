#version 450

layout(location = 0) in vec3 a_pos;
layout(location = 1) in vec4 a_normal;   // w = edge wear
layout(location = 2) in vec4 a_tangent;  // w = bitangent sign
layout(location = 3) in vec2 a_uv;
layout(location = 4) in vec2 a_lm_uv;
layout(location = 5) in vec4 a_light;

layout(set = 1, binding = 0) uniform FrameUBO { mat4 view_proj; } f;
layout(set = 1, binding = 1) uniform ModelUBO { mat4 model; } m;

layout(location = 0) out vec3 v_pos;
layout(location = 1) out vec4 v_normal;
layout(location = 2) out vec4 v_tangent;
layout(location = 3) out vec4 v_uv;
layout(location = 4) out vec4 v_light;

void main() {
    vec4 wp = m.model * vec4(a_pos, 1.0);
    v_pos = wp.xyz;
    v_normal = vec4(mat3(m.model) * a_normal.xyz, a_normal.w);
    v_tangent = vec4(mat3(m.model) * a_tangent.xyz, a_tangent.w);
    v_uv = vec4(a_uv, a_lm_uv);
    v_light = a_light;
    gl_Position = f.view_proj * wp;
}
