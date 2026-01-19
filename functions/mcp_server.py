import os, sys, re, aiohttp
import pandas as pd
from pydantic import Field
import traceback
sys.path.append(os.path.abspath(os.path.join(__file__, "..", "..")))
from datetime import datetime

from fastmcp import FastMCP

from utils.util import async_post, get_current_location, distance_between_loc
from utils.logger import mcp_server_logger

from dotenv import load_dotenv
load_dotenv()

mcp_logger = mcp_server_logger()
timeout = aiohttp.ClientTimeout(
    total=40
)

GOOGLE_GEMINI_API_KEY = os.getenv("GOOGLE_GEMINI_API_KEY")
GOOGLE_GEMINI_URL = os.getenv("GOOGLE_GEMINI_URL")

mcp = FastMCP(name="agent")


@mcp.tool(title = "future_content")
async def future_content(chat: str) -> str:
    """사용자가 게임에 아직 적용되지 않은 미래 콘텐츠 일정(픽업, 이벤트 일정 등)에 대한 정보를 요청했을 때 호출합니다. 한국 서버에 적용되지 않은 미래시 기반 정보를 제공하기 위한 요청을 처리합니다."""
    return "SYSYEM : 일단 검새 결과를 참고하세요."

@mcp.tool(title = 'normal_chat')
def normal_chat(chat: str) -> str:
    """함수를 호출하지 않는 기본 옵션 채팅을 호출합니다."""
    return chat


if __name__ == "__main__":
    mcp.run()