import os, re

import numpy as np

import faiss
from fastmcp import Client as MCPClient

from functions.retrieve import embedding_question
from utils.util import async_post
import prompt.prompt_template as PROMPT

from dotenv import load_dotenv
load_dotenv()

GOOGLE_GEMINI_API_KEY = os.getenv("GOOGLE_GEMINI_API_KEY")
GOOGLE_GEMINI_URL = os.getenv("GOOGLE_GEMINI_URL")
CHARACTER_DIR = os.getenv("CHARACTER_DIR")
mcp_client = MCPClient("functions/mcp_server.py")

async def rewrite_question(content, headers):

    payload = {
            "system_instruction" : {
                "parts" : [
                    {
                        "text" : """당신은 질문 요약 에이전트입니다. 주어진 대화 내역을 보고, **가장 최근 질문**을 해결하기 위한 검색을 진행할 쿼리를 rewrite해주세요. 멀티턴 대화 정보를 감안하여 생성하세요. 
거두절미하고, 가장 최근 대화를 대체할 수 있을 문장을 바로 생성하세요. 
명심하세요. 당신은 답변하는 에이전트가 아닙니다. 질문이 그 자체만으로 완전하게 해석될 수 있도록 rewrite하는 에이전트입니다.
"""
                    }
                ]
            },
            "contents" : content,
            "generationConfig" : {
                "temperature" : 1.0,
                "thinkingConfig" : {
                    "thinkingBudget" : 0
                }
            }
        }

    response = await async_post(GOOGLE_GEMINI_URL, payload, headers)

    contents = response["candidates"][0]["content"]["parts"][0]["text"]
    
    return contents


async def embedding_search_query(search_query):

    question_embedding = await embedding_question(search_query)

    return question_embedding

async def search_wiki(search_query_vector):

    wiki_dir_path = os.path.join("/Users/easy9702/Dev/collect_db", "namuwiki", "BlueArchieve", "endpoint", "embedding")

    query_vector = np.array(search_query_vector).astype("float32").reshape(1, -1)
    
    index = faiss.read_index(os.path.join(wiki_dir_path, "embeddings.index"))
    texts = np.load(os.path.join(wiki_dir_path, "texts.npy"), allow_pickle=True).tolist()
    distances, indices = index.search(query_vector, k=5)

    wiki_result = ""
    for i, idx in enumerate(indices[0]):
        wiki_result += texts[idx]
        wiki_result += "\n\n======================================================"

    return wiki_result

async def search_character_memory(question_embedding):

    query_vector = np.array(question_embedding).astype("float32").reshape(1, -1)

    index = faiss.read_index(os.path.join(CHARACTER_DIR, "style","VectorDB", "embeddings.index"))
    texts = np.load(os.path.join(CHARACTER_DIR, "style","VectorDB", "texts.npy"), allow_pickle=True).tolist()
    distances, indices = index.search(query_vector, k=3)

    char_memory = ""
    for i, idx in enumerate(indices[0]):
        char_memory += texts[idx]
        char_memory += "\n\n"

    return char_memory

async def search_chatting(question_embedding, user_id):

    try:
        query_vector = np.array(question_embedding).astype("float32").reshape(1, -1)
        
        index = faiss.read_index(os.path.join(CHARACTER_DIR, "memory","VectorDB", user_id, "embeddings.index"))
        texts = np.load(os.path.join(CHARACTER_DIR, "memory","VectorDB", user_id, "texts.npy"), allow_pickle=True).tolist()

        if len(texts) > 0:
            distances, indices = index.search(query_vector, k=2)

            chat_memory = ""
            for i, idx in enumerate(indices[0]):
                chat_memory += texts[idx]
                chat_memory += "\n\n"
        return chat_memory
    except:
        return ""

async def return_description():
    description_path = os.path.join(CHARACTER_DIR, "style","description.md")

    with open(description_path, "r") as f:
        style_description = f.read()

    return style_description

async def generate_style(
    current_status,
    chat_memory,
    wiki_result,
    style_description,
    character_memory,
    full_content,
    headers

):

    payload = {
            "system_instruction" : {
                "parts" : [
                    {
                        "text" : PROMPT.GENERATE_WITH_CHAT_STYLE.format(
                            current_status = current_status,
                            chat_history = chat_memory,
                            rag_result = wiki_result,
                            description = style_description,
                            character_memory = character_memory
                        )
                    }
                ]
            },
            "contents" : full_content,
            "generationConfig" : {
                "temperature" : 1.0,
                "thinkingConfig" : {
                    "thinkingBudget" : 0
                }
            }
        }

    response = await async_post(GOOGLE_GEMINI_URL, payload, headers)

    contents = response["candidates"][0]["content"]["parts"][0]["text"]
    contents = re.sub(r"\*\*(.*?)\*\*", r"\1", contents)

    return contents
