"""Atış yapan oyuncunun eklemli modeli ve animasyonu (saf NumPy, GPU gerektirmez).

Model, yaklaşık 1.98 m boyunda bir iskeletten oluşur: kalça, omurga, boyun, baş, iki kol
(omuz-dirsek-bilek) ve iki bacak (kalça-diz-ayak bileği). Eklem konumları her karede durumdan
(güç barı, atış sonrası süre, yürüyüş) hesaplanır; kollar ve bacaklar iki kemikli ters kinematik
(2-bone IK) ile çözülür: eller topu tutar, ayaklar yere basar.

Yerel koordinatlar: oyuncu +z'ye bakar, y yukarı, oyuncunun sağı -x.
Çıktı: (geometri_anahtarı, model_matrisi, renk) listesi; renderer anahtar başına bir mesh önbellekler.
"""
import math
from dataclasses import dataclass

import numpy as np

from src.game import layout
from src.graphics.utils.math_utils import rotate_x, rotate_y, scale, translate

# --- vücut ölçüleri (metre) ----------------------------------------------
HIP_HEIGHT = 1.02
HIP_HALF_WIDTH = 0.105
THIGH = 0.47
SHIN = 0.45
ANKLE_HEIGHT = 0.085
SPINE = 0.60            # kalça merkezi -> göğüs üstü (omuz hattı)
SHOULDER_HALF_WIDTH = 0.215
NECK = 0.10
HEAD_RADIUS = 0.112
UPPER_ARM = 0.32
FOREARM = 0.29
HAND = 0.09             # bilekten avuç ortasına

# --- top tutuşu -----------------------------------------------------------
HOLD_LOW = 1.25         # güç barı 0 iken topun yüksekliği (göğüs)
HOLD_FORWARD = 0.35
RELEASE_ANIM = 0.62     # atış sonrası sıçrama + takip hareketi süresi (sn)
JUMP_HEIGHT = 0.30

SKIN = (0.55, 0.38, 0.28)
SHOE = (0.94, 0.94, 0.95)
SOLE = (0.12, 0.12, 0.13)
HAIR = (0.06, 0.05, 0.05)
TRIM = (0.96, 0.96, 0.96)


@dataclass
class PlayerState:
    """Renderer'ın oyuncuyu çizmek için ihtiyaç duyduğu her şey."""
    position: tuple[float, float]
    facing: tuple[float, float]               # potaya doğru yatay birim vektör
    jersey: tuple[float, float, float] = (0.85, 0.15, 0.18)
    skin: tuple[float, float, float] = SKIN
    holding: bool = False                     # elinde top var mı
    lift: float = 0.0                         # güç barı değeri (0-1): top ne kadar yukarıda
    charging: bool = False
    since_release: float = 10.0               # son atıştan beri geçen süre
    walk_progress: float | None = None        # istasyonlar arası yürüyüş (0-1)
    walk_direction: tuple[float, float] | None = None
    time: float = 0.0


def held_ball_offset(lift: float) -> tuple[float, float]:
    """Eldeki topun (yükseklik, ileri mesafe) değeri. ``ball_object`` ile ortak kullanılır."""
    y = HOLD_LOW + lift * (layout.RELEASE_HEIGHT - HOLD_LOW)
    return y, HOLD_FORWARD - 0.05 * lift


# ==========================================================================
# Yardımcılar
def _smooth(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


# Not: 3 elemanlı vektörlerde np.cross / np.linalg.norm çağrı maliyeti hesabın kendisinden
# çok yüksek; oyuncu her karede ~40 parça ürettiği için bu ikisi elle yazıldı.
def _length(v) -> float:
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def _cross(a, b) -> np.ndarray:
    return np.array([a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]])


def _norm(v) -> np.ndarray:
    v = np.asarray(v, dtype=float)
    n = _length(v)
    return v / n if n > 1e-9 else v


def solve_two_bone(root, target, l1: float, l2: float, pole) -> tuple[np.ndarray, np.ndarray]:
    """İki kemikli IK: kök, hedef ve kemik boyları -> (orta eklem, uç). Uzanamıyorsa kol düzleşir.

    Orta eklem (dirsek/diz), kök-hedef doğrusundan ``pole`` yönüne doğru büküler.
    """
    root = np.asarray(root, dtype=float)
    to = np.asarray(target, dtype=float) - root
    dist = _length(to)
    direction = to / dist if dist > 1e-9 else np.array([0.0, -1.0, 0.0])
    d = min(max(dist, abs(l1 - l2) + 1e-4), l1 + l2 - 1e-4)
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    p = np.asarray(pole, dtype=float)
    p = p - direction * (p @ direction)
    if _length(p) < 1e-6:   # pole doğrultuya paralel: herhangi bir dik yön
        p = _cross(direction, (1.0, 0.0, 0.0))
    p = _norm(p)
    joint = root + direction * a + p * h
    end = root + direction * d
    return joint, end


