import pytest

from src.contest.timer import FIRST_ROUND_TIEBREAKER_SECONDS, ROUND_SECONDS
from src.contest.tournament import Player
from src.contest.versus import VersusMatch

A = Player("EMRE", human=True)
B = Player("EREN", human=True)


def test_players_alternate_and_higher_score_wins():
    m = VersusMatch((A, B))
    turn = m.current_turn
    assert turn.player == A and turn.duration == ROUND_SECONDS and not turn.tiebreaker
    assert m.target() is None
    m.submit_score(18)
    assert m.current_turn.player == B
    assert m.opponent == A
    assert m.target() == 18
    m.submit_score(21)
    assert m.finished
    assert m.winner == B
    assert m.current_turn is None


def test_tie_goes_to_30_second_tiebreakers_until_broken():
    m = VersusMatch((A, B))
    m.submit_score(15)
    m.submit_score(15)
    assert not m.finished
    turn = m.current_turn
    assert turn.tiebreaker and turn.index == 1 and turn.duration == FIRST_ROUND_TIEBREAKER_SECONDS
    assert turn.player == A
    m.submit_score(7)
    m.submit_score(7)                  # yine eşit: ikinci tiebreaker
    assert m.current_turn.index == 2
    m.submit_score(9)
    m.submit_score(4)
    assert m.winner == A
    # yalnızca son turun skorları belirleyici; önceki turlar kayıtlı kalır
    assert m.rounds == [{A: 15, B: 15}, {A: 7, B: 7}, {A: 9, B: 4}]


def test_rematch_swaps_shooting_order():
    m = VersusMatch((A, B))
    m.submit_score(10)
    m.submit_score(12)
    r = m.rematch()
    assert r.current_turn.player == B
    assert not r.finished and r.rounds == [{}]


def test_invalid_use_raises():
    with pytest.raises(ValueError):
        VersusMatch((A, A))
    m = VersusMatch((A, B))
    with pytest.raises(ValueError):
        m.submit_score(-1)
    m.submit_score(3)
    m.submit_score(5)
    with pytest.raises(RuntimeError):
        m.submit_score(1)
