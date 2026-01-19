
import os, time, json, aiohttp, uvicorn, asyncio
from datetime import datetime

from fastapi import FastAPI, Request, BackgroundTasks
from fastmcp import Client as MCPClient

import functions.agentic_node as Node
from functions.mcp_calling import mcp_tools_to_gemini_tool, tool_checking
from utils.chat_log import load_short_term_memory, save_memory
from prompt.formatted_chat import return_function_call_response

from utils.logger import mcp_server_logger
from utils.util import return_current_status

from dotenv import load_dotenv
load_dotenv()

mcp_logger = mcp_server_logger()
app = FastAPI()
mcp_client = MCPClient("functions/mcp_server.py")


GOOGLE_GEMINI_API_KEY = os.getenv("GOOGLE_GEMINI_API_KEY")
GOOGLE_GEMINI_URL = os.getenv("GOOGLE_GEMINI_URL")

"""

{
    "bot": {
        "id": "692025d23bb40c14cd300d71",
        "name": "아리스 봇"
    },
    "intent": {
        "id": "692025d23bb40c14cd300d75",
        "name": "폴백 블록",
        "extra": {
            "reason": {
                "code": 1,
                "message": "OK"
            }
        }
    },
    "action": {
        "id": "69281256724c7b5fdf751fd3",
        "name": "챗봇 호출 스킬",
        "params": {},
        "detailParams": {},
        "clientExtra": {}
    },
    "userRequest": {
        "block": {
            "id": "692025d23bb40c14cd300d75",
            "name": "폴백 블록"
        },
        "user": {
            "id": "58187dd8a21a062632af20f938870b4c9f8783e9606becc2fbf9ff4a63ee7e9c06",
            "type": "botUserKey",
            "properties": {
                "botUserKey": "58187dd8a21a062632af20f938870b4c9f8783e9606becc2fbf9ff4a63ee7e9c06",
                "isFriend": true,
                "plusfriendUserKey": "RUQsqoiykcJs",
                "bot_user_key": "58187dd8a21a062632af20f938870b4c9f8783e9606becc2fbf9ff4a63ee7e9c06",
                "plusfriend_user_key": "RUQsqoiykcJs"
            }
        },
        "utterance": "ㅎㅇ",
        "params": {
            "surface": "Kakaotalk.plusfriend"
        },
        "callbackUrl": "https://bot-api.kakao.com/v1/bots/692025d23bb40c14cd300d71/callback/cbtoken:90cbe262b9774647927cdc1c56362f07",
        "lang": "ko",
        "timezone": "Asia/Seoul"
    },
    "contexts": [],
    "flow": {
        "lastBlock": {
            "id": "692025d23bb40c14cd300d75",
            "name": "폴백 블록"
        },
        "trigger": {
            "type": "TEXT_INPUT"
        }
    }
}

"""

async def run_tool(function_call_plan):

    if function_call_plan["name"] == "judgement_timeout":
        return None
    async with mcp_client:
        result = await mcp_client.call_tool(
            function_call_plan.get("name", ""), 
            function_call_plan.get("args", {}), 
        )

    return result.content[0].text

async def run_retrieval(user_id, content, headers):

    rewrited_question = await Node.rewrite_question(
        content,
        headers
    )

    question_embedding = await Node.embedding_search_query(
        rewrited_question
    )

    retrieved_result = await asyncio.gather(
        Node.search_wiki(question_embedding),
        Node.search_character_memory(question_embedding),
        Node.search_chatting(question_embedding, user_id),
        Node.return_description()
    )

    return retrieved_result