def segment_matrix(a, b, x_hint=(1.0, 0.0, 0.0)) -> np.ndarray:
    """Yerel +y ekseni a'dan b'ye uzanacak, boyu |b-a| olacak şekilde ölçekleyen dönüşüm."""
    a = np.asarray(a, dtype=float)
    y = np.asarray(b, dtype=float) - a
    length = _length(y)
    y = y / length if length > 1e-9 else np.array([0.0, 1.0, 0.0])
    x = np.asarray(x_hint, dtype=float)
    x = x - y * (x @ y)
    if _length(x) < 1e-6:
        x = _cross(y, (0.0, 0.0, 1.0))
    x = _norm(x)
    z = _cross(x, y)
    length = max(length, 1e-6)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2] = x, y * length, z
    m[:3, 3] = a
    return m


def ellipsoid(center, radii, rotation: np.ndarray | None = None) -> np.ndarray:
    m = translate(*center)
    if rotation is not None:
        m = m @ rotation
    return m @ scale(*radii)


def shot_crouch(lift: float) -> float:
    """Şut ritmi: güç barı dolarken önce çömel (0-0.5), sonra bacakları açarak yüksel (0.5-0.9)."""
    if lift <= 0.5:
        return 0.3 + 0.7 * _smooth(lift / 0.5)
    return 1.0 - 0.95 * _smooth((lift - 0.5) / 0.4)


# ==========================================================================
# Poz
@dataclass
class Skeleton:
    pelvis: np.ndarray
    chest: np.ndarray
    neck: np.ndarray
    head: np.ndarray
    shoulders: tuple[np.ndarray, np.ndarray]     # (sağ, sol)
    elbows: tuple[np.ndarray, np.ndarray]
    wrists: tuple[np.ndarray, np.ndarray]
    hands: tuple[np.ndarray, np.ndarray]
    hips: tuple[np.ndarray, np.ndarray]
    knees: tuple[np.ndarray, np.ndarray]
    ankles: tuple[np.ndarray, np.ndarray]
    toes: tuple[np.ndarray, np.ndarray]
    lean: float
    yaw: float                                   # yerel bakış (yürürken hareket yönüne döner)
    ball: np.ndarray | None                      # eldeki topun yerel konumu


RIGHT, LEFT = -1.0, 1.0   # yerel x işareti


def _body_yaw(state: PlayerState) -> float:
    """Yürürken gövde hareket yönüne döner; dururken potaya bakar (potaya göre yerel açı, radyan)."""
    if state.walk_progress is None or state.walk_direction is None:
        return 0.0
    fx, fz = state.facing
    dx, dz = state.walk_direction
    rel = math.atan2(dx, dz) - math.atan2(fx, fz)
    rel = (rel + math.pi) % (2 * math.pi) - math.pi
    p = state.walk_progress
    return rel * _smooth(min(p, 1.0 - p) * 5.0)


