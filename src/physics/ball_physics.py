"""Basketbol topu fiziği (hava direnci ihmal edilir): yerçekimi, çember/panya/zemin çarpışmaları,
topun dönüşü (backspin, sürtünme ve yuvarlanma) ve sayı tespiti.

Grafikten bağımsızdır; yalnızca NumPy kullanır.
"""
import math
from dataclasses import dataclass, field

import numpy as np

from src.game import layout

GRAVITY = 9.81
SUBSTEP = 1.0 / 600.0           # pota çevresinde alt adım (sn): hızlı top çemberi kaçırmasın
COARSE_STEP = 1.0 / 120.0       # serbest uçuş ve zeminde alt adım
ROLLING_FRICTION = 3.0          # yerde yuvarlanma sönümü (1/sn)
RIM_RESTITUTION = 0.55
BOARD_RESTITUTION = 0.65
FLOOR_RESTITUTION = 0.72
FLOOR_FRICTION = 0.6            # zemin sürtünme katsayısı (Coulomb)
BACKSPIN_RATE = 2.5 * 2 * math.pi   # tipik şut: saniyede ~2.5 tur geri dönüş (rad/sn)
INERTIA_K = 2.0 / 3.0           # içi boş küre: I = k m r²


@dataclass
class Hoop:
    center: np.ndarray = field(default_factory=lambda: np.array([0.0, layout.RIM_HEIGHT, 0.0]))
    rim_radius: float = layout.RIM_RADIUS
    tube_radius: float = layout.RIM_TUBE
    board_front_z: float = layout.BACKBOARD_FRONT_Z
    board_half_width: float = layout.BACKBOARD_HALF_WIDTH
    board_bottom: float = layout.BACKBOARD_BOTTOM
    board_top: float = layout.BACKBOARD_TOP
    board_thickness: float = layout.BACKBOARD_THICKNESS


@dataclass
class BallBody:
    position: np.ndarray
    velocity: np.ndarray
    radius: float = layout.BALL_RADIUS
    made: bool = False            # çemberin içinden aşağı geçti
    touched_rim: bool = False
    touched_floor: bool = False
    resting: bool = False
    in_net_time: float = 0.0      # file içindeki süre (animasyon için)
    angular_velocity: np.ndarray | None = None   # açısal hız vektörü (rad/sn), dünya ekseninde
    orientation: np.ndarray | None = None        # 3x3 dönüş matrisi (topun yerel -> dünya)

    def __post_init__(self):
        self.position = np.asarray(self.position, dtype=float).copy()
        self.velocity = np.asarray(self.velocity, dtype=float).copy()
        self.angular_velocity = (np.zeros(3) if self.angular_velocity is None
                                 else np.asarray(self.angular_velocity, dtype=float).copy())
        self.orientation = (np.eye(3) if self.orientation is None
                            else np.asarray(self.orientation, dtype=float)[:3, :3].copy())

    @property
    def contact_slip(self) -> np.ndarray:
        """Zemine değen noktanın hızı: v + ω x (-r ŷ). Yuvarlanırken sıfırdır."""
        return self.velocity + np.cross(self.angular_velocity, [0.0, -self.radius, 0.0])


def backspin(velocity, rate: float = BACKSPIN_RATE) -> np.ndarray:
    """Uçuş yönüne göre geri dönüş (backspin) açısal hızı: topun üstü atıcıya doğru döner.

    ω = rate * (d x ŷ); d yatay uçuş yönü.
    """
    v = np.asarray(velocity, dtype=float)
    horizontal = np.array([v[0], 0.0, v[2]])
    n = float(np.linalg.norm(horizontal))
    if n < 1e-9:
        return np.zeros(3)
    d = horizontal / n
    return rate * np.cross(d, [0.0, 1.0, 0.0])


def rotation_from_vector(phi) -> np.ndarray:
    """Dönüş vektörü (eksen * açı) -> 3x3 matris (Rodrigues)."""
    phi = np.asarray(phi, dtype=float)
    angle = float(np.linalg.norm(phi))
    if angle < 1e-12:
        return np.eye(3)
    x, y, z = phi / angle
    c, s, t = math.cos(angle), math.sin(angle), 1.0 - math.cos(angle)
    return np.array([
        [t * x * x + c, t * x * y - s * z, t * x * z + s * y],
        [t * x * y + s * z, t * y * y + c, t * y * z - s * x],
        [t * x * z - s * y, t * y * z + s * x, t * z * z + c],
    ])


