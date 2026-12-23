#version 450

layout(location = 0) in vec2 v_uv;

layout(set = 2, binding = 0) uniform sampler2D u_src;

layout(set = 3, binding = 0) uniform BloomUpUBO {
    vec4 filter_radius; // xy = radius in UV, z = intensity
} u;

layout(location = 0) out vec4 out_color;

void main() {
    vec2 r = u.filter_radius.xy;
    vec3 c = vec3(0.0);
    c += texture(u_src, v_uv + vec2(-r.x,  r.y)).rgb * 1.0;
    c += texture(u_src, v_uv + vec2( 0.0,  r.y)).rgb * 2.0;
    c += texture(u_src, v_uv + vec2( r.x,  r.y)).rgb * 1.0;
    c += texture(u_src, v_uv + vec2(-r.x,  0.0)).rgb * 2.0;
    c += texture(u_src, v_uv).rgb * 4.0;
    c += texture(u_src, v_uv + vec2( r.x,  0.0)).rgb * 2.0;
    c += texture(u_src, v_uv + vec2(-r.x, -r.y)).rgb * 1.0;
    c += texture(u_src, v_uv + vec2( 0.0, -r.y)).rgb * 2.0;
    c += texture(u_src, v_uv + vec2( r.x, -r.y)).rgb * 1.0;
    out_color = vec4(c * (u.filter_radius.z / 16.0), 1.0);
}