def build_skeleton(state: PlayerState) -> Skeleton:
    t = state.time
    since = state.since_release
    releasing = since < RELEASE_ANIM and not state.holding
    walking = state.walk_progress is not None
    lift = state.lift if (state.holding and state.charging) else 0.0

    # --- gövde yüksekliği: çömelme, sıçrama, nefes ---------------------
    crouch = 0.18                                      # hazır duruş
    tiptoe = 0.0                                       # parmak ucunda yükselme
    if state.holding:
        crouch = shot_crouch(lift) if state.charging else 0.3
        tiptoe = 0.05 * _smooth((lift - 0.7) / 0.25) if state.charging else 0.0
    jump = 0.0
    if releasing:
        jump = JUMP_HEIGHT * max(0.0, math.sin(math.pi * min(since / 0.5, 1.0)))
        land = max(0.0, since - 0.45) / (RELEASE_ANIM - 0.45)
        crouch = 0.05 + 0.4 * math.sin(math.pi * min(land, 1.0))
    elif walking:
        crouch = 0.22
    breath = 0.006 * math.sin(t * 2.2)
    hip_y = HIP_HEIGHT - crouch * 0.20 + jump + tiptoe
    if walking:
        hip_y += 0.025 * abs(math.sin(t * 2 * math.pi * 2.2))
    lean = crouch * 0.22 + (0.18 if walking else 0.0) - (0.08 if releasing and since < 0.3 else 0.0)

    pelvis = np.array([0.0, hip_y, -0.03 * crouch])
    up = rotate_x(lean)[:3, :3] @ np.array([0.0, 1.0, 0.0])
    chest = pelvis + up * (SPINE + breath)
    neck = chest + up * NECK * 0.6 + np.array([0.0, NECK * 0.4, 0.0])
    head = neck + np.array([0.0, HEAD_RADIUS * 1.05, 0.015])
    shoulders = (chest + np.array([RIGHT * SHOULDER_HALF_WIDTH, -0.035, 0.0]),
                 chest + np.array([LEFT * SHOULDER_HALF_WIDTH, -0.035, 0.0]))
    hips = (pelvis + np.array([RIGHT * HIP_HALF_WIDTH, -0.04, 0.0]),
            pelvis + np.array([LEFT * HIP_HALF_WIDTH, -0.04, 0.0]))

    # --- bacaklar --------------------------------------------------------
    knees, ankles, toes = [], [], []
    stride_phase = t * 2 * math.pi * 2.2
    for side, hip in zip((RIGHT, LEFT), hips):
        foot = np.array([side * (HIP_HALF_WIDTH + 0.04), ANKLE_HEIGHT, 0.0])
        if state.holding or releasing:
            foot[2] = 0.06 if side == LEFT else -0.04     # şut duruşu: sol ayak hafif önde
        toe_drop = 0.0
        if walking:
            s = math.sin(stride_phase + (0.0 if side == RIGHT else math.pi))
            foot[2] += 0.32 * s
            foot[1] += 0.10 * max(0.0, math.cos(stride_phase + (0.0 if side == RIGHT else math.pi)))
        if jump > 0.0 or tiptoe > 0.0:
            foot[1] += max(0.0, jump - 0.04) + tiptoe
            toe_drop = min(1.0, max(jump / 0.12, tiptoe / 0.05))   # havada / parmak ucunda
        knee, ankle = solve_two_bone(hip, foot, THIGH, SHIN, pole=(side * 0.15, 0.0, 1.0))
        toe_dir = _norm(np.array([0.0, -0.75 * toe_drop, 1.0]))
        knees.append(knee)
        ankles.append(ankle)
        toes.append(ankle + toe_dir * 0.17 + np.array([0.0, -0.05 * (1 - toe_drop), 0.0]))

    # --- kollar ---------------------------------------------------------
    ball = None
    if state.holding:
        by, bz = held_ball_offset(lift)
        ball = np.array([0.0, by + jump, bz])
        r = layout.BALL_RADIUS
        shoot = _smooth((lift - 0.35) / 0.4)          # göğüs tutuşu -> şut tutuşu
        right_target = ball + (1 - shoot) * np.array([RIGHT * (r + 0.01), -0.02, -0.03]) \
            + shoot * np.array([RIGHT * 0.02, -r - 0.015, -0.05])
        left_target = ball + np.array([LEFT * (r + 0.015), -0.01 + 0.02 * shoot, -0.02])
        right_pole = (1 - shoot) * np.array([RIGHT, -1.0, -0.4]) + shoot * np.array([RIGHT * 0.3, -0.6, 0.6])
        left_pole = np.array([LEFT, -1.0, -0.3 + 0.5 * shoot])
    elif releasing:
        k = _smooth((since - 0.30) / (RELEASE_ANIM - 0.30))   # takip hareketi -> kollar iner
        # takip hareketi: atış kolu potaya doğru uzanır, bilek aşağı kırılır ("kuğu boynu")
        high_r = np.array([RIGHT * 0.08, layout.RELEASE_HEIGHT - 0.05 + jump, 0.55])
        high_l = np.array([LEFT * 0.16, layout.RELEASE_HEIGHT - 0.25 + jump, 0.40])
        low_r = shoulders[0] + np.array([RIGHT * 0.06, -0.55, 0.12])
        low_l = shoulders[1] + np.array([LEFT * 0.06, -0.55, 0.12])
        right_target = high_r + (low_r - high_r) * k
        left_target = high_l + (low_l - high_l) * k
        right_pole = np.array([RIGHT * 0.3, -0.4, 0.8])
        left_pole = np.array([LEFT, -0.5, 0.3])
    else:
        swing = 0.22 * math.sin(stride_phase) if walking else 0.015 * math.sin(t * 1.7)
        right_target = shoulders[0] + np.array([RIGHT * 0.07, -0.58, 0.05 - swing])
        left_target = shoulders[1] + np.array([LEFT * 0.07, -0.58, 0.05 + swing])
        right_pole = np.array([RIGHT * 0.2, 0.0, -1.0])
        left_pole = np.array([LEFT * 0.2, 0.0, -1.0])

    flex = (1.0 - _smooth((since - 0.25) / 0.3), 0.0) if releasing else (0.0, 0.0)
    elbows, wrists, hands = [], [], []
    for shoulder, target, pole, bend in ((shoulders[0], right_target, right_pole, flex[0]),
                                         (shoulders[1], left_target, left_pole, flex[1])):
        # hedef avuç ortası: bileği, el boyu kadar geride çöz
        arm_dir = _norm(target - shoulder)
        wrist_target = target - arm_dir * HAND
        elbow, wrist = solve_two_bone(shoulder, wrist_target, UPPER_ARM, FOREARM, pole)
        elbows.append(elbow)
        wrists.append(wrist)
        # el, bilekten hedefe uzanır (hedef menzildeyse avuç tam hedefte olur)
        to_target = target - wrist
        hand_dir = _norm(to_target) if _length(to_target) > 1e-4 else _norm(wrist - elbow)
        if bend > 0.0:
            hand_dir = _norm(hand_dir * (1.0 - bend) + np.array([0.0, -0.8, 0.6]) * bend)
        hands.append(wrist + hand_dir * HAND)

    return Skeleton(pelvis, chest, neck, head, shoulders, tuple(elbows), tuple(wrists), tuple(hands),
                    hips, tuple(knees), tuple(ankles), tuple(toes), lean, _body_yaw(state), ball)


