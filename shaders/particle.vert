#version 450

// One instance per particle, 6 vertices each
layout(location = 0) in vec4 a_pos_size;
layout(location = 1) in vec4 a_color;     // rgb = radiance (smoke: albedo), a = remaining life 0..1
layout(location = 2) in vec4 a_vel_kind;  // xyz = velocity (beam: end point), (smoke, fire, flash: x = random seed 0..1), w = kind: 0 glow, 1 smoke, 2 ring, 3 beam, 4 fire, 5 lightning, 6 flash

layout(set = 1, binding = 0) uniform ParticleUBO {
    mat4 view_proj;
    vec4 cam_right;
    vec4 cam_up;
    vec4 cam_pos_time;
} u;

layout(location = 0) out vec2 v_uv;
layout(location = 1) out vec4 v_color;
layout(location = 2) out vec4 v_misc;     // kind, seed, length / width (smoke, fire, flash: rotation), distance

const vec2 CORNERS[6] = vec2[](vec2(-1, -1), vec2(1, -1), vec2(1, 1), vec2(-1, -1), vec2(1, 1), vec2(-1, 1));

void main() {
    vec2 c = CORNERS[gl_VertexIndex % 6];
    float kind = a_vel_kind.w, size = a_pos_size.w, seed = 0., stretch = 1.;
    vec3 p;
    if ((kind > 2.5 && kind < 3.5) || (kind > 4.5 && kind < 5.5)) {
        vec3 p0 = a_pos_size.xyz, seg = a_vel_kind.xyz - p0;
        vec3 side = normalize(cross(seg, u.cam_pos_time.xyz - (p0 + seg * .5)));
        stretch = length(seg) / size;
        p = p0 + seg * (c.y * .5 + .5) + side * c.x * size;
        seed = fract(dot(p0, vec3(1.31, 2.17, 3.73)));
    } else {
        vec3 r = u.cam_right.xyz, up = u.cam_up.xyz;
        float sx = size, sy = size, speed2 = dot(a_vel_kind.xyz, a_vel_kind.xyz);
        if (kind < .5 && speed2 > 4.) {   // sparks streak along their velocity
            vec3 dir = normalize(a_vel_kind.xyz), side = cross(dir, normalize(u.cam_pos_time.xyz - a_pos_size.xyz));
            if (dot(side, side) > .01) { r = normalize(side); up = dir; sy = sx * clamp(sqrt(speed2) * .42, 1.5, 7.); sx *= .30; }
        } else if (kind > .5 && kind < 1.5 || kind > 3.5) {
            seed = a_vel_kind.x;  // fixed for the particle's whole life, so its shape never jumps
            float a = seed * 6.283 + (1. - a_color.a) * (seed - .5) * 1.6;
            stretch = a;
            vec3 r0 = r; r = r0 * cos(a) + up * sin(a); up = up * cos(a) - r0 * sin(a);
        }
        p = a_pos_size.xyz + r * c.x * sx + up * c.y * sy;
    }
    v_uv = c;
    v_color = a_color;
    v_misc = vec4(kind, seed, stretch, distance(p, u.cam_pos_time.xyz));
    gl_Position = u.view_proj * vec4(p, 1.);
}
