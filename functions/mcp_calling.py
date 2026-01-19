import os, json
from dotenv import load_dotenv

from utils.util import async_post

from typing import Any, Dict
load_dotenv()


TOOL_CALLING_MODE = "auto"
GOOGLE_GEMINI_API_KEY = os.getenv("GOOGLE_GEMINI_API_KEY")
GOOGLE_GEMINI_URL = os.getenv("GOOGLE_GEMINI_URL")


def mcp_tools_to_gemini_tool(tool) -> Dict[str, Any]:

    raw_schema = (
        getattr(tool, "inputSchema", None)
        or getattr(tool, "input_schema", None)
        or getattr(tool, "parameters", None)
    )
    
    schema_properites = {}

    for k, v in raw_schema['properties'].items():
        schema_properites[k] = {
                                    "type" : v.get("type", "string"),
                                    "description" : v.get("description", "no_description")
                                }

    defined_tool = {
        "name" : getattr(tool,"name", "default_name"),
        "description" : getattr(tool,"description", "no desctription"),
        "parameters" : {
            "type" : "object",
            "properties" : schema_properites,
            "required" : raw_schema.get("required", [])
        },
    }

    return defined_tool



async def tool_checking(chat_history, current_status, tool_schemas):

    headers = {
        "x-goog-api-key" : GOOGLE_GEMINI_API_KEY,
        "Content-Type" : "application/json"
    }

    payload = {
        "system_instruction" : {
            "parts" : {
                "text" : f"당신은 유능한 비서입니다. 다음 대화에서 사용자가 필요로 하는 기능을 추정해서 제공합니다.\n {current_status}"
            }
        },
        "contents" : chat_history,
        "generationConfig" : {
                "thinkingConfig" : {
                    "thinkingBudget" : 0
                }
            },
        "tools" : [
            {
                "functionDeclarations" : tool_schemas
            }
        ],
        "tool_config" : {
            "functionCallingConfig" : {"mode" : TOOL_CALLING_MODE}
        }
    }

    response = await async_post(GOOGLE_GEMINI_URL, payload, headers)
    return response["candidates"][0]["content"]