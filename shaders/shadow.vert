#version 450

layout(location = 0) in vec3 a_pos;
layout(set = 1, binding = 0) uniform ShadowUBO { mat4 light_vp; mat4 model; } u;

void main() { gl_Position = u.light_vp * u.model * vec4(a_pos, 1.0); }