def _orthonormalize(m: np.ndarray) -> np.ndarray:
    """Kayan nokta hatası birikmesin diye dönüş matrisini Gram-Schmidt ile düzeltir."""
    x = m[:, 0] / np.linalg.norm(m[:, 0])
    y = m[:, 1] - x * (x @ m[:, 1])
    y /= np.linalg.norm(y)
    return np.column_stack([x, y, np.cross(x, y)])


class PhysicsWorld:
    """Not: iç döngü saf Python float'larıyla yazıldı; 3 elemanlı NumPy dizilerinde
    işlem başına maliyet, hesabın kendisinden çok daha yüksektir."""

    def __init__(self, hoop: Hoop | None = None):
        self.hoop = hoop or Hoop()

    def step(self, ball: BallBody, dt: float) -> list[str]:
        """Topu ``dt`` saniye ilerletir. Olaylar: 'rim', 'board', 'floor', 'made'."""
        events: list[str] = []
        if ball.resting or dt <= 0:
            return events
        s = _State(ball)
        remaining = dt
        while remaining > 1e-12 and not s.resting:
            # Pota çevresinde ince, diğer yerlerde kaba adım
            near = (s.y > self.hoop.center[1] - 0.9
                    and abs(s.x - self.hoop.center[0]) < 1.4 and abs(s.z - self.hoop.center[2]) < 1.4)
            h = min(remaining, SUBSTEP if near else COARSE_STEP)
            self._substep(s, h, events)
            s.integrate_rotation(h)
            remaining -= h
        s.write_back(ball)
        # Yönelim: adım boyunca biriken ω·h kadar döndür
        if s.rx or s.ry or s.rz:
            ball.orientation = _orthonormalize(rotation_from_vector((s.rx, s.ry, s.rz)) @ ball.orientation)
        return events

    # ------------------------------------------------------------------
    def _substep(self, s: "_State", h: float, events: list[str]) -> None:
        hoop = self.hoop
        cx, cy, cz = hoop.center
        prev_y = s.y

        s.vy -= GRAVITY * h
        s.x += s.vx * h
        s.y += s.vy * h
        s.z += s.vz * h

        self._collide_rim(s, events)
        self._collide_board(s, events)

        rx, rz = s.x - cx, s.z - cz
        if (not s.made and not s.touched_floor and s.vy < 0 and prev_y >= cy > s.y
                and math.hypot(rx, rz) < hoop.rim_radius - 0.25 * s.r):
            s.made = True
            events.append("made")

        # File: içinden geçen topu yavaşlatıp merkeze çeker
        if s.made and cy - 0.45 < s.y < cy:
            s.in_net_time += h
            s.vx -= rx * 25.0 * h
            s.vz -= rz * 25.0 * h
            damp = 1.0 - 3.0 * h
            s.vx *= damp
            s.vy *= damp
            s.vz *= damp

        self._collide_floor(s, h, events)

    def _collide_rim(self, s: "_State", events: list[str]) -> None:
        hoop = self.hoop
        cx, cy, cz = hoop.center
        rx, rz = s.x - cx, s.z - cz
        hl = math.hypot(rx, rz)
        if hl < 1e-9:
            return  # tam merkezde: çembere uzak
        qx, qy, qz = cx + rx / hl * hoop.rim_radius, cy, cz + rz / hl * hoop.rim_radius
        nx, ny, nz = s.x - qx, s.y - qy, s.z - qz
        dist = math.sqrt(nx * nx + ny * ny + nz * nz)
        limit = s.r + hoop.tube_radius
        if dist >= limit or dist < 1e-9:
            return
        nx, ny, nz = nx / dist, ny / dist, nz / dist
        s.x, s.y, s.z = qx + nx * limit, qy + ny * limit, qz + nz * limit
        vn = s.vx * nx + s.vy * ny + s.vz * nz
        if vn < 0:
            # teğet bileşen biraz sürtünür, normal bileşen sekme katsayısıyla yansır
            tx, ty, tz = s.vx - vn * nx, s.vy - vn * ny, s.vz - vn * nz
            k = -RIM_RESTITUTION * vn
            s.vx, s.vy, s.vz = tx * 0.85 + k * nx, ty * 0.85 + k * ny, tz * 0.85 + k * nz
            # teğet sürtünmenin topa uyguladığı tork: temas noktası -r·n
            s.add_spin_impulse(-nx * s.r, -ny * s.r, -nz * s.r, -0.15 * tx, -0.15 * ty, -0.15 * tz)
            if not s.touched_rim or abs(vn) > 0.6:
                events.append("rim")
            s.touched_rim = True

    def _collide_board(self, s: "_State", events: list[str]) -> None:
        hoop = self.hoop
        if not (abs(s.x - hoop.center[0]) <= hoop.board_half_width and hoop.board_bottom <= s.y <= hoop.board_top):
            return
        front = hoop.board_front_z
        back = front - hoop.board_thickness
        if s.z - s.r < front and s.z > back:
            s.z = front + s.r
            if s.vz < 0:
                s.vz = -s.vz * BOARD_RESTITUTION
                s.add_spin_impulse(0.0, 0.0, -s.r, -0.1 * s.vx, -0.1 * s.vy, 0.0)
                s.vx *= 0.9
                s.vy *= 0.9
                events.append("board")

    def _collide_floor(self, s: "_State", h: float, events: list[str]) -> None:
        if s.y - s.r >= 0.0:
            return
        s.y = s.r
        if s.vy < 0:
            impact = -s.vy
            s.vy = impact * FLOOR_RESTITUTION
            # Sekme anındaki sürtünme impulsu: backspin'li top geri sekip "fren yapar"
            _floor_friction(s, FLOOR_FRICTION * (1.0 + FLOOR_RESTITUTION) * impact)
            if impact > 0.8:
                events.append("floor")
            s.touched_floor = True
            if s.vy < 0.35:
                s.vy = 0.0
        if s.vy == 0.0:
            _floor_friction(s, FLOOR_FRICTION * GRAVITY * h)
            roll = math.exp(-ROLLING_FRICTION * h)
            s.vx *= roll
            s.vz *= roll
            s.wx *= roll
            s.wz *= roll
            if math.hypot(s.vx, s.vz) < 0.05:
                s.resting = True
                s.vx = s.vy = s.vz = 0.0
                s.wx = s.wy = s.wz = 0.0


