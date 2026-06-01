from __future__ import annotations

import pytest

from prompt_arena.voting.elo import EloPool, expected_score, update_pair


class TestExpectedScore:
    def test_equal_ratings_give_half(self) -> None:
        assert expected_score(1500, 1500) == pytest.approx(0.5)

    def test_higher_rated_player_favoured(self) -> None:
        assert expected_score(1700, 1500) > 0.5

    def test_lower_rated_player_disfavoured(self) -> None:
        assert expected_score(1300, 1500) < 0.5

    def test_400_point_gap_gives_about_91pct(self) -> None:
        # canonical Elo: 400-pt gap ≈ 10:1 odds
        assert expected_score(1900, 1500) == pytest.approx(10 / 11, abs=1e-6)

    def test_symmetry(self) -> None:
        for ra, rb in [(1500, 1500), (1600, 1400), (1234, 1789), (2400, 800)]:
            assert expected_score(ra, rb) + expected_score(rb, ra) == pytest.approx(1.0)


class TestUpdatePair:
    @pytest.mark.parametrize("ra,rb,score_a", [
        (1500, 1500, 1.0),
        (1500, 1500, 0.0),
        (1600, 1400, 1.0),
        (1600, 1400, 0.0),
        (1500, 1500, 0.5),
        (1234, 1789, 0.5),
        (2400, 800, 1.0),
    ])
    def test_constant_sum(self, ra: float, rb: float, score_a: float) -> None:
        new_a, new_b = update_pair(ra, rb, score_a)
        assert (new_a + new_b) == pytest.approx(ra + rb, abs=1e-9)

    def test_winner_gains_loser_loses_equal_magnitude(self) -> None:
        new_a, new_b = update_pair(1500, 1500, 1.0)
        gain = new_a - 1500
        loss = 1500 - new_b
        assert gain == pytest.approx(loss)
        assert gain > 0

    def test_invalid_score_rejected(self) -> None:
        with pytest.raises(ValueError):
            update_pair(1500, 1500, 1.5)
        with pytest.raises(ValueError):
            update_pair(1500, 1500, -0.1)

    def test_fixed_point_when_equal_ratings_and_draw(self) -> None:
        new_a, new_b = update_pair(1500, 1500, 0.5)
        assert new_a == pytest.approx(1500)
        assert new_b == pytest.approx(1500)

    def test_upset_costs_more_than_expected_win(self) -> None:
        upset_delta, _ = update_pair(1300, 1700, 1.0)
        expected_delta, _ = update_pair(1700, 1300, 1.0)
        assert (upset_delta - 1300) > (expected_delta - 1700)


class TestEloPool:
    def test_starting_rating_is_1500(self) -> None:
        pool = EloPool()
        pool.ensure("a")
        assert pool.ratings["a"] == 1500.0

    def test_pool_total_is_invariant(self) -> None:
        pool = EloPool()
        for pid in ["a", "b", "c", "d", "e"]:
            pool.ensure(pid)
        before = pool.total()
        pool.record("a", "b")
        pool.record("c", "d")
        pool.record("e", "a")
        pool.record("b", "c")
        assert pool.total() == pytest.approx(before, abs=1e-6)

    def test_leaderboard_sorted_descending(self) -> None:
        pool = EloPool()
        for pid in ["a", "b", "c"]:
            pool.ensure(pid)
        pool.record("a", "b")
        pool.record("a", "c")
        board = pool.leaderboard()
        ratings = [r for _, r in board]
        assert ratings == sorted(ratings, reverse=True)
        assert board[0][0] == "a"

    def test_cannot_record_self_match(self) -> None:
        pool = EloPool()
        with pytest.raises(ValueError):
            pool.record("a", "a")

    def test_converges_when_outcome_matches_rating(self) -> None:
        pool = EloPool(k=32)
        pool.ratings = {"a": 1600.0, "b": 1400.0}
        wins_a = 0
        for i in range(1000):
            if (i * 76) % 100 < 76:
                pool.record("a", "b")
                wins_a += 1
            else:
                pool.record("b", "a")
        assert abs(pool.ratings["a"] - 1600) < 50
        assert abs(pool.ratings["b"] - 1400) < 50
        assert pool.total() == pytest.approx(3000.0, abs=1e-6)
