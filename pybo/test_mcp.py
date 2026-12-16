from datetime import datetime

import anyio
from mcp import Client

import config
from pybo import create_app,db
from pybo.mcp_server import mcp
from pybo.models import Post

async def main():
    config.SQLALCHEMY_DATABASE_URI="sqlite:///:memory:"
    app=create_app()
    with app.app_context():
        db.create_all()
        post=Post(
            subject="파이썬 테스트",
            content="MCP 조회를 확인하는 글입니다.",
            author="테스트",
            create_date=datetime.now(),
        )
        db.session.add(post)
        db.session.commit()
        async with Client(mcp) as client:
            search_result =await client.call_tool(
                "search_post",{"keyword":"파이썬"}
            )
            print("검색 결과",search_result.content)
            detail_result=await client.call_tool(
                "get_post",{"post_id":post.id}
            )
            print("상세 조회 결과",detail_result.content)


if __name__ =="__main__":
    anyio.run(main)