import os, json
import random
from dotenv import load_dotenv
load_dotenv()

CHARACTER_DIR = os.getenv("CHARACTER_DIR")

def return_function_call_response(
    call_name,
    call_args = None
):

    script_path = os.path.join(CHARACTER_DIR, "style", "function_callback_script.json")

    with open(script_path, "r", encoding="utf-8") as f:
        script = json.load(f).get(call_name, None)

    if script:
        return random.choice(script)
    else:
        return f"{call_name} 호출 중입니다."
