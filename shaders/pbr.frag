#version 450
#extension GL_GOOGLE_include_directive : require
#include "common.glsl"

layout(location = 0) in vec3 v_pos;
layout(location = 1) in vec4 v_normal;
layout(location = 2) in vec4 v_tangent;
layout(location = 3) in vec4 v_uv;
layout(location = 4) in vec4 v_light;

layout(set = 2, binding = 0) uniform sampler2D u_albedo;    // a = height for tiling materials
layout(set = 2, binding = 1) uniform sampler2D u_normal;    // BC5, z reconstructed
layout(set = 2, binding = 2) uniform sampler2D u_orm;
layout(set = 2, binding = 3) uniform sampler2D u_emissive;  // sqrt(radiance / 64)
layout(set = 2, binding = 4) uniform sampler2D u_shadow;
layout(set = 2, binding = 5) uniform samplerCube u_env;
layout(set = 2, binding = 6) uniform sampler2D u_lightmap;
layout(set = 2, binding = 7) uniform sampler2D u_noise;
layout(set = 2, binding = 8) uniform sampler3D u_probe_r;
layout(set = 2, binding = 9) uniform sampler3D u_probe_g;
layout(set = 2, binding = 10) uniform sampler3D u_probe_b;

layout(set = 3, binding = 2) uniform MaterialUBO {
    vec4 base;     // rgb tint, a = flash (hit feedback)
    vec4 pbr;      // metallic, roughness, emissive, light source (0 lightmap, 1 vertex, 2 probes, 3 probes + viewmodel rig)
    vec4 weather;  // grime, streaks, wetness, edge wear
} m;

layout(location = 0) out vec4 out_color;

const vec2 POISSON[12] = vec2[](vec2(-.326, -.406), vec2(-.840, -.074), vec2(-.696, .457), vec2(-.203, .621), vec2(.962, -.195), vec2(.473, -.480),
    vec2(.519, .767), vec2(.185, -.893), vec2(.507, .064), vec2(.896, .412), vec2(-.322, -.933), vec2(-.792, -.598));

float shadow(vec3 p, vec3 n) {
    vec4 lp = f.light_vp * vec4(p + n * .035, 1);
    vec2 uv = lp.xy * vec2(.5, -.5) + .5;
    if (any(lessThan(uv, vec2(.002))) || any(greaterThan(uv, vec2(.998))) || lp.z > 1.) return 1.;
    float a = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) * 6.2831853;
    mat2 r = mat2(cos(a), -sin(a), sin(a), cos(a));
    float lit = 0.;
    for (int i = 0; i < 12; i++) lit += step(lp.z - .0009, texture(u_shadow, uv + r * POISSON[i] * (1.7 / 2048.)).r);
    return lit / 12.;
}

vec3 probe(vec3 p, vec3 n) {
    vec3 c = (vec3((p.x + 20.8) / 41.6, (p.y - .5) / 11., (p.z + 20.8) / 41.6) * vec3(13, 5, 13) + .5) / vec3(14, 6, 14);
    vec4 k = vec4(n, 1);
    return max(vec3(dot(texture(u_probe_r, c), k), dot(texture(u_probe_g, c), k), dot(texture(u_probe_b, c), k)), 0.);
}

vec3 specular(vec3 N, vec3 V, vec3 l, vec3 F0, float a2, float k, float nv) {
    vec3 h = normalize(V + l);
    float nl = max(dot(N, l), 0.), nh = max(dot(N, h), 0.), d = nh * nh * (a2 - 1.) + 1.;
    float vis = .25 / ((nl * (1. - k) + k) * (nv * (1. - k) + k));
    return (F0 + (1. - F0) * exp2(-9.28 * max(dot(V, h), 0.))) * (a2 / (PI * d * d) * vis * nl);
}

