#version 330

// 4x4 kutu bulanıklaştırma: SSAO'daki 4x4 gürültü desenini yok eder.
uniform sampler2D u_ao;
in vec2 v_uv;
out float f_ao;

void main() {
    vec2 texel = 1.0 / vec2(textureSize(u_ao, 0));
    float sum = 0.0;
    for (int x = -2; x < 2; x++)
        for (int y = -2; y < 2; y++)
            sum += texture(u_ao, v_uv + (vec2(x, y) + 0.5) * texel).r;
    f_ao = sum / 16.0;
}
