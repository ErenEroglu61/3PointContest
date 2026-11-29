#version 330

// Son geçiş: sahne rengi x ortam kapatma. u_mode: 0 SSAO kapalı, 1 açık, 2 yalnızca AO tamponu.
uniform sampler2D u_color;
uniform sampler2D u_ao;
uniform int u_mode;
uniform float u_strength;

in vec2 v_uv;
out vec4 f_color;

void main() {
    vec3 color = texture(u_color, v_uv).rgb;
    float ao = pow(texture(u_ao, v_uv).r, 1.6);   // kontrastı artır: köşeler belirgin, düz yüzey etkilenmez
    if (u_mode == 2) {
        f_color = vec4(vec3(ao), 1.0);
    } else if (u_mode == 1) {
        f_color = vec4(color * mix(1.0, ao, u_strength), 1.0);
    } else {
        f_color = vec4(color, 1.0);
    }
}