def _floor_friction(s: "_State", max_dv: float) -> None:
    """Zemindeki kaymayı (temas noktası hızı) en fazla ``max_dv`` kadar azaltan sürtünme.

    Temas noktası -r·ŷ; kayma u = v + ω x (-r ŷ) = (vx + wz r, 0, vz - wx r).
    Kaymayı tamamen yok eden impuls Δv = -u k/(1+k) (k = I / m r²).
    """
    ux, uz = s.vx + s.wz * s.r, s.vz - s.wx * s.r
    slip = math.hypot(ux, uz)
    if slip < 1e-9:
        return
    need = slip * INERTIA_K / (1.0 + INERTIA_K)
    scale = min(1.0, max_dv / need) * INERTIA_K / (1.0 + INERTIA_K)
    dvx, dvz = -ux * scale, -uz * scale
    s.add_spin_impulse(0.0, -s.r, 0.0, dvx, 0.0, dvz)
    s.vx += dvx
    s.vz += dvz


class _State:
    """BallBody'nin adım boyunca float olarak tutulan kopyası."""
    __slots__ = ("x", "y", "z", "vx", "vy", "vz", "wx", "wy", "wz", "rx", "ry", "rz", "r", "made",
                 "touched_rim", "touched_floor", "resting", "in_net_time")

    def __init__(self, b: BallBody):
        self.x, self.y, self.z = (float(c) for c in b.position)
        self.vx, self.vy, self.vz = (float(c) for c in b.velocity)
        self.wx, self.wy, self.wz = (float(c) for c in b.angular_velocity)
        self.rx = self.ry = self.rz = 0.0      # adım boyunca biriken dönüş vektörü
        self.r = b.radius
        self.made, self.touched_rim = b.made, b.touched_rim
        self.touched_floor, self.resting = b.touched_floor, b.resting
        self.in_net_time = b.in_net_time

    def integrate_rotation(self, h: float) -> None:
        self.rx += self.wx * h
        self.ry += self.wy * h
        self.rz += self.wz * h

    def add_spin_impulse(self, cx, cy, cz, dvx, dvy, dvz) -> None:
        """Temas noktasında (merkeze göre c) hız değişimi Δv doğuran impulsun açısal etkisi:
        Δω = (c x Δv) / (k r²)."""
        inv = 1.0 / (INERTIA_K * self.r * self.r)
        self.wx += (cy * dvz - cz * dvy) * inv
        self.wy += (cz * dvx - cx * dvz) * inv
        self.wz += (cx * dvy - cy * dvx) * inv

    def write_back(self, b: BallBody) -> None:
        b.position[:] = (self.x, self.y, self.z)
        b.velocity[:] = (self.vx, self.vy, self.vz)
        b.angular_velocity[:] = (self.wx, self.wy, self.wz)
        b.made, b.touched_rim = self.made, self.touched_rim
        b.touched_floor, b.resting = self.touched_floor, self.resting
        b.in_net_time = self.in_net_time