async def send_callback(
    content,
    user_input,
    function_call_plan,
    multi_turn_log,


    input_time,
    current_status,
    user_id,
    gemini_headers,
    callback_url,
):

    internal_results = await asyncio.gather(
        run_tool(
            function_call_plan
        ),
        run_retrieval(
            user_id,
            content,
            gemini_headers
        )
    )

    ###

    function_result = internal_results[0]
    if function_result is not None:
        full_content = content + \
            [
                {
                    "role" : "model",
                    "parts" : [
                        {
                            "functionCall" : {
                                "name" : function_call_plan["name"],
                                "args" : function_call_plan["args"]
                            }
                        }
                    ]
                },
                {
                    "role" : "user",
                    "parts" : [
                        {
                            "text" : f"Function call result : {function_result}"
                        }
                    ]
                }
            ]
    else:
        full_content = content

    retrieved_time = datetime.now()
    time_diff_seconds = (retrieved_time - input_time).total_seconds()
    mcp_logger.info(f"retrieved time : {time_diff_seconds}")
    
    ###

    retrieved_result = internal_results[1]

    chat_memory = retrieved_result[2]
    wiki_result = retrieved_result[0]
    style_description = retrieved_result[3]
    character_memory = retrieved_result[1]

    ###

    final_answer = await Node.generate_style(
        current_status = current_status,
        chat_memory = chat_memory,
        wiki_result = wiki_result,
        style_description = style_description,
        character_memory = character_memory,
        full_content = full_content,
        headers = gemini_headers
    )


   
    answer_time = datetime.now()

    multi_turn_log.append(
        {
            "role" : "user",
            "content" : user_input,
            "time" : input_time.isoformat()
        }
    )
    multi_turn_log.append(
        {
            "role" : "assistant",
            "content" : final_answer,
            "time" : answer_time.isoformat()
        }
    )
    time_diff_seconds = (answer_time - input_time).total_seconds()
    mcp_logger.info(f"total time : {time_diff_seconds}")

    payload = {
        "version": "2.0",
        "template": {
            "outputs": [
                {
                    "simpleText": {
                        "text": final_answer
                    }
                }
            ]
        }
    }

    if True:
        async with aiohttp.ClientSession() as session:
            async with session.post(callback_url, json=payload) as response:
                result = await response.text()
                #mcp_logger.info(f"callback returned [{result}] for {final_answer}")
    else:
        print(final_state["response"])
    await save_memory(multi_turn_log, user_id)
    return 0


"""
from fastapi.responses import StreamingResponse

@app.post("/stream_talk")
async def stream_talk(request: Request):

    # for test
    req_data = await request.json()

    return StreamingResponse(chat(req_data["userRequest"]), media_type="application/json")
"""

@app.post("/talk")
async def talk(request: Request, background_tasks: BackgroundTasks):

    start_time = time.time()
    
    req_data = await request.json()
    try:
        user_id = req_data["userRequest"]["user"]["id"]
    except:
        user_id = "test_id"
    user_request = req_data["userRequest"]

    multi_turn_log = await load_short_term_memory(user_id)
    history = []
    
    for chat_query in multi_turn_log:
        if chat_query["role"] == "user":
            history.append(
                {
                    "role" : "user",
                    "parts" : [
                        {
                            "text" : chat_query["content"]
                        }
                    ]
                }
            )
        elif chat_query["role"] == "assistant":
            history.append(
                {
                    "role" : "model",
                    "parts" : [
                        {
                            "text" : chat_query["content"]
                        }
                    ]
                }
            )
    
    question_time = datetime.now()
    
    async with mcp_client:
    
        mcp_tools = await mcp_client.list_tools()
            
        tool_schemas = [mcp_tools_to_gemini_tool(tool) for tool in mcp_tools]

        chat_status = {
            "lang" : user_request["lang"],
            "timezone" : user_request["timezone"],
            "callbackUrl" : user_request["callbackUrl"],
        }

        headers = {
            "x-goog-api-key" : GOOGLE_GEMINI_API_KEY,
            "Content-Type" : "application/json"
        }
        contents = [
            {
                "role" : "user",
                "parts" : [
                    {
                        "text" : user_request["utterance"]
                    }
                ]
            }
        ]
        contents = history + contents
        current_status = return_current_status(chat_status["timezone"])
        
        tool_call_result = await tool_checking(
            contents,
            current_status,
            tool_schemas
        )
        best_response = tool_call_result["parts"][0]

        if best_response.get("functionCall", None) is not None:
            tool_calls = best_response["functionCall"]

            call_name = tool_calls.get("name", None)
            call_args = tool_calls.get("args", {})

            if isinstance(call_args, str):
                call_args = json.loads(call_args)

            if call_name == "normal_chat":
                function_call_plan = {
                    "name" : "judgement_timeout",
                }
            else:
                function_call_plan = {
                    "name" : call_name,
                    "args" : call_args
                }
        else:
            function_call_plan = {
                "name" : "judgement_timeout",
            }

        background_tasks.add_task(
            send_callback, 
            contents, 
            user_request["utterance"],
            function_call_plan,
            multi_turn_log,

            question_time,
            current_status,
            user_id,
            headers,
            chat_status["callbackUrl"]
        )


        return {
            "version": "2.0",
            "useCallback": True,
            "data": {"text": return_function_call_response(function_call_plan["name"])} 
        }


"""
"simpleImage": {
    "imageUrl": "https://t1.kakaocdn.net/kakaocorp/kakaocorp/admin/65626a08017800001.png"
}
"simpleText": {
    "text": "https://www.kakaocorp.com/page/"
}



"""

if __name__ == "__main__":
    uvicorn.run(app, host = "0.0.0.0", port=3325)