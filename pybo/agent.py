from openai import OpenAI
import json
from pybo.models import Post
from pybo.mcp_server import get_post, search_post,suggest_tags,rag_search

import logging
from pathlib import Path

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

log_path = Path(__file__).resolve().parents[1] / "agent.log"
handler = logging.FileHandler(log_path, encoding="utf-8", delay=True)
handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
logger.addHandler(handler)

tools=[
    {
        "type":"function",
        "name":"get_post",
        "strict":True,
        "description":"get post in database using int ",
        "parameters":{
            "type":"object",
            "properties":{
                "post_id":{"type":"integer"}
            },
            "required":["post_id"],
            "additionalProperties": False
        }

    },
    {
        "type":"function",
        "name":"search_post",
        "strict":True,
        "description":"get post in database using str",
        "parameters":{
            "type":"object",
            "properties":{
                "keyword":{"type":"string"}
            },
            "required":["keyword"],
            "additionalProperties": False
        }
    },
    {
        "type":"function",
        "name":"suggest_tags",
        "strict":True,
        "description":"suggest tags in post",
        "parameters":{
           "type":"object",
           "properties":{
               "title":{"type":"string"},
               "body":{"type":"string"}
           },
            "required": ["title", "body"],
            "additionalProperties": False 
        }
    },
    {
        "type":"function",
        "name":"rag_search",
        "strict":True,
        "description":"search in postdata",
        "parameters":{
           "type":"object",
           "properties":{
               "question":{"type":"string"},
               "k":{"type":"integer"}
           },
            "required": ["question", "k"],
            "additionalProperties": False 
        }
    }
]

tool_functions = {
    "search_post": search_post,
    "get_post": get_post,
    "suggest_tags":suggest_tags,
    "rag_search":rag_search,
}

AGENT_INSTRUCTIONS = """
사용자 요청을 읽고 아래 네 가지 중 해당하는 유형을 판단해.

1. 게시판 질문 답변
   search_post로 관련 글을 찾고, 찾은 글을 근거로 답해.

2. 중복 글 확인
   search_post로 비슷한 글을 찾아. 관련 글이 있으면 get_post로
   본문과 댓글도 확인한 뒤, 중복 가능성과 참고 글의 제목·ID를 알려줘.
   새 글을 쓸지 기존 글에 댓글을 달지 제안하고, 제목과 태그도 추천해.

3. 글쓰기 보조
   사용자가 준 초안을 바탕으로 제목을 제안하고,
   suggest_tags로 태그를 추천해.

4. 댓글 요약
   get_post로 게시글과 댓글을 가져와 댓글의 핵심 내용을 요약해.
   게시글 ID나 제목을 알 수 없으면 사용자에게 물어봐.

위 유형에 필요한 정보가 있으면 답변 전에 도구를 한 번 이상 사용해.
검색 결과가 없으면 없다고 알려줘.
도구가 실패하면 어떤 작업을 완료하지 못했는지 답변에 설명해.
"""

def run_agent(question:str):
    logger.info("Agent 실행 시작")
    client = OpenAI()
    response=client.responses.create(
        model="gpt-6-luna",
        instructions=AGENT_INSTRUCTIONS,
        tools=tools,
        input=question
    )
    used_tools=[]
    for _ in range(3):
        tool_outputs=[]
        for item in response.output:
            if item.type =="function_call":
                logger.info("도구 실행 요청: %s", item.name)
                function=tool_functions[item.name]
                arguments=json.loads(item.arguments)
                try:
                    result = function(**arguments)
                except Exception as error:
                    result = {
                        "error": f"{item.name} 도구 실행에 실패했어요 ({type(error).__name__})."
                    }
                used_tools.append(item.name)
                if isinstance(result, dict) and "error" in result:
                    logger.warning("도구 실패: %s", item.name)
                else:
                    logger.info("도구 완료: %s", item.name)
                tool_outputs.append({
                    "type":"function_call_output",
                    "call_id":item.call_id,
                    "output":json.dumps(result,ensure_ascii=False,default=str)
                })
        
        if not tool_outputs:
            break
        response=client.responses.create(
                model="gpt-6-luna",
                instructions=AGENT_INSTRUCTIONS,
                previous_response_id=response.id,
                input=tool_outputs,
                tools=tools,
        )       
    answer = response.output_text or "도구 실행 한도에 도달했어요."
    if used_tools:
        answer += "\n\n사용한 도구: " + ", ".join(used_tools)
    logger.info("Agent 실행 종료. 도구 호출 수: %d", len(used_tools))
    return answer