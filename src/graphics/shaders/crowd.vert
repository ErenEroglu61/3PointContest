#version 330

// Instanced seyirci: tek mesh, ~2000 instance. Sallanma, kol kaldırma ve ayağa kalkma burada.
uniform mat4 u_view;
uniform mat4 u_proj;
uniform float u_time;
uniform float u_cheer;      // 0-1: sayı sonrası tribün coşkusu
uniform vec3 u_camera_pos;

in vec3 in_position;
in vec3 in_normal;
in vec2 in_uv;              // x: parça (0 forma, 1 ten, 2 pantolon, 3 kol), y: kol tarafı

in vec4 in_inst;            // x, y, z, yön (radyan)
in vec3 in_shirt;
in vec4 in_extra;           // ten tonu, faz, boy ölçeği, coşku

out vec3 v_world;
out vec3 v_normal;
out vec3 v_view_normal;
out float v_view_depth;
out vec3 v_albedo;

mat3 rot_x(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, s, 0, -s, c); }
mat3 rot_y(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, -s, 0, 1, 0, s, 0, c); }
mat3 rot_z(float a) { float c = cos(a), s = sin(a); return mat3(c, s, 0, -s, c, 0, 0, 0, 1); }

void main() {
    float part = in_uv.x;
    float phase = in_extra.y;
    float excite = in_extra.w;
    float cheer = u_cheer * excite;

    vec3 p = in_position;
    vec3 n = in_normal;

    // Kollar: omuz pivotu etrafında öne-yukarı kalkar (sayıda coşku, bazıları sürekli tezahürat)
    if (part > 2.5) {
        float wave = 0.5 + 0.5 * sin(u_time * 7.0 + phase * 3.0);
        float idle = step(0.93, excite) * (0.5 + 0.5 * sin(u_time * 2.0 + phase)) * 1.4;
        float raise = max(cheer * (2.2 + 0.5 * wave), idle);
        vec3 pivot = vec3(in_uv.y * 0.25, 1.0, 0.03);
        mat3 r = rot_x(-raise) * rot_z(in_uv.y * raise * 0.25);
        p = pivot + r * (p - pivot);
        n = r * n;
    }

    // Hafif sallanma (yana) ve sayı sonrası zıplama
    float sway = 0.045 * sin(u_time * 1.3 + phase) + cheer * 0.06 * sin(u_time * 9.0 + phase);
    float bounce = 0.012 * sin(u_time * 2.1 + phase * 1.7)
                 + cheer * 0.18 * abs(sin(u_time * 6.5 + phase));
    mat3 body = rot_z(sway);
    p = body * p;
    n = body * n;
    p.y += bounce;

    mat3 orient = rot_y(in_inst.w);
    vec3 world = in_inst.xyz + orient * (p * in_extra.z);
    vec3 wn = orient * n;

    // Renk: forma / ten (koyu-açık arası) / pantolon
    vec3 skin = mix(vec3(0.25, 0.15, 0.10), vec3(0.85, 0.66, 0.52), in_extra.x);
    vec3 pants = mix(vec3(0.08, 0.08, 0.10), vec3(0.15, 0.2, 0.35), fract(phase * 3.1));
    if (part < 0.5) v_albedo = in_shirt;
    else if (part < 1.5) v_albedo = skin;
    else if (part < 2.5) v_albedo = pants;
    else v_albedo = in_shirt * 0.9;

    v_world = world;
    v_normal = wn;
    // Kameranın dibindeki seyirciyi çizme (yayın kamerası tribüne yaklaştığında ekranı kapatmasın)
    if (distance(in_inst.xyz, u_camera_pos) < 5.0) {
        gl_Position = vec4(0.0, 0.0, -2.0, 1.0);
        v_view_normal = vec3(0.0);
        v_view_depth = 0.0;
        v_albedo = vec3(0.0);
        return;
    }
    vec4 view = u_view * vec4(world, 1.0);
    v_view_normal = mat3(u_view) * wn;
    v_view_depth = -view.z;
    gl_Position = u_proj * view;
}
