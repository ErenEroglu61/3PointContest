"""Yerel iki oyunculu maç: oyuncular aynı klavyede sırayla atar.

- Her oyuncu 70 saniyelik bir tur atar (kendi all-money rack'ini seçer).
- Skorlar eşitse 30 saniyelik tiebreaker turu oynanır; eşitlik bozulana kadar tekrarlanır.
  Tiebreaker'da yalnızca o turun skorları karşılaştırılır (ilk tur kurallarındaki gibi).
- Rövanşta atış sırası değişir.
"""
from dataclasses import dataclass, field

from src.contest.timer import FIRST_ROUND_TIEBREAKER_SECONDS, ROUND_SECONDS
from src.contest.tournament import Player


@dataclass(frozen=True)
class VersusTurn:
    player: Player
    index: int           # 0 = asıl tur, 1.. = tiebreaker sırası
    duration: float

    @property
    def tiebreaker(self) -> bool:
        return self.index > 0


@dataclass
class VersusMatch:
    players: tuple[Player, Player]
    rounds: list[dict[Player, int]] = field(default_factory=lambda: [{}])

    def __post_init__(self):
        if len(self.players) != 2 or self.players[0] == self.players[1]:
            raise ValueError("ikili maç için iki farklı oyuncu gerekli")
        self.players = tuple(self.players)

    # ------------------------------------------------------------------
    @property
    def round_index(self) -> int:
        return len(self.rounds) - 1

    @property
    def current_scores(self) -> dict[Player, int]:
        return self.rounds[-1]

    @property
    def finished(self) -> bool:
        scores = self.current_scores
        return len(scores) == 2 and scores[self.players[0]] != scores[self.players[1]]

    @property
    def current_turn(self) -> VersusTurn | None:
        if self.finished:
            return None
        scores = self.current_scores
        player = next(p for p in self.players if p not in scores)
        duration = ROUND_SECONDS if self.round_index == 0 else FIRST_ROUND_TIEBREAKER_SECONDS
        return VersusTurn(player, self.round_index, duration)

    @property
    def opponent(self) -> Player | None:
        """Sıradaki oyuncunun rakibi."""
        turn = self.current_turn
        if turn is None:
            return None
        return self.players[1] if turn.player == self.players[0] else self.players[0]

    def target(self) -> int | None:
        """Sırası gelen oyuncunun geçmesi gereken skor (rakip bu turda attıysa)."""
        opp = self.opponent
        return None if opp is None else self.current_scores.get(opp)

    def submit_score(self, score: int) -> None:
        turn = self.current_turn
        if turn is None:
            raise RuntimeError("maç bitti")
        if score < 0:
            raise ValueError("skor negatif olamaz")
        self.current_scores[turn.player] = score
        scores = self.current_scores
        if len(scores) == 2 and scores[self.players[0]] == scores[self.players[1]]:
            self.rounds.append({})          # eşitlik: tiebreaker turu

    @property
    def winner(self) -> Player | None:
        if not self.finished:
            return None
        scores = self.current_scores
        return max(self.players, key=lambda p: scores[p])

    def rematch(self) -> "VersusMatch":
        """Aynı oyuncularla, atış sırası ters çevrilmiş yeni maç."""
        return VersusMatch((self.players[1], self.players[0]))
