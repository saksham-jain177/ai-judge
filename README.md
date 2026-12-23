# AI Judge — Rock-Paper-Scissors-Plus

An LLM-as-a-judge game referee in a single Python file. You type a move in plain
language (or an emoji), and Gemini adjudicates it against a fixed rule set
returned as strict JSON: was the move valid, what did the bot play, who won, and
did anyone use the one-time bomb.

The game logic lives in `prompts/system.txt`, not in Python. `judge.py` sends that
prompt as the system instruction, injects the per-round state and your text as the
user prompt, prints the result, and carries the bomb flags forward from the
model's own output.

## How the judge works

- **Rules are the prompt.** `prompts/system.txt` (51 lines) defines the valid
  moves (`rock`, `paper`, `scissors`, `bomb`), win logic, the once-per-player
  bomb constraint, the allowed emoji mapping (`🪨`, `📄`, `✂️`, `💣`), the bot's
  move selection and the output schema. No spelling correction is allowed.
- **Precedence order** for each input: constraint violation (bomb reuse →
  `INVALID`) → ambiguity (multiple or conflicting moves → `UNCLEAR`) → no
  recognizable move (`INVALID`) → singular valid move (`VALID`).
- **Strict JSON output.** The model must reply with one object containing
  `intent`, `validity`, `explanation`, `user_move`, `bot_move`, `winner`,
  `user_bomb_used`, `bot_bomb_used`, `next_action`. `judge.py` strips a
  surrounding code fence if present (`strip_code_fence`), parses the JSON and
  checks every required key (`parse_response`), then prints the user move, bot
  move, validity, winner and `next_action`.
- **State is fed back in.** `prompts/instruction.txt` is a template with
  `{{round}}`, `{{user_bomb_used}}`, `{{bot_bomb_used}}` and `{{user_input}}`.
  After a round `judge.py` increments the round counter and copies
  `user_bomb_used` / `bot_bomb_used` from the model's JSON into the state — it
  never decides bomb usage itself. A game ends when the model's `next_action`
  starts with `GAME_OVER` or `FINAL_RESULT`.
- **Model.** `gemini-3-flash-preview`, hardcoded as `model_id` at the top of
  `judge.py` (line 8).

## Example transcript

TODO(before publishing): replace this placeholder with a real terminal run
(`python judge.py`, a few moves including one `bomb`, ending with `exit`). Do not
publish a hand-written transcript; the block below documents the expected shape
only and is **not** a recording of an actual run.

```text
$ python judge.py
[Round 1] Move: rock            # ← TODO: paste real input/output
...
```

One response object, for reference, looks like this (expected shape, not a real
run):

```json
{
  "intent": "play rock",
  "validity": "VALID",
  "explanation": "Level 4: singular valid move.",
  "user_move": "rock",
  "bot_move": "scissors",
  "winner": "USER",
  "user_bomb_used": false,
  "bot_bomb_used": false,
  "next_action": "CONTINUE"
}
```

Only five fields are printed; the rest drive the loop. `judge.py` displays
`User Move`, `Bot Move`, `Validity`, `Winner` and `Next` each round.

## Setup and run

Requirements: Python 3.10+ and a Gemini API key.

```bash
pip install -r requirements.txt
```

Create a `.env` file in the repository root (see `.env.example`):

```bash
GOOGLE_API_KEY=your_gemini_api_key_here
```

Start the game:

```bash
python judge.py
```

Type a move at each `[Round N] Move:` prompt, or `exit` to quit. If
`GOOGLE_API_KEY` is missing the program exits with
`Error: GOOGLE_API_KEY missing.`

## Tests

The parsing and prompt-building helpers are covered by deterministic unit tests
that make no API calls (standard library `unittest`, 9 tests):

```bash
python -m unittest
```

`test_judge.py` checks plain JSON, fenced JSON, boolean preservation, missing
keys, non-JSON and non-object replies, and prompt substitution. There is no
end-to-end test of a live Gemini call.

## Limitations

- No retry or repair when the model returns something that is not valid JSON or
  is missing a key: `parse_response` raises and the script stops.
- `model_id` is a preview model string hardcoded in `judge.py`; change it there
  if the model is retired.
- State lives only in memory for one session; nothing is saved between runs.
- The bot's move and bomb decision come entirely from the model, so two runs on
  the same inputs are not guaranteed to choose the same bot move.
