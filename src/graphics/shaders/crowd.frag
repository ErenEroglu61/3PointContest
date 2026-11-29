#version 330

uniform vec3 u_light_dir;
uniform vec3 u_camera_pos;

in vec3 v_world;
in vec3 v_normal;
in vec3 v_view_normal;
in float v_view_depth;
in vec3 v_albedo;

layout(location = 0) out vec4 f_color;
layout(location = 1) out vec4 f_normal_depth;   // SSAO için: görüş uzayı normali + doğrusal derinlik

void main() {
    vec3 n = normalize(v_normal);
    float hemi = 0.5 + 0.5 * n.y;
    vec3 ambient = mix(vec3(0.16, 0.17, 0.22), vec3(0.36, 0.34, 0.33), hemi);
    float diffuse = max(dot(n, normalize(u_light_dir)), 0.0);
    // tribünler sahadan daha loş
    vec3 color = v_albedo * (ambient + diffuse * 0.55) * 0.8;

    float dist = length(u_camera_pos - v_world);
    float fog = 1.0 - exp(-dist * 0.012);
    color = mix(color, vec3(0.03, 0.04, 0.08), fog * 0.6);
    color = pow(max(color, 0.0), vec3(1.0 / 1.1));
    f_color = vec4(color, 1.0);
    f_normal_depth = vec4(normalize(v_view_normal), v_view_depth);
}