# ==========================================================================
# Parçalar
def _darker(c, k=0.7):
    return tuple(min(1.0, x * k) for x in c)


def body_parts(state: PlayerState) -> list[tuple[str, np.ndarray, tuple]]:
    """(geometri_anahtarı, dünya model matrisi, renk) listesi.

    Geometri anahtarları renderer'daki birim mesh'lere karşılık gelir:
    ``sphere`` (r=1), ``limb_*`` (boyu 1 olan konik silindirler), ``torso``, ``shorts``.
    """
    sk = build_skeleton(state)
    (x, z), (fx, fz) = state.position, state.facing
    base = translate(x, 0.0, z) @ rotate_y(math.atan2(fx, fz) + sk.yaw)
    jersey, skin = state.jersey, state.skin
    shorts = _darker(jersey, 0.82)
    lean_rot = rotate_x(sk.lean)

    parts: list[tuple[str, np.ndarray, tuple]] = []

    def add(key, local, color):
        parts.append((key, base @ local, color))

    # Gövde: forma (kolsuz), şort, kalça
    up = _norm(sk.chest - sk.pelvis)
    add("torso", segment_matrix(sk.pelvis + up * 0.05, sk.chest - up * 0.08), jersey)
    # göğüs/sırt: omuzları yuvarlatan basık elipsoid, yaka ve kol oyuntusu
    add("sphere", ellipsoid(sk.chest - up * 0.1, (0.215, 0.15, 0.13), lean_rot), jersey)
    add("sphere", ellipsoid(sk.chest - up * 0.005 + lean_rot[:3, :3] @ np.array([0, 0, 0.012]),
                            (0.075, 0.03, 0.09), lean_rot), TRIM)
    for side in (RIGHT, LEFT):   # sırt kası / omuz başı (deltoid)
        add("sphere", ellipsoid(sk.shoulders[0 if side == RIGHT else 1] + np.array([side * 0.01, 0.01, 0.0]),
                                (0.075, 0.07, 0.075)), skin)
    add("shorts", segment_matrix(sk.pelvis + np.array([0.0, 0.08, 0.0]), sk.pelvis - np.array([0.0, 0.16, 0.0])), shorts)
    # Boyun, baş, saç, kulaklar
    add("limb_neck", segment_matrix(sk.chest - np.array([0, 0.03, 0]), sk.neck + np.array([0, 0.03, 0])), skin)
    add("sphere", ellipsoid(sk.head, (HEAD_RADIUS * 0.92, HEAD_RADIUS * 1.08, HEAD_RADIUS)), skin)
    add("sphere", ellipsoid(sk.head + np.array([0.0, 0.035, -0.012]),
                            (HEAD_RADIUS * 0.95, HEAD_RADIUS * 0.85, HEAD_RADIUS * 0.98)), HAIR)
    for side in (RIGHT, LEFT):
        add("sphere", ellipsoid(sk.head + np.array([side * HEAD_RADIUS * 0.9, -0.005, 0.0]), (0.018, 0.03, 0.022)), skin)
    add("sphere", ellipsoid(sk.head + np.array([0.0, -0.01, HEAD_RADIUS * 0.92]), (0.018, 0.025, 0.02)), _darker(skin, 0.95))  # burun
    for side in (RIGHT, LEFT):   # gözler ve kaşlar
        add("sphere", ellipsoid(sk.head + np.array([side * 0.038, 0.018, HEAD_RADIUS * 0.86]), (0.014, 0.009, 0.01)), (0.06, 0.05, 0.05))
        add("sphere", ellipsoid(sk.head + np.array([side * 0.038, 0.04, HEAD_RADIUS * 0.85]), (0.02, 0.006, 0.01)), HAIR)

    # Kollar: omuz, üst kol, dirsek, ön kol, bileklik, el
    for i in range(2):
        s, e, w, h = sk.shoulders[i], sk.elbows[i], sk.wrists[i], sk.hands[i]
        add("sphere", ellipsoid(s, (0.065, 0.06, 0.065)), skin)
        add("limb_upper_arm", segment_matrix(s, e), skin)
        add("sphere", ellipsoid(e, (0.044, 0.044, 0.044)), skin)
        add("limb_forearm", segment_matrix(e, w), skin)
        add("limb_band", segment_matrix(w - (w - e) * 0.18, w), TRIM if i == 0 else jersey)
        hand_dir = _norm(h - w)
        add("sphere", segment_matrix(w, h + hand_dir * 0.03) @ translate(0, 0.5, 0) @ scale(0.042, 0.55, 0.022), _darker(skin, 0.96))

    # Bacaklar: şort paçası, uyluk, diz, baldır, çorap, ayakkabı
    for i in range(2):
        hip, knee, ankle, toe = sk.hips[i], sk.knees[i], sk.ankles[i], sk.toes[i]
        add("limb_thigh", segment_matrix(hip, knee), skin)
        add("limb_short_leg", segment_matrix(hip + np.array([0, 0.06, 0]), hip + (knee - hip) * 0.62), shorts)
        add("limb_hem", segment_matrix(hip + (knee - hip) * 0.56, hip + (knee - hip) * 0.62), TRIM)
        add("sphere", ellipsoid(knee, (0.058, 0.058, 0.058)), skin)
        add("limb_shin", segment_matrix(knee, ankle), skin)
        add("limb_sock", segment_matrix(ankle + (knee - ankle) * 0.22, ankle - np.array([0, 0.02, 0])), TRIM)
        foot_dir = _norm(toe - ankle)
        shoe_center = ankle + foot_dir * 0.07 + np.array([0.0, -0.03, 0.0])
        yaw = math.atan2(foot_dir[0], foot_dir[2])
        pitch = -math.asin(max(-1.0, min(1.0, foot_dir[1])))
        rot = rotate_y(yaw) @ rotate_x(pitch)
        add("sphere", ellipsoid(shoe_center, (0.058, 0.05, 0.145), rot), SHOE)
        add("sphere", ellipsoid(shoe_center + rot[:3, :3] @ np.array([0.0, -0.035, 0.0]), (0.06, 0.018, 0.15), rot), SOLE)
    return parts


# Birim mesh'lerin (r_alt, r_üst) yarıçapları: boy 1 m, segment_matrix ile ölçeklenir.
LIMB_RADII = {
    "limb_neck": (0.055, 0.05),
    "limb_upper_arm": (0.058, 0.046),
    "limb_forearm": (0.045, 0.033),
    "limb_band": (0.038, 0.038),
    "limb_thigh": (0.09, 0.064),
    "limb_short_leg": (0.105, 0.095),
    "limb_hem": (0.1, 0.1),
    "limb_shin": (0.062, 0.04),
    "limb_sock": (0.042, 0.04),
    "torso": (0.165, 0.2),      # bel -> göğüs (önden arkaya basık çizilir)
    "shorts": (0.19, 0.175),
}
FLATTEN = {"torso": 0.65, "shorts": 0.75}
