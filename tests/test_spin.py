"""Topun dönüşü: backspin yönü, zeminde sürtünme ve yuvarlanma, yönelim matrisi."""
import random

import numpy as np
import pytest

from src.game import layout
from src.game.round import GameRound
from src.physics.ball_physics import BACKSPIN_RATE, BallBody, PhysicsWorld, backspin, rotation_from_vector


def test_ball_has_no_spin_by_default():
    ball = BallBody([0, 2, 5], [0, 0, -3])
    assert np.allclose(ball.angular_velocity, 0)
    assert np.allclose(ball.orientation, np.eye(3))


@pytest.mark.parametrize("direction", [(0, -1), (1, 0), (-0.6, 0.8)])
def test_backspin_turns_top_of_ball_back_toward_shooter(direction):
    v = np.array([direction[0] * 6.0, 5.0, direction[1] * 6.0])
    w = backspin(v)
    assert np.linalg.norm(w) == pytest.approx(BACKSPIN_RATE)
    top_velocity = np.cross(w, [0, layout.BALL_RADIUS, 0])     # dönüşten gelen hız, topun tepesinde
    horizontal = np.array([v[0], 0, v[2]])
    assert top_velocity @ horizontal < 0                       # tepe noktası uçuşun tersine gider


def test_rotation_from_vector_is_rodrigues():
    r = rotation_from_vector([0, 0.7, 0])
    c, s = np.cos(0.7), np.sin(0.7)
    assert np.allclose(r, [[c, 0, s], [0, 1, 0], [-s, 0, c]])


def _run(ball, seconds):
    world = PhysicsWorld()
    for _ in range(int(seconds * 120)):
        world.step(ball, 1 / 120)
    return ball


def test_backspin_checks_ball_back_after_floor_bounce():
    v = [0.0, -3.0, -2.0]
    plain = BallBody([0, 1.0, 6.0], v)
    spun = BallBody([0, 1.0, 6.0], v, angular_velocity=backspin(v, 30.0))
    world = PhysicsWorld()
    for ball in (plain, spun):
        while not ball.touched_floor:
            world.step(ball, 1 / 240)
    # aynı sekme, ama backspin'li top yatay hızının çoğunu kaybeder (fren)
    assert abs(spun.velocity[2]) < abs(plain.velocity[2]) * 0.6


def test_rolling_ball_rolls_without_slipping():
    ball = _run(BallBody([0, layout.BALL_RADIUS, 6.0], [1.5, 0.0, 0.0]), 0.3)
    assert not ball.resting
    assert np.linalg.norm(ball.contact_slip) < 1e-3          # temas noktası kaymıyor
    assert np.linalg.norm(ball.angular_velocity) == pytest.approx(
        np.linalg.norm(ball.velocity) / layout.BALL_RADIUS, rel=1e-3)


def test_orientation_stays_a_rotation_and_actually_turns():
    ball = _run(BallBody([0, 2.5, 6.0], [0, 4.0, -3.0], angular_velocity=backspin([0, 4, -3])), 2.0)
    r = ball.orientation
    assert np.allclose(r @ r.T, np.eye(3), atol=1e-9)
    assert np.linalg.det(r) == pytest.approx(1.0)
    assert not np.allclose(r, np.eye(3))


def test_released_shot_starts_with_backspin_and_hand_orientation():
    r = GameRound("corner_right", countdown=0, rng=random.Random(1))
    r.press()
    held = r.held_orientation()
    fb = r.release()
    assert np.linalg.norm(fb.body.angular_velocity) == pytest.approx(BACKSPIN_RATE)
    assert np.allclose(fb.body.orientation, held)
    assert r.last_release_time == pytest.approx(r.time)
