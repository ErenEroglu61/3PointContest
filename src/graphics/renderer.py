"""Çizim döngüsü: gölge haritası -> sahne (MSAA G-buffer) -> SSAO -> bulanıklaştırma -> birleştirme.

Sahne: dokulu saha, iki pota, rack'ler, pedestallar, tribünler ve instanced seyirciler,
eklemli oyuncu modeli, toplar ve animasyonlu file.
"""
import math
from pathlib import Path

import moderngl
import numpy as np

from src.contest.locations import COMPETITION_ORDER, SpotKind
from src.game import layout
from src.graphics import crowd
from src.graphics import mesh as geo
from src.graphics import player_model
from src.graphics.ball_object import MATERIAL_FOR, BallDraw
from src.graphics.court import generate_court_texture
from src.graphics.mesh import Mesh
from src.graphics.utils import hoop
from src.graphics.utils.hoop import MAT_COLOR, MAT_TEXTURE, MAT_UNLIT, PartSpec
from src.graphics.utils.math_utils import look_at, normalize, orthographic, to_gl, translate

SHADER_DIR = Path(__file__).parent / "shaders"
_MISSING = object()
CLEAR_COLOR = (0.03, 0.04, 0.08)
SSAO_SAMPLES = 16
SSAO_RADIUS = 0.7
SSAO_MODES = ("ACIK", "KAPALI", "SADECE AO")   # app'te O tuşuyla değişir


def _load_program(ctx, name: str, vertex: str | None = None):
    return ctx.program(
        vertex_shader=(SHADER_DIR / f"{vertex or name}.vert").read_text(encoding="utf-8"),
        fragment_shader=(SHADER_DIR / f"{name}.frag").read_text(encoding="utf-8"),
    )


def ssao_kernel(n: int = SSAO_SAMPLES, seed: int = 11) -> np.ndarray:
    """+z yarım küresinde örnek noktaları; merkeze yakın örnekler daha sık (yakın temas gölgesi)."""
    rng = np.random.default_rng(seed)
    out = []
    while len(out) < n:
        v = rng.uniform([-1, -1, 0], [1, 1, 1])
        length = np.linalg.norm(v)
        if length < 1e-3 or length > 1.0 or v[2] < 0.05:
            continue
        v = v / length * rng.uniform(0.0, 1.0)
        t = len(out) / n
        out.append(v * (0.1 + 0.9 * t * t))
    return np.array(out, dtype="f4")


def ssao_noise(seed: int = 5) -> np.ndarray:
    """4x4 rastgele dönüş vektörleri (xy, z=0): kernel'i piksel başına döndürür."""
    rng = np.random.default_rng(seed)
    v = rng.uniform(-1.0, 1.0, (16, 2))
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    return v.astype("f4")


