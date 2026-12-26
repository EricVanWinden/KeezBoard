from __future__ import annotations

import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from keezboard import engine
from keezboard.engine import (
    GameError,
    add_player,
    legal_actions,
    new_room,
    play_action,
    player_for_name,
)
from keezboard.storage import StateStore


def build_state(player_count: int) -> engine.GameState:
    state = new_room("Player 1")
    for number in range(2, player_count + 1):
        add_player(state, f"Player {number}")
    state.status = "playing"
    state.current_seat = 0
    state.players.sort(key=lambda player: player.seat)
    return state


def make_card(card_id: str, rank: str) -> dict[str, str]:
    return {"id": card_id, "rank": rank, "suit": "hearts"}


class GameEngineTests(unittest.TestCase):
    def test_add_and_remove_ai_players_preserves_human_seat_order(self) -> None:
        state = new_room("Eric")
        human = add_player(state, "Jamie")
        first_ai = engine.add_ai_player(state)
        second_ai = engine.add_ai_player(state)

        self.assertEqual([first_ai.name, second_ai.name], ["AI1", "AI2"])
        self.assertTrue(first_ai.is_ai)
        self.assertFalse(human.is_ai)

        engine.remove_ai_player(state, first_ai.id)
        self.assertEqual(
            [(player.name, player.seat) for player in state.players],
            [("Eric", 0), ("Jamie", 1), ("AI2", 2)],
        )

    def test_ai_seats_are_lobby_only_and_hands_remain_private(self) -> None:
        state = new_room("Eric")
        ai = engine.add_ai_player(state)
        add_player(state, "Jamie")
        ai.hand = [make_card("ai-private", "A")]

        state.status = "playing"
        with self.assertRaisesRegex(GameError, "started"):
            engine.add_ai_player(state)
        with self.assertRaisesRegex(GameError, "started"):
            engine.remove_ai_player(state, ai.id)

        human = next(player for player in state.players if not player.is_ai)
        view = engine.public_state(state, human, set(), False)
        ai_row = next(player for player in view["players"] if player["id"] == ai.id)
        self.assertTrue(ai_row["is_ai"])
        self.assertNotIn("hand", ai_row)
        self.assertNotIn("ai-private", str(view))

    def test_display_names_are_unique_and_can_reconnect_by_name(self) -> None:
        state = new_room("Eric")
        with self.assertRaisesRegex(GameError, "already in use"):
            add_player(state, "ERIC")
        player = add_player(state, "Jamie")
        self.assertIs(player_for_name(state, "jamie"), player)
        self.assertIsNone(player_for_name(state, "Unknown"))

    def test_notice_history_uses_configured_limit_and_public_state_includes_it(self) -> None:
        state = new_room("Player 1", notice_limit=2)
        for number in range(2, 5):
            engine.add_player(state, f"Player {number}")
        state.status = "playing"
        state.notices = ["first", "second"]
        engine._add_notice(state, "third")

        self.assertEqual(
            state.notices,
            [
                {"en": "second", "nl": "second"},
                {"en": "third", "nl": "third"},
            ],
        )
        self.assertEqual(
            engine.public_state(state, state.players[0], set(), host=True)["notices"],
            [
                {"en": "second", "nl": "second"},
                {"en": "third", "nl": "third"},
            ],
        )

        state.notice_limit = 1000
        state.notices.clear()
        for index in range(1001):
            engine._add_notice(state, str(index))
        self.assertEqual(len(state.notices), 1000)
        self.assertEqual(state.notices[0], {"en": "1", "nl": "1"})
        self.assertEqual(state.notices[-1], {"en": "1000", "nl": "1000"})

    def test_bilingual_notices_and_legacy_persistence_are_normalized(self) -> None:
        state = new_room("Eric")
        engine._add_notice(
            state,
            {"en": "Eric won the game.", "nl": "Eric heeft het spel gewonnen."},
        )

        view = engine.public_state(state, state.players[0], set(), host=True)
        self.assertEqual(
            view["notices"][-1],
            {"en": "Eric won the game.", "nl": "Eric heeft het spel gewonnen."},
        )

        legacy = engine.from_dict(
            {
                **engine.to_dict(state),
                "notices": ["Historical English notice"],
            }
        )
        self.assertEqual(
            legacy.notices,
            [{"en": "Historical English notice", "nl": "Historical English notice"}],
        )

    def test_start_requires_three_players_and_seven_succeeds(self) -> None:
        state = build_state(2)
        state.status = "lobby"
        with self.assertRaisesRegex(GameError, "between three and eight"):
            engine.start_game(state)

        add_player(state, "Player 3")
        draw_order = [
            make_card(f"card-{index}", "A" if index in (0, 5, 10) else "2")
            for index in range(39)
        ]
        with patch("keezboard.engine._new_deck", return_value=list(reversed(draw_order))):
            engine.start_game(state)
        self.assertEqual(state.status, "playing")
        self.assertEqual(state.deal_number, 1)
        self.assertEqual(state.hand_size, 5)

    def test_deals_five_four_four_and_rotates_the_first_seat(self) -> None:
        state = build_state(4)
        draw_order = []
        for index in range(52):
            rank = "A" if index in (0, 5, 10, 15) else "2"
            draw_order.append(make_card(f"card-{index}", rank))
        ordered_deck = list(reversed(draw_order))

        with patch(
            "keezboard.engine._new_deck",
            side_effect=lambda *args: ordered_deck.copy(),
        ):
            engine._deal_next(state)
            self.assertEqual([len(player.hand) for player in state.players], [5, 5, 5, 5])
            self.assertEqual((state.hand_size, state.first_seat), (5, 0))

            for player in state.players:
                player.hand.clear()
            engine._deal_next(state)
            self.assertEqual((state.hand_size, state.first_seat), (4, 1))

            for player in state.players:
                player.hand.clear()
            engine._deal_next(state)
            self.assertEqual((state.hand_size, state.first_seat), (4, 2))

            for player in state.players:
                player.hand.clear()
            engine._deal_next(state)
            self.assertEqual((state.hand_size, state.first_seat), (5, 3))

    def test_no_ace_or_king_hand_is_kept_only_if_player_has_a_pawn_on_track(self) -> None:
        draw_order = [
            make_card(f"card-{index}", "2" if index < 5 else "A")
            for index in range(15)
        ]
        ordered_deck = list(reversed(draw_order))

        with patch("keezboard.engine._new_deck", return_value=ordered_deck.copy()):
            state = build_state(3)
            player = state.players[0]
            player.pawns[0] = 0
            engine._deal_next(state)
            self.assertEqual(len(player.hand), 5)
            self.assertFalse(any("no Ace or King" in notice["en"] for notice in state.notices))

        with patch("keezboard.engine._new_deck", return_value=ordered_deck.copy()):
            state = build_state(3)
            player = state.players[0]
            player.pawns[0] = engine._track_length(state)
            engine._deal_next(state)
            self.assertEqual(player.hand, [])
            self.assertEqual(len(state.discard_pile), 5)
            self.assertTrue(any("no Ace or King" in notice["en"] for notice in state.notices))

    def test_deck_has_one_thirteen_card_suit_set_per_player(self) -> None:
        for player_count in range(3, 9):
            with self.subTest(player_count=player_count):
                deck = engine._new_deck(1, player_count)
                self.assertEqual(len(deck), 13 * player_count)
                self.assertTrue(
                    all(
                        sum(card["rank"] == rank for card in deck) == player_count
                        for rank in engine.RANKS
                    )
                )
                expected_suits = Counter(
                    engine.SUITS[index % len(engine.SUITS)]
                    for index in range(player_count)
                )
                self.assertEqual(
                    Counter(card["suit"] for card in deck),
                    Counter({suit: count * 13 for suit, count in expected_suits.items()}),
                )

    def test_public_board_dimensions_cover_every_supported_player_count(self) -> None:
        expected_layouts = {
            3: "custom",
            4: "four 90-degree pieces",
            5: "custom",
            6: "four 90-degree and two 180-degree pieces",
            7: "custom",
            8: "four 90-degree and four 180-degree pieces",
        }
        expected_pieces = {
            3: ["custom"] * 3,
            4: ["90"] * 4,
            5: ["custom"] * 5,
            6: ["90", "90", "180", "90", "90", "180"],
            7: ["custom"] * 7,
            8: ["90", "180"] * 4,
        }
        for player_count, layout in expected_layouts.items():
            with self.subTest(player_count=player_count):
                state = build_state(player_count)
                view = engine.public_state(state, state.players[0], set(), False)
                self.assertEqual(view["track_length"], player_count * 16)
                self.assertEqual(view["layout"], layout)
                self.assertEqual(view["piece_types"], expected_pieces[player_count])
                self.assertTrue(all(len(player.pawns) == 4 for player in state.players))

    def test_odd_games_have_no_partners_and_even_seats_pair_oppositely(self) -> None:
        odd = build_state(3)
        even = build_state(6)
        odd_view = engine.public_state(odd, odd.players[0], set(), False)
        even_view = engine.public_state(even, even.players[1], set(), False)

        self.assertTrue(all(player["partner_id"] is None for player in odd_view["players"]))
        self.assertEqual(
            even_view["players"][1]["partner_id"],
            even.players[4].id,
        )

    def test_move_captures_an_unprotected_pawn_but_cannot_pass_a_protected_start(self) -> None:
        state = build_state(3)
        mover, _, opponent = state.players
        mover.pawns[0] = 5
        opponent.pawns[0] = (8 - opponent.seat * 16) % 48
        card = make_card("three", "3")
        mover.hand = [card]

        capture = next(action for action in legal_actions(state, mover) if action["card_id"] == "three")
        play_action(state, mover, capture)
        self.assertEqual(mover.pawns[0], 8)
        self.assertEqual(opponent.pawns[0], -1)
        self.assertTrue(
            any(
                "discarding Player 3's pawn 1" in notice["en"]
                for notice in state.notices
            )
        )

        state = build_state(3)
        mover = state.players[2]
        protected = state.players[0]
        state.current_seat = mover.seat
        mover.pawns[0] = 15
        protected.pawns[0] = 0
        mover.hand = [make_card("ace", "A")]
        actions = legal_actions(state, mover)
        self.assertFalse(
            any(
                action["type"] == "move"
                and action["moves"][0]["player_id"] == mover.id
                and action["moves"][0]["pawn"] == 0
                for action in actions
            )
        )

    def test_pawn_on_another_players_start_is_not_protected(self) -> None:
        state = build_state(4)
        mover = state.players[1]
        pawn_on_erics_start = state.players[3]
        mover.pawns[0] = 36
        pawn_on_erics_start.pawns[3] = 16
        state.current_seat = mover.seat
        mover.hand = [make_card("queen", "Q")]

        move = next(
            action
            for action in legal_actions(state, mover)
            if action["card_id"] == "queen"
        )
        play_action(state, mover, move)

        self.assertEqual(mover.pawns[0], 48)
        self.assertEqual(pawn_on_erics_start.pawns[3], -1)

    def test_setup_on_occupied_start_discards_the_occupying_pawn(self) -> None:
        state = build_state(3)
        player, opponent, _ = state.players
        opponent.pawns[0] = (-opponent.seat * 16) % engine._track_length(state)
        player.hand = [make_card("king", "K")]

        setup = next(
            action
            for action in legal_actions(state, player)
            if action["type"] == "setup"
        )
        play_action(state, player, setup)

        self.assertEqual(player.pawns[setup["moves"][0]["pawn"]], 0)
        self.assertEqual(opponent.pawns[0], -1)
        self.assertTrue(
            any(
                "discarding Player 2's pawn 1" in notice["en"]
                for notice in state.notices
            )
        )

    def test_split_seven_notice_identifies_captured_pawn(self) -> None:
        state = build_state(4)
        mover, opponent = state.players[:2]
        mover.pawns[0] = 5
        mover.pawns[1] = 10
        opponent.pawns[0] = 56
        mover.hand = [make_card("seven", "7")]

        split = next(
            action
            for action in legal_actions(state, mover)
            if action["type"] == "split"
            and action["moves"]
            == [
                {"player_id": mover.id, "pawn": 0, "steps": 3},
                {"player_id": mover.id, "pawn": 1, "steps": 4},
            ]
        )
        play_action(state, mover, split)

        self.assertEqual(opponent.pawns[0], -1)
        self.assertTrue(
            any("discarding Player 2's pawn 1" in notice["en"] for notice in state.notices)
        )

    def test_home_lane_blocks_overshoot_and_occupied_home_cells(self) -> None:
        state = build_state(3)
        player = state.players[0]
        player.pawns[0] = 47
        player.hand = [make_card("seven", "7")]
        actions = legal_actions(state, player)
        self.assertFalse(
            any(
                action["moves"][0]["pawn"] == 0
                and action["moves"][0]["steps"] == 7
                for action in actions
            )
        )

        player.pawns[0] = 46
        player.pawns[1] = 48
        player.hand = [make_card("two", "2")]
        self.assertFalse(
            any(
                action["moves"][0]["pawn"] == 0
                for action in legal_actions(state, player)
            )
        )

    def test_split_seven_forces_the_partner_after_the_last_own_pawn_enters_home(self) -> None:
        state = build_state(4)
        player = state.players[0]
        partner = state.players[2]
        player.pawns = [62, 65, 66, 67]
        partner.pawns[0] = 5
        partner.pawns[1:] = [65, 66, 67]
        player.hand = [make_card("seven", "7")]

        splits = [
            action
            for action in legal_actions(state, player)
            if action["type"] == "split"
            and action["moves"][0]["player_id"] == player.id
            and action["moves"][0]["pawn"] == 0
            and action["moves"][0]["steps"] == 2
        ]
        self.assertTrue(splits)
        self.assertTrue(all(action["moves"][1]["player_id"] == partner.id for action in splits))
        self.assertTrue(all(action["moves"][1]["steps"] == 5 for action in splits))

        partner.pawns = [64, 65, 66, 67]
        self.assertFalse(
            any(action["type"] == "split" for action in legal_actions(state, player))
        )

    def test_split_seven_can_move_a_partner_home_lane_pawn_with_one_pawn_on_track(self) -> None:
        state = build_state(4)
        player = state.players[0]
        partner = state.players[2]
        player.pawns = [64, 65, 66, 67]
        partner.pawns = [12, 66, 64, 67]
        player.hand = [make_card("seven", "7")]

        self.assertIn(
            {
                "card_id": "seven",
                "type": "split",
                "moves": [
                    {"player_id": partner.id, "pawn": 2, "steps": 1},
                    {"player_id": partner.id, "pawn": 0, "steps": 6},
                ],
            },
            legal_actions(state, player),
        )

    def test_split_seven_cannot_finish_the_team(self) -> None:
        state = build_state(4)
        player = state.players[0]
        partner = state.players[2]
        player.pawns = [62, 65, 66, 67]
        partner.pawns = [59, 65, 66, 67]
        player.hand = [make_card("seven", "7")]

        self.assertFalse(
            any(
                action["type"] == "split"
                and [move["steps"] for move in action["moves"]] == [2, 5]
                for action in legal_actions(state, player)
            )
        )

    def test_jack_can_swap_a_pawn_on_its_protected_start(self) -> None:
        state = build_state(3)
        player = state.players[0]
        opponent = state.players[1]
        player.pawns[0] = 0
        opponent.pawns[0] = 4
        player.hand = [make_card("jack", "J")]

        self.assertTrue(
            any(
                action["type"] == "swap"
                and action["moves"][0]["player_id"] == player.id
                and action["moves"][0]["pawn"] == 0
                for action in legal_actions(state, player)
            )
        )

    def test_jack_cannot_swap_with_a_pawn_on_a_protected_start(self) -> None:
        state = build_state(3)
        player = state.players[0]
        opponent = state.players[1]
        player.pawns[0] = 4
        opponent.pawns[0] = 0
        player.hand = [make_card("jack", "J")]

        self.assertFalse(
            any(
                action["type"] == "swap"
                and action["moves"][0]["target_player_id"] == opponent.id
                and action["moves"][0]["target_pawn"] == 0
                for action in legal_actions(state, player)
            )
        )

    def test_jack_can_swap_with_a_pawn_on_another_players_start(self) -> None:
        state = build_state(4)
        player = state.players[0]
        pawn_on_start = state.players[3]
        player.pawns[0] = 5
        pawn_on_start.pawns[3] = 16
        player.hand = [make_card("jack", "J")]

        self.assertTrue(
            any(
                action["type"] == "swap"
                and action["moves"][0]["target_player_id"] == pawn_on_start.id
                and action["moves"][0]["target_pawn"] == 3
                for action in legal_actions(state, player)
            )
        )

    def test_no_legal_move_discards_the_whole_hand_and_notifies(self) -> None:
        state = build_state(3)
        stuck, next_player, _ = state.players
        stuck.pawns = [0, 1, 2, 3]
        stuck.hand = [make_card("king", "K")]
        next_player.hand = [make_card("ace", "A")]

        engine._seek_turn(state, 2)

        self.assertEqual(stuck.hand, [])
        self.assertEqual(state.current_seat, next_player.seat)
        self.assertTrue(
            any(
                "no legal move" in notice["en"]
                and "(K)" in notice["en"]
                for notice in state.notices
            )
        )

    def test_final_pawn_home_ends_a_paired_game(self) -> None:
        state = build_state(4)
        player = state.players[0]
        partner = state.players[2]
        player.pawns = [63, 65, 66, 67]
        partner.pawns = [64, 65, 66, 67]
        player.hand = [make_card("ace", "A")]
        action = next(
            action
            for action in legal_actions(state, player)
            if action["moves"][0]["pawn"] == 0
        )

        play_action(state, player, action)

        self.assertEqual(state.status, "finished")
        self.assertEqual(set(state.winner_player_ids), {player.id, partner.id})

    def test_final_pawn_home_ends_an_odd_game(self) -> None:
        state = build_state(3)
        player = state.players[0]
        player.pawns = [47, 49, 50, 51]
        player.hand = [make_card("ace", "A")]
        action = next(
            action
            for action in legal_actions(state, player)
            if action["moves"][0]["pawn"] == 0
        )

        play_action(state, player, action)

        self.assertEqual(state.status, "finished")
        self.assertEqual(state.winner_player_ids, [player.id])

    def test_private_state_contains_only_viewers_hand(self) -> None:
        state = build_state(3)
        state.players[0].hand = [make_card("private-a", "A")]
        state.players[1].hand = [make_card("private-k", "K")]

        viewer_state = engine.public_state(state, state.players[0], set(), False)

        self.assertEqual(viewer_state["players"][0]["hand"][0]["id"], "private-a")
        self.assertNotIn("hand", viewer_state["players"][1])
        self.assertNotIn("private-k", str(viewer_state))

    def test_room_state_round_trips_through_sqlite(self) -> None:
        state = build_state(3)
        state.players[0].hand = [make_card("saved", "A")]
        with tempfile.TemporaryDirectory() as directory:
            store = StateStore(Path(directory) / "game.sqlite3")
            store.initialize()
            store.save(state)
            restored = store.load()

        self.assertIsNotNone(restored)
        self.assertEqual(restored.code, state.code)
        self.assertEqual(restored.players[0].hand, state.players[0].hand)
        self.assertEqual(restored.players[0].pawns, state.players[0].pawns)

    def test_stopped_room_state_is_deleted(self) -> None:
        state = build_state(3)
        with tempfile.TemporaryDirectory() as directory:
            store = StateStore(Path(directory) / "game.sqlite3")
            store.initialize()
            store.save(state)
            store.delete()
            restored = store.load()

        self.assertIsNone(restored)


if __name__ == "__main__":
    unittest.main()
