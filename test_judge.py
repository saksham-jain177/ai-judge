"""Deterministic tests for the JSON parsing in judge.py (no API calls).

Run from the repository root:  python -m unittest
"""

import json
import unittest

from judge import build_prompt, parse_response, strip_code_fence

SAMPLE = {
    "intent": "play rock",
    "validity": "VALID",
    "explanation": "Level 4: singular valid move.",
    "user_move": "rock",
    "bot_move": "scissors",
    "winner": "USER",
    "user_bomb_used": False,
    "bot_bomb_used": False,
    "next_action": "CONTINUE",
}


class ParseResponseTests(unittest.TestCase):
    def test_plain_json(self):
        self.assertEqual(parse_response(json.dumps(SAMPLE)), SAMPLE)

    def test_json_in_code_fence(self):
        raw = "```json\n" + json.dumps(SAMPLE, indent=2) + "\n```"
        self.assertEqual(parse_response(raw), SAMPLE)

    def test_json_in_bare_code_fence(self):
        raw = "```\n" + json.dumps(SAMPLE) + "\n```"
        self.assertEqual(parse_response(raw), SAMPLE)

    def test_boolean_values_are_preserved(self):
        # judge.py stores these straight into state, so they must stay booleans.
        sample = dict(SAMPLE, user_bomb_used=True, bot_bomb_used=False)
        data = parse_response(json.dumps(sample))
        self.assertIs(data["user_bomb_used"], True)
        self.assertIs(data["bot_bomb_used"], False)

    def test_non_json_raises(self):
        with self.assertRaises(json.JSONDecodeError):
            parse_response("The user played rock, bot played paper.")

    def test_missing_key_raises(self):
        sample = dict(SAMPLE)
        del sample["next_action"]
        with self.assertRaises(ValueError) as ctx:
            parse_response(json.dumps(sample))
        self.assertIn("next_action", str(ctx.exception))

    def test_non_object_json_raises(self):
        with self.assertRaises(ValueError):
            parse_response("[]")

    def test_strip_code_fence_leaves_plain_text_alone(self):
        self.assertEqual(strip_code_fence('  {"a": 1}  '), '{"a": 1}')


class BuildPromptTests(unittest.TestCase):
    def test_substitutes_state_and_input(self):
        prompt = build_prompt({"round": 3, "user_bomb": True, "bot_bomb": False}, "bomb")
        self.assertIn("- Round: 3", prompt)
        self.assertIn("- User Bomb: true", prompt)
        self.assertIn("- Bot Bomb: false", prompt)
        self.assertIn('"bomb"', prompt)
        self.assertNotIn("{{", prompt)


if __name__ == "__main__":
    unittest.main()
