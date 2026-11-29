#version 330

// Screen-space ambient occlusion (yarım küre örneklemesi).
// Her piksel için normal yönündeki yarım küreye dağılmış örnek noktalar projekte edilir;
// sahnede örnekten daha yakın bir yüzey varsa o örnek "kapalı" sayılır.
uniform sampler2D u_normal_depth;   // xyz: görüş uzayı normali, w: doğrusal derinlik (0 = boş)
uniform sampler2D u_noise;          // 4x4 rastgele dönüş vektörleri
uniform vec3 u_kernel[32];
uniform int u_samples;
uniform mat4 u_proj;
uniform vec2 u_tan_half;            // (tan(fov/2) * en/boy, tan(fov/2))
uniform vec2 u_noise_scale;         // ekran boyutu / 4
uniform float u_radius;

in vec2 v_uv;
out float f_ao;

vec3 view_position(vec2 uv, float depth) {
    return vec3((uv * 2.0 - 1.0) * u_tan_half * depth, -depth);
}

void main() {
    vec4 nd = texture(u_normal_depth, v_uv);
    float depth = nd.w;
    if (depth <= 0.0 || dot(nd.xyz, nd.xyz) < 0.01) {
        f_ao = 1.0;
        return;
    }
    vec3 P = view_position(v_uv, depth);
    vec3 N = normalize(nd.xyz);
    vec3 rnd = vec3(texture(u_noise, v_uv * u_noise_scale).xy, 0.0);
    vec3 T = normalize(rnd - N * dot(rnd, N));
    mat3 TBN = mat3(T, cross(N, T), N);

    float bias = 0.015 + depth * 0.0015;
    float occlusion = 0.0;
    for (int i = 0; i < u_samples; i++) {
        vec3 S = P + TBN * u_kernel[i] * u_radius;
        vec4 clip = u_proj * vec4(S, 1.0);
        vec2 suv = clip.xy / clip.w * 0.5 + 0.5;
        if (suv.x < 0.0 || suv.x > 1.0 || suv.y < 0.0 || suv.y > 1.0) continue;
        float scene = texture(u_normal_depth, suv).w;
        if (scene <= 0.0) continue;
        // menzil kontrolü: çok uzaktaki önde duran nesne (ör. kamera önündeki oyuncu) gölge yapmasın
        float range = smoothstep(0.0, 1.0, u_radius / abs(depth - scene));
        occlusion += (scene < -S.z - bias ? 1.0 : 0.0) * range;
    }
    float ao = 1.0 - occlusion / float(u_samples);
    // uzaktaki yüzeylerde etkiyi azalt (sis ve küçük ekran boyutu)
    f_ao = mix(ao, 1.0, smoothstep(30.0, 60.0, depth));
}
