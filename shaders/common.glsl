// Shared by every world shader. Light units: radiance; point light intensity I gives irradiance I / d^2.
const float PI = 3.14159265359;

layout(set = 3, binding = 0) uniform FrameUBO {
    mat4 light_vp;
    vec4 cam_pos_time;   // xyz = camera, w = time
    vec4 sun_dir;        // xyz = towards the moon
    vec4 sun_color;      // rgb = irradiance
    vec4 counts;         // x = static (baked) lights, y = all lights, z = haze density, w = reactor pulse
    vec4 cam_right;
    vec4 cam_up;
} f;

layout(set = 3, binding = 1) uniform LightsUBO {
    vec4 pos_radius[64];
    vec4 color_haze[64]; // rgb = color * intensity, a = haze strength
    vec4 dir_cos[64];    // spot direction, cos of the outer angle (-2 = point light)
} L;

float hash13(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float hash12(vec2 p) { return hash13(vec3(p, 1.7)); }
float vnoise(vec3 p) {
    vec3 i = floor(p), w = fract(p); w = w * w * (3. - 2. * w);
    return mix(mix(mix(hash13(i), hash13(i + vec3(1,0,0)), w.x), mix(hash13(i + vec3(0,1,0)), hash13(i + vec3(1,1,0)), w.x), w.y),
               mix(mix(hash13(i + vec3(0,0,1)), hash13(i + vec3(1,0,1)), w.x), mix(hash13(i + vec3(0,1,1)), hash13(i + vec3(1,1,1)), w.x), w.y), w.z);
}
float fbm(vec3 p) { return vnoise(p) * .53 + vnoise(p * 2.03 + 7.1) * .27 + vnoise(p * 4.1 + 3.3) * .13 + vnoise(p * 8.3) * .07; }
float luma(vec3 c) { return dot(c, vec3(.2126, .7152, .0722)); }

// Analytic single scattering of the point lights along the view ray, plus thin distance haze.
vec3 apply_haze(vec3 color, vec3 dir, float len) {
    vec3 add = vec3(0);
    int n = int(f.counts.y);
    for (int i = 0; i < n; i++) {
        float k = L.color_haze[i].a;
        if (k <= 0.) continue;
        vec3 q = f.cam_pos_time.xyz - L.pos_radius[i].xyz;
        float b = dot(dir, q), s = inversesqrt(max(dot(q, q) - b * b, .06));
        add += L.color_haze[i].rgb * k * s * (atan((len + b) * s) - atan(b * s));
    }
    float amt = 1. - exp(-len * f.counts.z * .35);
    return mix(color, vec3(.010, .020, .040), amt) + add * f.counts.z * .080;
}
