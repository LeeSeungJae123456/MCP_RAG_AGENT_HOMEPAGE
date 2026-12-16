from flask import Blueprint,request,jsonify
from pybo.agent import run_agent
from openai import OpenAIError
from pybo.rag import ask_posts
from flask import Blueprint, request, jsonify, render_template

bp=Blueprint('ai',__name__)

@bp.route('/api/agent/run',methods=['POST'])
def agent_run():
    data=request.get_json()
    question=data['question']
    result=run_agent(question)
    return jsonify(result)

@bp.post("/api/rag/ask")
def rag_ask():
    data = request.get_json(silent=True)
    question = data.get("question") if isinstance(data, dict) else None

    if not isinstance(question, str) or not question.strip():
        return jsonify({"error": "질문을 입력해 주세요."}), 400

    try:
        return jsonify(ask_posts(question.strip()))
    except OpenAIError:
        return jsonify({"error": "지금은 AI 답변을 생성할 수 없어요."}), 503
    
@bp.get("/ai")
def rag_page():
    return render_template("post/ai.html")