void main() {
    vec3 Ng = normalize(v_normal.xyz), V = f.cam_pos_time.xyz - v_pos;
    float dist = length(V);
    V /= dist;
    if (dot(Ng, V) < 0. && m.pbr.w < 1.5) Ng = -Ng;
    vec3 T = normalize(v_tangent.xyz - Ng * dot(Ng, v_tangent.xyz)), B = cross(Ng, T) * sign(v_tangent.w);

    vec4 tex = texture(u_albedo, v_uv.xy);
    vec3 albedo = pow(tex.rgb, vec3(2.2)) * m.base.rgb, orm = texture(u_orm, v_uv.xy).rgb;
    vec2 nxy = texture(u_normal, v_uv.xy).xy * 2. - 1.;
    float metal = orm.b * m.pbr.x, rough = orm.g * m.pbr.y, ao = orm.r;

    // Weathering in world space: soot, rain streaks, puddles, scraped edges
    if (m.weather.x + m.weather.y + m.weather.z > 0.) {
        vec3 an = abs(Ng);
        vec2 wp = an.y > .6 ? v_pos.xz : (an.x > an.z ? v_pos.zy : v_pos.xy);
        vec4 n1 = texture(u_noise, wp * .043), n2 = texture(u_noise, wp * .31 + .37);
        float soot = smoothstep(.35, .85, n1.x * .7 + n2.y * .3) * m.weather.x;
        albedo *= 1. - soot * .78;
        rough = mix(rough, .9, soot * .4);
        if (an.y < .5 && m.weather.y > 0.) {
            float st = texture(u_noise, vec2(wp.x * .55, wp.y * .035)).z * .65 + texture(u_noise, vec2(wp.x * 1.7, wp.y * .06)).w * .35;
            st = smoothstep(.42, .80, st) * m.weather.y;
            albedo *= 1. - st * .72;
            rough = mix(rough, .38, st * .5);
        }
        if (Ng.y > .8 && m.weather.z > 0.) {
            float level = smoothstep(.42, .66, n1.y * .75 + n2.z * .25), pud = smoothstep(.38, .75, level * 1.15 - tex.a * .55 + .12) * m.weather.z;
            albedo *= mix(1., .42, max(pud, level * .5 * m.weather.z));
            rough = mix(rough * mix(1., .62, level * m.weather.z), .035, pud);
            nxy *= 1. - pud * .96;
            metal *= 1. - pud * .7;
        }
        float wear = clamp(v_normal.w * m.weather.w, 0., 1.) * smoothstep(.30, .62, n2.x * .55 + n1.w * .45);
        albedo = mix(albedo, metal > .3 ? vec3(.42, .40, .38) : albedo * 1.9 + .015, wear * .8);
        rough = mix(rough, .32, wear * step(.3, metal));
    }
    rough = clamp(rough, .035, 1.);

    vec3 N = normalize(T * nxy.x + B * nxy.y + Ng * sqrt(max(1. - dot(nxy, nxy), .02)));
    float nv = max(dot(N, V), .02);
    // Specular anti-aliasing from the normal's screen-space variance
    vec3 dx = dFdx(N), dy = dFdy(N);
    rough = sqrt(sqrt(min(pow(rough, 4.) + min(dot(dx, dx) + dot(dy, dy), .18), 1.)));

    // Baked light: E / pi
    vec3 baked;
    if (m.pbr.w < .5) baked = texture(u_lightmap, v_uv.zw).rgb;
    else if (m.pbr.w < 1.5) baked = v_light.rgb;
    else baked = probe(v_pos + (m.pbr.w > 2.5 ? vec3(0) : Ng * .3), N);
    float local = luma(baked);
    if (m.pbr.w < 1.5) baked *= clamp((luma(probe(v_pos + Ng * .6, N)) + .02) / (luma(probe(v_pos + Ng * .6, Ng)) + .02), .45, 1.8);

    vec3 F0 = mix(vec3(.04), albedo, metal), diffuse = albedo * (1. - metal);
    float a = max(rough * rough, .0025), a2 = a * a, k = a * .5;
    vec3 color = diffuse * (baked + vec3(.004, .007, .012)) * ao;

    // Moon
    vec3 sun = f.sun_color.rgb * (dot(Ng, f.sun_dir.xyz) > 0. ? shadow(v_pos, Ng) : 0.);
    color += sun * (diffuse / PI * max(dot(N, f.sun_dir.xyz), 0.) + specular(N, V, f.sun_dir.xyz, F0, a2, k, nv));

    // Point / spot lights: the static ones only add their highlight, their diffuse is in the bake
    int ns = int(f.counts.x), n = int(f.counts.y);
    float seen = smoothstep(.0, .16, local);
    for (int i = 0; i < n; i++) {
        vec3 l = L.pos_radius[i].xyz - v_pos;
        float d2 = dot(l, l), r = L.pos_radius[i].w;
        if (d2 > r * r) continue;
        float d = sqrt(d2), w = d2 / (r * r);
        l /= max(d, .001);
        float att = (1. - w * w) * (1. - w * w) / (d2 + .05);
        if (L.dir_cos[i].w > -1.5) att *= smoothstep(L.dir_cos[i].w, mix(L.dir_cos[i].w, 1., .55), -dot(l, L.dir_cos[i].xyz));
        vec3 e = L.color_haze[i].rgb * att, s = specular(N, V, l, F0, a2, k, nv);
        if (i < ns) color += min(e * s, vec3(24)) * seen;
        else color += e * (diffuse / PI * max(dot(N, l), 0.) + min(s, vec3(24)));
    }

    // Local reflection cubemap, parallax-corrected to the hall's box
    vec3 R = reflect(-V, N), inv = 1. / (R + sign(R) * 1e-4 + step(abs(R), vec3(0)) * 1e-4);
    vec3 q0 = (vec3(-21.5, -.05, -21.5) - v_pos) * inv, q1 = (vec3(21.5, 13., 21.5) - v_pos) * inv, qm = max(q0, q1);
    vec3 Rp = v_pos + R * max(min(min(qm.x, qm.y), qm.z), 0.) - vec3(0, 3, 0);
    vec3 env = textureLod(u_env, Rp, rough * 6.).rgb;
    vec4 r4 = rough * vec4(-1., -.0275, -.572, .022) + vec4(1., .0425, 1.04, -.04);
    float a4 = min(r4.x * r4.x, exp2(-9.28 * nv)) * r4.x + r4.y;
    vec3 fr = F0 * (-1.04 * a4 + r4.z) + (1.04 * a4 + r4.w);
    float occ = mix(clamp(local * 3.0 + .34, 0., 1.25), 1., smoothstep(.35, .05, rough) * .55);
    vec3 refl = env * occ;

    // Reactor plasma column as an analytic line reflection
    float rl = dot(R.xz, R.xz), t = clamp(-dot(v_pos.xz, R.xz) / max(rl, 1e-4), 0., 60.);
    vec3 hp = v_pos + R * t;
    float width = .28 + t * a * .9, miss = length(hp.xz) / width;
    float col = exp(-miss * miss) * smoothstep(.6 - width, 1.2 + width, hp.y) * smoothstep(11.4 + width, 10.6 - width, hp.y) * step(.01, t);
    refl += vec3(.30, .72, 1.) * 34. * (.26 / width) * col * seen * f.counts.w;
    color += refl * fr * mix(ao, 1., .3);

    if (m.pbr.w > 2.5) {  // first-person weapon: camera-space key + rim so the silhouette always reads
        vec3 cr = f.cam_right.xyz, cu = f.cam_up.xyz, cf = cross(cu, cr), key = normalize(-cr * .55 + cu * .95 - cf * .55), rim = normalize(cr * .8 + cu * .35 + cf * .5);
        float amb = .30 + 1.6 * local;
        color += vec3(1., .95, .88) * 1.5 * amb * (diffuse / PI * max(dot(N, key), 0.) + min(specular(N, V, key, F0, max(a2, .01), k, nv), vec3(6)));
        color += vec3(.35, .62, 1.) * 2.6 * amb * (diffuse / PI * max(dot(N, rim), 0.) + min(specular(N, V, rim, F0, max(a2, .01), k, nv), vec3(6)));
    }
    if (m.pbr.z > 0.) { vec3 e = texture(u_emissive, v_uv.xy).rgb; color += e * e * 64. * m.pbr.z; }
    color += m.base.a * vec3(3., .55, .15) * (.25 + pow(1. - nv, 2.));

    if (m.pbr.w < 2.5) color = apply_haze(color, -V, dist);
    out_color = vec4(min(color, vec3(400)), 1);
}
