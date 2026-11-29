"""Tribün seyircileri: tek bir oturan insan mesh'i + koltuk başına instance verisi (saf NumPy).

Tüm kalabalık tek bir instanced draw call ile çizilir. Her instance: konum + yön (4f),
forma rengi (3f), ek veri (4f: ten tonu, faz, boy ölçeği, coşku). Sallanma, kol kaldırma ve
sayı sonrası ayağa kalkma tamamen vertex shader'da (crowd.vert) yapılır.

Mesh vertex'lerinde uv alanı parça bilgisi taşır: u = parça (0 forma, 1 ten, 2 pantolon, 3 kol),
v = kolun tarafı (-1 / +1; diğer parçalarda 0).
"""
import math
import random

import numpy as np

from src.game import layout
from src.graphics import mesh as geo

PART_SHIRT, PART_SKIN, PART_PANTS, PART_ARM = 0.0, 1.0, 2.0, 3.0
SEAT_SPACING = 0.56
EMPTY_SEAT_RATE = 0.08

# Tribün basamakları (stands_parts ile ortak): (basamak sayısı, derinlik, ilk yükseklik, artış)
SIDE_TIERS = 10
END_TIERS = 8
TIER_DEPTH = 1.2
TIER_BASE = 0.6
TIER_RISE = 0.55
SIDE_OFFSET = 3.2        # saha kenarından ilk basamağa
END_OFFSET = 5.0         # dip çizgiden ilk basamağa

SHIRT_PALETTE = [
    (0.80, 0.12, 0.15), (0.10, 0.25, 0.70), (0.92, 0.92, 0.92), (0.10, 0.10, 0.12),
    (0.95, 0.70, 0.10), (0.15, 0.50, 0.25), (0.55, 0.20, 0.55), (0.85, 0.40, 0.10),
    (0.35, 0.60, 0.85), (0.60, 0.60, 0.62),
]


def tier_height(tier: int) -> float:
    return TIER_BASE + tier * TIER_RISE


def _part(vertices: np.ndarray, part: float, side: float = 0.0) -> np.ndarray:
    v = vertices.copy()
    v[:, 6] = part
    v[:, 7] = side
    return v


def _place(builder_result, offset, part, side=0.0):
    verts, idx = builder_result
    verts = verts.copy()
    verts[:, :3] += offset
    return _part(verts, part, side), idx


def person_mesh() -> tuple[np.ndarray, np.ndarray]:
    """Oturan, +z'ye bakan basit insan figürü (orijin: oturduğu basamağın üst yüzeyi)."""
    pieces = [
        _place(geo.box(0.34, 0.42, 0.12), (0.0, 0.21, 0.42), PART_PANTS),     # baldırlar
        _place(geo.box(0.36, 0.13, 0.46), (0.0, 0.48, 0.20), PART_PANTS),     # uyluklar
        _place(geo.box(0.38, 0.52, 0.24), (0.0, 0.80, 0.0), PART_SHIRT),      # gövde
        _place(geo.box(0.11, 0.08, 0.11), (0.0, 1.09, 0.0), PART_SKIN),       # boyun
        _place(geo.sphere(0.105, 10, 7), (0.0, 1.22, 0.01), PART_SKIN),       # baş
    ]
    for side in (-1.0, 1.0):
        # kol omuzdan aşağı sarkar; pivot (±0.25, 1.0, 0) shader'da kullanılır
        pieces.append(_place(geo.box(0.1, 0.5, 0.11), (side * 0.25, 0.77, 0.03), PART_ARM, side))
    verts, idx, base = [], [], 0
    for v, i in pieces:
        verts.append(v)
        idx.append(i + base)
        base += len(v)
    return np.vstack(verts).astype("f4"), np.concatenate(idx).astype("u4")


def seat_positions() -> list[tuple[float, float, float, float]]:
    """(x, y, z, yön) — yan tribünler ve iki uç tribün, her basamakta bir sıra koltuk."""
    seats = []
    hw = layout.HALF_WIDTH
    length = layout.COURT_LENGTH + 8
    n_side = int(length / SEAT_SPACING)
    for side in (-1, 1):
        yaw = -side * math.pi / 2           # sahaya (x=0) bak
        for tier in range(SIDE_TIERS):
            x = side * (hw + SIDE_OFFSET + tier * TIER_DEPTH + TIER_DEPTH * 0.62)
            y = tier_height(tier)
            for i in range(n_side):
                z = layout.MIDCOURT_Z - length / 2 + (i + 0.5) * SEAT_SPACING
                seats.append((x, y, z, yaw))
    width = 2 * hw + 16
    n_end = int(width / SEAT_SPACING)
    for end in (-1, 1):
        baseline = layout.BASELINE_Z if end < 0 else layout.FAR_BASELINE_Z
        yaw = 0.0 if end < 0 else math.pi
        for tier in range(END_TIERS):
            z = baseline + end * (END_OFFSET + tier * TIER_DEPTH + TIER_DEPTH * 0.62)
            y = tier_height(tier)
            for i in range(n_end):
                x = -width / 2 + (i + 0.5) * SEAT_SPACING
                seats.append((x, y, z, yaw))
    return seats


def crowd_instances(seed: int = 7) -> np.ndarray:
    """Instance tablosu (N x 11, float32): x y z yön | forma rgb | ten faz ölçek coşku."""
    rng = random.Random(seed)
    rows = []
    for x, y, z, yaw in seat_positions():
        if rng.random() < EMPTY_SEAT_RATE:
            continue
        # aynı takım taraftarları bloklar halinde otursun: konuma bağlı renk eğilimi
        if rng.random() < 0.45:
            shirt = SHIRT_PALETTE[int((x + 40) / 6 + (z + 40) / 9) % 3]
        else:
            shirt = rng.choice(SHIRT_PALETTE)
        shirt = tuple(min(1.0, max(0.0, c * rng.uniform(0.8, 1.1))) for c in shirt)
        rows.append((
            x + rng.uniform(-0.06, 0.06), y, z + rng.uniform(-0.05, 0.05), yaw + rng.uniform(-0.25, 0.25),
            *shirt,
            rng.random(),                       # ten tonu
            rng.uniform(0.0, 2 * math.pi),      # sallanma fazı
            rng.uniform(0.92, 1.08),            # boy
            rng.random() ** 0.6,                # coşku (sayıda ne kadar tepki verir)
        ))
    return np.array(rows, dtype="f4")
