import os
import json
from google import genai
from dotenv import load_dotenv

load_dotenv()

model_id = "gemini-3-flash-preview"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SYSTEM_STR = open(os.path.join(BASE_DIR, "prompts", "system.txt"), "r", encoding="utf-8").read()
INSTR_TMPL = open(os.path.join(BASE_DIR, "prompts", "instruction.txt"), "r", encoding="utf-8").read()

# Fields the judge must return (see OUTPUT SCHEMA in prompts/system.txt).
REQUIRED_KEYS = (
    "intent",
    "validity",
    "explanation",
    "user_move",
    "bot_move",
    "winner",
    "user_bomb_used",
    "bot_bomb_used",
    "next_action",
)


def strip_code_fence(raw):
    """Remove a surrounding ``` / ```json fence if the model added one."""
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`").removeprefix("json").strip()
    return raw


def parse_response(raw):
    """Parse one judge reply into a dict and check every required field exists."""
    data = json.loads(strip_code_fence(raw))
    if not isinstance(data, dict):
        raise ValueError("Judge response is not a JSON object")
    missing = [key for key in REQUIRED_KEYS if key not in data]
    if missing:
        raise ValueError(f"Judge response missing keys: {', '.join(missing)}")
    return data


def build_prompt(state, user_input):
    return (INSTR_TMPL
            .replace("{{round}}", str(state["round"]))
            .replace("{{user_bomb_used}}", str(state["user_bomb"]).lower())
            .replace("{{bot_bomb_used}}", str(state["bot_bomb"]).lower())
            .replace("{{user_input}}", user_input))


def main():
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        exit("Error: GOOGLE_API_KEY missing.")

    client = genai.Client(api_key=api_key)
    state = {"round": 1, "user_bomb": False, "bot_bomb": False}

    while True:
        u_in = input(f"[Round {state['round']}] Move: ").strip()
        if u_in.lower() == "exit": break

        prompt = build_prompt(state, u_in)

        res = client.models.generate_content(
            model=model_id,
            contents=[SYSTEM_STR, prompt],
        )
        data = parse_response(res.text)

        print(
            f"\nUser Move: {data['user_move']}"
            f"\nBot Move: {data['bot_move']}"
            f"\nValidity: {data['validity']}"
            f"\nWinner: {data['winner']}"
            f"\nNext: {data['next_action']}\n"
        )

        if data["next_action"].startswith(("GAME_OVER", "FINAL_RESULT")):
            break

        # Bomb state is updated strictly from model output.
        state["round"] += 1
        state["user_bomb"] = data["user_bomb_used"]
        state["bot_bomb"] = data["bot_bomb_used"]


if __name__ == "__main__":
    main()