class Renderer:
    def __init__(self, ctx: moderngl.Context, shadow_size: int = 2048, court_texture_width: int = 1536):
        self.ctx = ctx
        self._uniforms: dict = {}
        self.scene = _load_program(ctx, "basic")
        self.depth = _load_program(ctx, "depth")
        self.crowd_prog = _load_program(ctx, "crowd")
        self.ssao_prog = _load_program(ctx, "ssao", vertex="fullscreen")
        self.blur_prog = _load_program(ctx, "ssao_blur", vertex="fullscreen")
        self.composite_prog = _load_program(ctx, "composite", vertex="fullscreen")
        self.fullscreen = {prog: ctx.vertex_array(prog, [])
                           for prog in (self.ssao_prog, self.blur_prog, self.composite_prog)}

        # SSAO: örnek çekirdeği ve 4x4 gürültü dokusu
        self.ssao_mode = 0
        self.ssao_prog["u_kernel"].write(np.vstack([ssao_kernel(), np.zeros((32 - SSAO_SAMPLES, 3), "f4")]).tobytes())
        self.ssao_prog["u_samples"].value = SSAO_SAMPLES
        self.ssao_prog["u_radius"].value = SSAO_RADIUS
        self.noise_tex = ctx.texture((4, 4), 2, ssao_noise().tobytes(), dtype="f4")
        self.noise_tex.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.noise_tex.repeat_x = self.noise_tex.repeat_y = True
        self.samples = min(4, ctx.max_samples)
        self._targets_size = None

        # Gölge haritası (derinlik dokusu, donanım karşılaştırmalı)
        self.shadow_size = shadow_size
        self.shadow_tex = ctx.depth_texture((shadow_size, shadow_size))
        self.shadow_tex.compare_func = "<="
        self.shadow_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.shadow_fbo = ctx.framebuffer(depth_attachment=self.shadow_tex)

        # Saha dokusu
        court = generate_court_texture(court_texture_width)
        h, w, _ = court.shape
        self.court_tex = ctx.texture((w, h), 3, np.ascontiguousarray(court).tobytes())
        self.court_tex.build_mipmaps()
        self.court_tex.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        self.court_tex.anisotropy = 8.0
        self.court_tex.repeat_x = self.court_tex.repeat_y = False

        self.floor = Mesh(ctx, *geo.plane(layout.COURT_WIDTH, layout.COURT_LENGTH))
        self.floor_model = translate(0, 0, layout.MIDCOURT_Z)
        self.apron = Mesh(ctx, *geo.plane(70, 80))
        self.apron_model = translate(0, -0.005, layout.MIDCOURT_Z)
        self.ball_mesh = Mesh(ctx, *geo.sphere(layout.BALL_RADIUS, 32, 20))
        self.ring_mesh = Mesh(ctx, *geo.cylinder(0.55, 0.01, 40))

        # Statik parçalar
        self.static_parts = [self._upload(p) for p in hoop.hoop_parts() + hoop.hoop_parts(far=True)
                             + hoop.stands_parts()]
        self.rack_parts: dict[tuple[str, bool], list] = {}
        for spot in COMPETITION_ORDER:
            if spot.kind is SpotKind.PEDESTAL:
                self.rack_parts[(spot.name, False)] = [self._upload(p) for p in hoop.pedestal_parts(spot.name)]
            else:
                for money in (False, True):
                    self.rack_parts[(spot.name, money)] = [self._upload(p) for p in hoop.rack_parts(spot.name, money)]

        # Seyirciler: tek mesh + instance tamponu, tek draw call
        person_v, person_i = crowd.person_mesh()
        instances = crowd.crowd_instances()
        self.crowd_count = len(instances)
        self.crowd_vbo = ctx.buffer(person_v.tobytes())
        self.crowd_ibo = ctx.buffer(person_i.tobytes())
        self.crowd_inst = ctx.buffer(instances.tobytes())
        self.crowd_vao = ctx.vertex_array(self.crowd_prog, [
            (self.crowd_vbo, "3f 3f 2f", "in_position", "in_normal", "in_uv"),
            (self.crowd_inst, "4f 3f 4f/i", "in_inst", "in_shirt", "in_extra"),
        ], self.crowd_ibo, index_element_size=4)

        # Oyuncu modeli: birim küre + boyu 1 m olan konik uzuvlar (player_model ölçekler)
        self.player_meshes = {"sphere": Mesh(ctx, *geo.sphere(1.0, 20, 14))}
        for key, (r0, r1) in player_model.LIMB_RADII.items():
            squash = (1.0, 1.0, player_model.FLATTEN.get(key, 1.0))
            self.player_meshes[key] = Mesh(ctx, *geo.frustum(r0, r1, 1.0, 18, squash))

        # File: yakın pota dinamik (sallanma animasyonu), uzak pota statik
        self.net_near = Mesh(ctx, geo.net_lines(layout.RIM_RADIUS), mode=moderngl.LINES, dynamic=True)
        self.net_far = Mesh(ctx, geo.net_lines(layout.RIM_RADIUS), mode=moderngl.LINES)

        # Işık: arena tavanından eğik gelen yönlü ışık
        self.light_dir = normalize(np.array([0.35, 1.0, 0.45]))
        center = np.array([0.0, 0.0, 6.0])
        light_view = look_at(center + self.light_dir * 40.0, center, up=(0.0, 0.0, -1.0))
        self.light_vp = orthographic(-19, 19, -19, 19, 1.0, 90.0) @ light_view

    # ------------------------------------------------------------------
    def _upload(self, spec: PartSpec):
        mesh = Mesh(self.ctx, *spec.geometry)
        return mesh, spec

    def _set(self, program, name: str, value) -> None:
        """Uniform'u (varsa) ayarlar. ``name in program`` üyeleri tek tek dolaştığı için
        sonuç (program, ad) başına önbelleğe alınır: kare başına binlerce çağrı yapılır."""
        key = (program.glo, name)
        uniform = self._uniforms.get(key, _MISSING)
        if uniform is _MISSING:
            uniform = program[name] if name in program else None
            self._uniforms[key] = uniform
        if uniform is not None:
            uniform.value = value

    def _draw(self, mesh: Mesh, model: np.ndarray, color=(1, 1, 1), material: int = MAT_COLOR,
              shininess: float = 24.0, specular: float = 0.25, emissive: float = 0.0, alpha: float = 1.0,
              receive_shadow: bool = True) -> None:
        p = self.scene
        p["u_model"].write(to_gl(model))
        self._set(p, "u_color", tuple(color))
        self._set(p, "u_material", material)
        self._set(p, "u_shininess", float(shininess))
        self._set(p, "u_specular", float(specular))
        self._set(p, "u_emissive", float(emissive))
        self._set(p, "u_alpha", float(alpha))
        self._set(p, "u_receive_shadow", receive_shadow)
        mesh.render(p)

    def _ensure_targets(self, size: tuple[int, int]) -> None:
        """Ekran boyutunda ara tamponlar: MSAA sahne (renk + normal/derinlik), çözülmüş dokular, AO."""
        if self._targets_size == size:
            return
        ctx, n = self.ctx, self.samples
        self.color_rb = ctx.renderbuffer(size, 4, samples=n)
        self.nd_rb = ctx.renderbuffer(size, 4, samples=n, dtype="f4")
        self.depth_rb = ctx.depth_renderbuffer(size, samples=n)
        self.gbuffer = ctx.framebuffer([self.color_rb, self.nd_rb], self.depth_rb)
        self.color_ms = ctx.framebuffer([self.color_rb])
        self.nd_ms = ctx.framebuffer([self.nd_rb])
        self.color_tex = ctx.texture(size, 4)
        self.nd_tex = ctx.texture(size, 4, dtype="f4")
        self.ao_tex = ctx.texture(size, 1)
        self.ao_blur_tex = ctx.texture(size, 1)
        for tex in (self.color_tex, self.nd_tex, self.ao_tex, self.ao_blur_tex):
            tex.filter = (moderngl.NEAREST, moderngl.NEAREST)
            tex.repeat_x = tex.repeat_y = False
        self.ao_blur_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.color_resolved = ctx.framebuffer([self.color_tex])
        self.nd_resolved = ctx.framebuffer([self.nd_tex])
        self.ao_fbo = ctx.framebuffer([self.ao_tex])
        self.ao_blur_fbo = ctx.framebuffer([self.ao_blur_tex])
        self._targets_size = size

    def _draw_depth(self, mesh: Mesh, model: np.ndarray) -> None:
        self.depth["u_model"].write(to_gl(model))
        mesh.render(self.depth)

    # ------------------------------------------------------------------
    def _casters(self, balls, money_rack, player_parts):
        for mesh, spec in self.static_parts:
            if spec.cast_shadow:
                yield mesh, spec.model
        for key, parts in self.rack_parts.items():
            spot, money = key
            if self._rack_variant_visible(spot, money, money_rack):
                for mesh, spec in parts:
                    yield mesh, spec.model
        for b in balls:
            yield self.ball_mesh, translate(*b.position) @ b.rotation
        for key, model, _color in player_parts:
            yield self.player_meshes[key], model

    @staticmethod
    def _rack_variant_visible(spot: str, money: bool, money_rack: str | None) -> bool:
        if spot.startswith("logo"):
            return True
        return money == (spot == money_rack)

    def render(self, fbo, size: tuple[int, int], camera, balls: list[BallDraw], money_rack: str | None,
               time: float, net_sway: float = 0.0, highlight=None,
               player: "player_model.PlayerState | None" = None, cheer: float = 0.0) -> None:
        """``player``: çizilecek oyuncunun durumu ya da None. ``highlight``: (x, z) işaret halkası.
        ``cheer``: 0-1 tribün coşkusu (sayı sonrası)."""
        ctx = self.ctx
        w, h = size
        self._ensure_targets(size)
        player_parts = player_model.body_parts(player) if player is not None else []
        ctx.enable(moderngl.DEPTH_TEST)
        ctx.disable(moderngl.CULL_FACE)
        ctx.disable(moderngl.BLEND)

        # 1) Gölge geçişi
        self.shadow_fbo.use()
        ctx.viewport = (0, 0, self.shadow_size, self.shadow_size)
        self.shadow_fbo.clear(depth=1.0)
        self.depth["u_light_vp"].write(to_gl(self.light_vp))
        for mesh, model in self._casters(balls, money_rack, player_parts):
            self._draw_depth(mesh, model)

        # 2) Sahne geçişi -> MSAA G-buffer (renk + görüş uzayı normal/derinlik)
        view = camera.view()
        proj = camera.projection(w / max(1, h))
        self.gbuffer.clear(*CLEAR_COLOR, 1.0, depth=1.0)
        self.nd_ms.clear(0.0, 0.0, 0.0, 0.0)          # derinlik 0 = boş piksel (SSAO atlar)
        self.gbuffer.use()
        ctx.viewport = (0, 0, w, h)
        p = self.scene
        p["u_view"].write(to_gl(view))
        p["u_proj"].write(to_gl(proj))
        p["u_light_vp"].write(to_gl(self.light_vp))
        self._set(p, "u_light_dir", tuple(self.light_dir))
        self._set(p, "u_camera_pos", tuple(camera.eye))
        self._set(p, "u_time", float(time))
        self.court_tex.use(location=0)
        self.shadow_tex.use(location=1)
        self._set(p, "u_texture", 0)
        self._set(p, "u_shadow_map", 1)

        self._draw(self.apron, self.apron_model, (0.05, 0.08, 0.18), specular=0.1)
        self._draw(self.floor, self.floor_model, material=MAT_TEXTURE, shininess=40, specular=0.35)

        for mesh, spec in self.static_parts:
            self._draw(mesh, spec.model, spec.color, spec.material, spec.shininess, spec.specular)
        for (spot, money), parts in self.rack_parts.items():
            if self._rack_variant_visible(spot, money, money_rack):
                for mesh, spec in parts:
                    self._draw(mesh, spec.model, spec.color, spec.material, spec.shininess, spec.specular)

        for key, model, color in player_parts:
            self._draw(self.player_meshes[key], model, color, shininess=18, specular=0.12)

        for b in balls:
            emissive = 0.55 if MATERIAL_FOR[b.ball_type] == hoop.MAT_BLUE_MONEY and not b.dim else 0.0
            color = (0.35, 0.35, 0.35) if b.dim else (1, 1, 1)
            self._draw(self.ball_mesh, translate(*b.position) @ b.rotation, color,
                       MATERIAL_FOR[b.ball_type], shininess=20, specular=0.18, emissive=emissive)

        # Seyirciler: tek instanced draw call
        c = self.crowd_prog
        c["u_view"].write(to_gl(view))
        c["u_proj"].write(to_gl(proj))
        self._set(c, "u_time", float(time))
        self._set(c, "u_cheer", float(cheer))
        self._set(c, "u_light_dir", tuple(self.light_dir))
        self._set(c, "u_camera_pos", tuple(camera.eye))
        self.crowd_vao.render(moderngl.TRIANGLES, instances=self.crowd_count)

        # 3) Saydam / ışıksız öğeler (G-buffer'ın normal/derinlik kanalına yazmazlar)
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        if highlight is not None:
            pulse = 0.45 + 0.25 * math.sin(time * 6.0)
            self._draw(self.ring_mesh, translate(highlight[0], 0.01, highlight[1]), (1.0, 0.85, 0.2),
                       MAT_UNLIT, alpha=pulse)
        self.net_near.write(geo.net_lines(layout.RIM_RADIUS, sway=net_sway))
        self._draw(self.net_near, hoop.net_model(), (0.95, 0.95, 0.95), MAT_UNLIT, alpha=0.9)
        self._draw(self.net_far, hoop.net_model(far=True), (0.95, 0.95, 0.95), MAT_UNLIT, alpha=0.9)
        ctx.disable(moderngl.BLEND)
        ctx.disable(moderngl.DEPTH_TEST)

        # 4) MSAA çözümleme
        ctx.copy_framebuffer(self.color_resolved, self.color_ms)
        ctx.copy_framebuffer(self.nd_resolved, self.nd_ms)

        mode = self.ssao_mode   # 0 açık, 1 kapalı, 2 yalnızca AO
        if mode != 1:
            # 5) SSAO
            self.ao_fbo.use()
            ctx.viewport = (0, 0, w, h)
            s = self.ssao_prog
            s["u_proj"].write(to_gl(proj))
            tan_half = math.tan(math.radians(camera.fov) / 2)
            s["u_tan_half"].value = (tan_half * w / max(1, h), tan_half)
            s["u_noise_scale"].value = (w / 4.0, h / 4.0)
            self.nd_tex.use(location=0)
            self.noise_tex.use(location=1)
            s["u_normal_depth"].value = 0
            s["u_noise"].value = 1
            self.fullscreen[s].render(moderngl.TRIANGLES, vertices=3)
            # 6) 4x4 bulanıklaştırma
            self.ao_blur_fbo.use()
            self.ao_tex.use(location=0)
            self.blur_prog["u_ao"].value = 0
            self.fullscreen[self.blur_prog].render(moderngl.TRIANGLES, vertices=3)

        # 7) Birleştirme: renk x AO -> hedef framebuffer
        fbo.use()
        ctx.viewport = (0, 0, w, h)
        fbo.clear(*CLEAR_COLOR, 1.0, depth=1.0)
        cp = self.composite_prog
        self.color_tex.use(location=0)
        self.ao_blur_tex.use(location=1)
        cp["u_color"].value = 0
        cp["u_ao"].value = 1
        cp["u_mode"].value = {0: 1, 1: 0, 2: 2}[mode]
        cp["u_strength"].value = 1.0
        self.fullscreen[cp].render(moderngl.TRIANGLES, vertices=3)
        ctx.enable(moderngl.DEPTH_TEST)
