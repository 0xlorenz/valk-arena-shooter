#version 450

layout(location = 0) in vec2 v_uv;
layout(location = 1) in vec4 v_color;
layout(location = 2) in vec4 v_misc;
layout(set = 2, binding = 0) uniform sampler2D u_noise;
layout(set = 2, binding = 1) uniform sampler2D u_smoke;   // 2x2 ray-marched puffs, see tools/art/gen/smoke.py
layout(set = 3, binding = 0) uniform ParticleFragUBO { vec4 time; } u;
layout(location = 0) out vec4 out_color;   // premultiplied: alpha 0 = additive

// Puff `seed` of the atlas: xyz = directional and mean light, w = opacity
vec4 puff(vec2 p, float seed) {
    float k = floor(seed * 3.999);
    vec2 cell = vec2(mod(k, 2.), floor(k * .5));
    return texture(u_smoke, (cell + clamp(vec2(p.x, -p.y) * .42 + .5, .01, .99)) * .5);
}

void main() {
    float d = length(v_uv), kind = v_misc.x, seed = v_misc.y, life = v_color.a, t = u.time.x, near = smoothstep(.15, .9, v_misc.w);
    vec3 c = v_color.rgb;
    if (kind < .5) {                       // hot glow / spark
        float core = exp(-d * d * 14.), halo = max(1. - d, 0.);
        out_color = vec4((mix(c, vec3(max(c.r, max(c.g, c.b))), core * .55) * core * 1.6 + c * halo * halo * .28) * min(life * 2., 1.), 0);
    } else if (kind < 1.5) {               // smoke, lit by its own color
        vec4 p = puff(v_uv, seed);
        float age = 1. - life, lit = p.z + dot(p.yx - .5, vec2(sin(v_misc.z), cos(v_misc.z))) * .75;   // lit from above
        float a = smoothstep(age * .55, age * .55 + .75, p.w) * smoothstep(0., .8, life) * smoothstep(0., .10, age) * .46 * near * exp(-v_misc.w * .022);
        out_color = vec4(c * (.25 + 1.5 * max(lit, 0.)) * a, a);
    } else if (kind < 2.5) {               // shockwave
        float front = exp(-pow((d - .90) / .022, 2.)), wake = smoothstep(.45, .90, d) * step(d, .90) * .10;
        out_color = vec4(c * (front + wake) * life * life * near, 0);
    } else if (kind < 3.5) {               // beam: white core, coloured sheath, turbulence travelling along it
        float y = (v_uv.y * .5 + .5) * v_misc.z, n = texture(u_noise, vec2(y * .012 - t * .9, seed)).x, x = v_uv.x + (n - .5) * .55 * (1.4 - life);
        float core = exp(-x * x * 90. / max(life, .15)), sheath = exp(-abs(x) * 5.) * (.35 + n);
        out_color = vec4((vec3(1., .95, 1.) * core * 14. + c * sheath * 2.2) * life * life * smoothstep(1., .75, abs(v_uv.x)), 0);
    } else if (kind < 4.5) {               // fireball: the same puffs, eroding, through a blackbody-ish ramp
        vec4 p = puff(v_uv, seed);
        float age = 1. - life, heat = smoothstep(age * .8, age * .8 + .55, p.w * (.55 + .75 * p.z)) * (1. - age * .45);
        vec3 ramp = mix(vec3(.9, .10, .015), vec3(1., .46, .10), smoothstep(.1, .5, heat)) * mix(.25, 1., heat) + vec3(1., .85, .55) * smoothstep(.55, 1., heat) * 1.6;
        float a = smoothstep(.0, .45, heat) * near;
        out_color = vec4(ramp * c * a, a * .75);
    } else if (kind < 5.5) {               // lightning
        float y = (v_uv.y * .5 + .5) * v_misc.z, j = floor(t * 24.);
        float x = v_uv.x + (texture(u_noise, vec2(y * .010 + j * .37, seed + j * .11)).y - .5) * 1.15 + (texture(u_noise, vec2(y * .045 + j * .13, seed)).w - .5) * .4;
        float ends = smoothstep(1., .9, abs(v_uv.y));
        out_color = vec4((vec3(1., .97, 1.) * exp(-x * x * 900.) * 16. + c * exp(-abs(x) * 9.) * 1.3) * ends * life * smoothstep(1., .8, abs(v_uv.x)), 0);
    } else {                               // muzzle / impact star
        float a = atan(v_uv.y, v_uv.x) + seed * 6.28, rays = pow(abs(cos(a * 2.5)), 9.) * .6 + pow(abs(cos(a * 4. + 1.3)), 16.) * .4;
        float g = exp(-d * d * 9.) + rays * exp(-d * 3.4) * smoothstep(1., .4, d);
        out_color = vec4((c * g + vec3(1.) * exp(-d * d * 40.) * max(c.r, max(c.g, c.b)) * .6) * life * near, 0);
    }
}
