"""Oyuncu modeli (IK, pozlar), seyirci instance verisi ve SSAO örnekleri: GPU gerektirmez."""
import math
import random

import numpy as np
import pytest

from src.game import layout
from src.game.round import GameRound
from src.graphics import crowd
from src.graphics import player_model as pm
from src.graphics.renderer import ssao_kernel, ssao_noise


# --- IK -------------------------------------------------------------------
def test_two_bone_ik_reaches_target_and_keeps_bone_lengths():
    root = np.array([0.0, 1.5, 0.0])
    target = np.array([0.2, 1.1, 0.35])
    joint, end = pm.solve_two_bone(root, target, 0.32, 0.29, pole=(0, -1, -1))
    assert np.allclose(end, target, atol=1e-6)
    assert np.linalg.norm(joint - root) == pytest.approx(0.32)
    assert np.linalg.norm(end - joint) == pytest.approx(0.29)


def test_two_bone_ik_straightens_when_out_of_reach():
    root = np.zeros(3)
    joint, end = pm.solve_two_bone(root, [0, 5, 0], 0.3, 0.3, pole=(0, 0, 1))
    assert end[1] == pytest.approx(0.6, abs=1e-3)
    assert abs(joint[2]) < 0.02                     # dirsek neredeyse düz


def test_two_bone_ik_bends_toward_pole():
    joint, _ = pm.solve_two_bone([0, 1, 0], [0, 0.2, 0.0], 0.47, 0.45, pole=(0, 0, 1))
    assert joint[2] > 0.1                           # diz öne bükülür


# --- pozlar ----------------------------------------------------------------
def state(**kw):
    return pm.PlayerState((0.0, 7.6), (0.0, -1.0), **kw)


@pytest.mark.parametrize("lift", [0.0, 0.3, 0.6, 0.85, 1.0])
def test_hands_hold_the_ball_through_the_shot(lift):
    sk = pm.build_skeleton(state(holding=True, charging=lift > 0, lift=lift))
    y, forward = pm.held_ball_offset(lift)
    assert np.allclose(sk.ball, [0.0, y, forward])
    for hand in sk.hands:
        assert np.linalg.norm(hand - sk.ball) < layout.BALL_RADIUS + 0.06


@pytest.mark.parametrize("kw", [dict(), dict(holding=True), dict(holding=True, charging=True, lift=0.5),
                                dict(since_release=0.2), dict(walk_progress=0.5, walk_direction=(1.0, 0.0))])
def test_bones_keep_their_lengths_in_every_pose(kw):
    sk = pm.build_skeleton(state(**kw))
    for i in range(2):
        assert np.linalg.norm(sk.elbows[i] - sk.shoulders[i]) == pytest.approx(pm.UPPER_ARM, abs=1e-6)
        assert np.linalg.norm(sk.wrists[i] - sk.elbows[i]) == pytest.approx(pm.FOREARM, abs=1e-6)
        assert np.linalg.norm(sk.knees[i] - sk.hips[i]) == pytest.approx(pm.THIGH, abs=1e-6)
        assert np.linalg.norm(sk.ankles[i] - sk.knees[i]) == pytest.approx(pm.SHIN, abs=1e-6)


def test_feet_planted_when_standing_and_airborne_after_release():
    standing = pm.build_skeleton(state(holding=True))
    assert all(a[1] == pytest.approx(pm.ANKLE_HEIGHT) for a in standing.ankles)
    jumping = pm.build_skeleton(state(since_release=0.25))
    assert all(a[1] > pm.ANKLE_HEIGHT + 0.15 for a in jumping.ankles)
    assert jumping.pelvis[1] > standing.pelvis[1]


def test_shot_rhythm_dips_then_rises():
    assert pm.shot_crouch(0.5) > pm.shot_crouch(0.0) > pm.shot_crouch(0.95)


def test_player_is_about_two_metres_tall():
    sk = pm.build_skeleton(state())
    assert 1.9 < sk.head[1] + pm.HEAD_RADIUS < 2.05


def test_walking_body_turns_toward_walk_direction():
    mid = pm.build_skeleton(state(walk_progress=0.5, walk_direction=(1.0, 0.0)))
    # potaya bakış -z (açı pi); hareket +x (açı pi/2): yerel dönüş -pi/2
    assert mid.yaw == pytest.approx(-math.pi / 2)
    assert pm.build_skeleton(state(walk_progress=0.0, walk_direction=(1.0, 0.0))).yaw == pytest.approx(0)


def test_body_parts_reference_known_meshes_and_are_finite():
    parts = pm.body_parts(state(holding=True, charging=True, lift=0.7, jersey=(0.1, 0.3, 0.9)))
    assert len(parts) > 30
    for key, model, color in parts:
        assert key == "sphere" or key in pm.LIMB_RADII
        assert model.shape == (4, 4) and np.isfinite(model).all()
        assert len(color) == 3


def test_round_exposes_walk_state():
    r = GameRound("corner_right", countdown=0, rng=random.Random(0))
    assert r.move_progress() is None and r.move_direction() is None
    while not r.moving:
        r.press()
        r.release()
        r.update(0.7)
    d = r.move_direction()
    assert math.hypot(*d) == pytest.approx(1.0)
    assert 0.0 <= r.move_progress() <= 1.0


# --- seyirciler ---------------------------------------------------------------
def test_crowd_has_thousands_of_spectators_on_the_stands():
    inst = crowd.crowd_instances()
    assert inst.shape[1] == 11 and len(inst) > 1500
    heights = {round(crowd.tier_height(t), 4) for t in range(crowd.SIDE_TIERS)}
    assert {round(float(y), 4) for y in inst[:, 1]} <= heights      # herkes bir basamağın üstünde
    off_court = (np.abs(inst[:, 0]) > layout.HALF_WIDTH + crowd.SIDE_OFFSET - 0.1) | \
                (inst[:, 2] < layout.BASELINE_Z - crowd.END_OFFSET + 0.1) | \
                (inst[:, 2] > layout.FAR_BASELINE_Z + crowd.END_OFFSET - 0.1)
    assert off_court.all()
    assert ((inst[:, 4:7] >= 0) & (inst[:, 4:7] <= 1)).all()


def test_crowd_is_deterministic_per_seed():
    assert np.array_equal(crowd.crowd_instances(3), crowd.crowd_instances(3))


def test_person_mesh_parts():
    verts, idx = crowd.person_mesh()
    assert idx.max() < len(verts)
    parts = set(np.unique(verts[:, 6]))
    assert parts == {crowd.PART_SHIRT, crowd.PART_SKIN, crowd.PART_PANTS, crowd.PART_ARM}
    arms = verts[verts[:, 6] == crowd.PART_ARM]
    assert set(np.unique(arms[:, 7])) == {-1.0, 1.0}


# --- SSAO -----------------------------------------------------------------
def test_ssao_kernel_is_in_unit_hemisphere():
    k = ssao_kernel()
    assert k.shape == (16, 3)
    assert (k[:, 2] > 0).all()
    assert (np.linalg.norm(k, axis=1) <= 1.0 + 1e-6).all()


def test_ssao_noise_vectors_are_unit_length():
    n = ssao_noise()
    assert n.shape == (16, 2)
    assert np.allclose(np.linalg.norm(n, axis=1), 1.0, atol=1e-6)
