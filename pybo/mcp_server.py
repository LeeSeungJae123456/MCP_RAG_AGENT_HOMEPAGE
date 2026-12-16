from datetime import date, timedelta
from mcp.server import MCPServer
from pybo.models import Post
from openai import OpenAI
import logging
from pybo.rag import VectorStore

logger=logging.getLogger(__name__)
vector_store=VectorStore()

mcp=MCPServer("Board")
@mcp.tool()
def get_post(post_id:int):
    logger.info("get_post 호출")
    if post_id <= 0:
        return {"error": "게시글 ID는 1 이상의 정수여야 해요."}
    post=Post.query.get(post_id)
    if post is None:
        return {"error":"게시글이 없습니다."}
    
    return {
        "id":post.id,
        "title":post.subject,
        "body":post.content,
        "comments": [comment.content for comment in post.comments],
        "create_date":post.create_date,
    }

@mcp.tool()
def search_post(
    keyword: str = "",
    tag: str = "",
    start_date: str = "",
    end_date: str = "",
):
    logger.info("search_post 호출")

    keyword = keyword.strip()
    tag = tag.strip().casefold()

    try:
        start = date.fromisoformat(start_date) if start_date else None
        end = date.fromisoformat(end_date) if end_date else None
    except ValueError:
        return {"error": "날짜는 YYYY-MM-DD 형식으로 입력하세요."}

    if start and end and start > end:
        return {"error": "시작일은 종료일보다 늦을 수 없어요."}

    query = Post.query

    if keyword:
        query = query.filter(
            Post.subject.contains(keyword) | Post.content.contains(keyword)
        )
    if start:
        query = query.filter(Post.create_date >= start)
    if end:
        query = query.filter(Post.create_date < end + timedelta(days=1))

    results = []
    for post in query.all():
        post_tags = [value.strip().casefold() for value in post.tags.split(",")]
        if tag and tag not in post_tags:
            continue

        results.append({
            "id": post.id,
            "title": post.subject,
            "body": post.content,
            "create_date": post.create_date.isoformat(),
        })

    return results

@mcp.tool()
def suggest_tags(title:str,body:str):
    logger.info("suggest_tags 호출")
    if not title.strip() and not body.strip():
        return {"error": "제목이나 본문을 입력해 주세요."}
    client=OpenAI()
    response=client.chat.completions.create(
        model="gpt-6-luna",
        messages=[
            {
                "role":"system",
                "content":"게시글에 적합한 태그를 5개 추천해줘. 태그만 반환해"
            },
            {
                "role":"user",
                "content":f"제목:{title}\n본문:{body}"
            }
        ]
    )
    return response.choices[0].message.content or ""

@mcp.tool()
def rag_search(question:str,k:int=4):
    if not vector_store:
        return {"message": "아직 검색할 게시글이 준비되지 않았어요."}
    return vector_store.search(question,k)



















@mcp.resource("greeting://{name}")
def greeting(name: str):
    return f"Hello,{name}"

@mcp.prompt()
def summarize(text:str):
    return f"Summarize the following text in one sentence:\n\n{text}"