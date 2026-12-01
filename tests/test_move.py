import unittest

from cube_idm.move import coalesce_moves, normalize_move, parse_move


class MoveTests(unittest.TestCase):
    def test_normalizes_common_notation(self):
        self.assertEqual(normalize_move("r"), "Rw")
        self.assertEqual(normalize_move("R\u2019"), "R'")
        self.assertEqual(normalize_move("R2'"), "R2")
        self.assertEqual(normalize_move(" m'"), "M'")
        self.assertIsNone(normalize_move("hello"))

    def test_parses_face_wide_slice_rotation(self):
        self.assertEqual(parse_move("R").type, "face")
        self.assertEqual(parse_move("R").axis, "x")
        self.assertEqual(parse_move("Rw").layers, (0, 1))
        self.assertEqual(parse_move("M").type, "slice")
        self.assertEqual(parse_move("y'").type, "rotation")

    def test_coalesces_adjacent_quarter_turns(self):
        moves = [
            {"t": 1.0, "move": "R", "serial": 1},
            {"t": 1.05, "move": "R", "serial": 2},
            {"t": 2.0, "move": "R", "serial": 3},
        ]
        result = coalesce_moves(moves, max_gap=0.1)
        self.assertEqual([move["move"] for move in result], ["R2", "R"])
        self.assertAlmostEqual(result[0]["t"], 1.025)

    def test_coalesces_wide_turns_without_losing_modifier(self):
        result = coalesce_moves(
            [{"t": 0, "move": "Rw"}, {"t": 0.05, "move": "Rw"}],
            max_gap=0.1,
        )
        self.assertEqual(result[0]["move"], "Rw2")


if __name__ == "__main__":
    unittest.main()

