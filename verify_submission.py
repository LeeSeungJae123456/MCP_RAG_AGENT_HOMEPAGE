"""Run five API scenarios with local data and simulated OpenAI responses."""

import json
import logging
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

import config
from pybo import agent, create_app, db, mcp_server, rag
from pybo.models import Comment, Post
from seed import seed_posts


def check_rag(http):
    question = "파이썬 리스트 끝에 값 하나를 어떻게 추가하나요?"
    unrelated = "광합성에서 캘빈 회로는 어떻게 진행되나요?"
    expected_answer = "리스트 끝에 값 하나를 넣을 때는 append()를 사용합니다. [게시글 ID 1]"

    with patch.object(rag.openai, "Client", side_effect=AssertionError("빈 DB에서는 AI를 호출하면 안 됩니다.")):
        empty = http.post("/api/rag/ask", json={"question": question})
    assert empty.status_code == 200 and not empty.get_json()["sources"]

    assert seed_posts() == 30
    assert seed_posts() == 0
    assert db.session.scalar(db.select(db.func.count()).select_from(Post)) == 30
    assert db.session.scalar(db.select(db.func.count()).select_from(Comment)) == 30
    assert http.get("/api/posts").is_json and len(http.get("/api/posts").get_json()) == 30

    def fake_embeddings(*, model, input):
        related = input == question or "리스트 끝에 값 하나를 추가할 때는 append()" in input
        if input == unrelated:
            vector = [0.0, 0.0, 1.0]
        else:
            vector = [1.0, 0.0, 0.0] if related else [0.0, 1.0, 0.0]
        return SimpleNamespace(data=[SimpleNamespace(embedding=vector)])

    generate = Mock(return_value=SimpleNamespace(output_text=expected_answer))
    model = SimpleNamespace(
        embeddings=SimpleNamespace(create=fake_embeddings),
        responses=SimpleNamespace(create=generate),
    )
    with patch.object(rag.openai, "Client", return_value=model):
        found = http.post("/api/rag/ask", json={"question": question})
        insufficient = http.post("/api/rag/ask", json={"question": unrelated})
    assert found.status_code == 200
    assert found.get_json() == {
        "answer": expected_answer,
        "sources": [{"post_id": 1, "title": "파이썬 리스트에 항목 추가하기"}],
    }
    generate.assert_called_once()
    assert "append()" in generate.call_args.kwargs["input"]
    print(f"1. {question}\n   {expected_answer} | 출처: 파이썬 리스트에 항목 추가하기 (ID 1)")
    assert insufficient.status_code == 200
    assert insufficient.get_json() == {
        "answer": "답변할 근거가 되는 게시글이 부족해요.",
        "sources": [],
    }
    print(f"2. {unrelated}\n   {insufficient.get_json()['answer']} | 출처 없음")


def check_agent(http):
    cases = [
        (
            "프로세스와 스레드의 문맥 교환 비용이 궁금한데 새 글로 올려도 될까요?",
            [
                ("search_post", {"keyword": "문맥 교환"}, "프로세스와 스레드의 문맥 교환"),
                ("get_post", {"post_id": 2}, "주소 공간 전환 비용"),
                ("suggest_tags", {"title": "문맥 교환 비용", "body": "프로세스와 스레드의 차이"}, "운영체제, 스레드"),
            ],
            "중복 가능성이 높습니다. 2번 글에서 문맥 교환을 설명하므로 먼저 댓글로 질문해 보세요. "
            "새 글 제목과 태그는 ‘프로세스와 스레드의 문맥 교환 비용 비교’, ‘운영체제, 스레드’입니다.",
        ),
        (
            "BFS에서 방문 표시 시점을 묻는 글의 제목과 태그를 추천해 줘.",
            [("suggest_tags", {"title": "BFS 방문 시점", "body": "큐에 넣기 전후 중 언제 방문 표시를 하나요?"}, "알고리즘, BFS")],
            "추천 제목은 ‘BFS에서 방문 처리는 큐에 넣을 때 하나요?’이고 추천 태그는 ‘알고리즘, BFS’입니다.",
        ),
        (
            "2번 게시글의 댓글을 요약해 줘.",
            [("get_post", {"post_id": 2}, "주소 공간 전환 비용")],
            "댓글은 스레드도 실행 맥락을 교환하며 프로세스는 주소 공간 전환 비용이 추가될 수 있다고 설명합니다.",
        ),
    ]

    for number, (question, steps, expected_answer) in enumerate(cases, start=3):
        responses = [
            SimpleNamespace(
                id=f"response-{index}",
                output=[SimpleNamespace(
                    type="function_call", name=name, arguments=json.dumps(args), call_id=f"call-{index}"
                )],
                output_text="",
            )
            for index, (name, args, _) in enumerate(steps)
        ]
        responses.append(SimpleNamespace(id="final", output=[], output_text=expected_answer))
        model = Mock(side_effect=responses)
        tags = next((value for name, _, value in steps if name == "suggest_tags"), "")
        tag_model = SimpleNamespace(
            chat=SimpleNamespace(completions=SimpleNamespace(
                create=Mock(return_value=SimpleNamespace(choices=[
                    SimpleNamespace(message=SimpleNamespace(content=tags))
                ]))
            ))
        )
        with (
            patch.object(agent, "OpenAI", return_value=SimpleNamespace(responses=SimpleNamespace(create=model))),
            patch.object(mcp_server, "OpenAI", return_value=tag_model),
        ):
            result = http.post("/api/agent/run", json={"question": question})
        assert result.status_code == 200
        names = ", ".join(name for name, _, _ in steps)
        assert result.get_json() == f"{expected_answer}\n\n사용한 도구: {names}"
        assert model.call_count == len(steps) + 1
        for call, (_, _, expected_output) in zip(model.call_args_list[1:], steps):
            assert expected_output in call.kwargs["input"][0]["output"]
        print(f"{number}. {question}\n   {expected_answer}\n   사용한 도구: {names}")


def main():
    with TemporaryDirectory() as temporary:
        with (
            patch.object(config, "SQLALCHEMY_DATABASE_URI", "sqlite:///:memory:"),
            patch.dict("os.environ"),
        ):
            os.environ.pop("OPENAI_API_KEY", None)
            app = create_app()
            app.testing = True
            handler = logging.FileHandler(Path(temporary) / "agent.log", encoding="utf-8")
            try:
                with patch.object(agent.logger, "handlers", [handler]), app.app_context(), app.test_client() as http:
                    db.create_all()
                    check_rag(http)
                    check_agent(http)
                    assert http.get("/ai").status_code == 200
                    assert http.get("/board/create/").status_code == 200
                    detail = http.get("/board/detail/2/")
                    assert detail.status_code == 200 and "AI 요약" in detail.get_data(as_text=True)
                    assert http.get("/api/posts/2").get_json()["comments"]
            finally:
                handler.close()
    print("모의 OpenAI 응답을 사용한 질문 5개 검증 통과. 실제 API 요청 0회.")


if __name__ == "__main__":
    main()
