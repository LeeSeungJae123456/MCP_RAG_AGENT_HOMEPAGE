from flask import Blueprint, jsonify

from pybo.models import Post
from pybo import db

bp = Blueprint("post_api", __name__, url_prefix="/api/posts")


@bp.get("")
def list_posts():
    posts = Post.query.order_by(Post.create_date.desc()).all()

    return jsonify([
        {
            "id": post.id,
            "title": post.subject,
            "author": post.author,
            "tags": [tag.strip() for tag in post.tags.split(",") if tag.strip()],
            "created_at": post.create_date.isoformat(),
        }
        for post in posts
    ])

@bp.get("/<int:post_id>")
def get_post_detail(post_id):
    post = db.session.get(Post, post_id)
    if post is None:
        return jsonify({"error": "게시글이 없습니다."}), 404

    return jsonify({
        "id": post.id,
        "title": post.subject,
        "body": post.content,
        "author": post.author,
        "tags": [tag.strip() for tag in post.tags.split(",") if tag.strip()],
        "created_at": post.create_date.isoformat(),
        "comments": [
            {
                "body": comment.content,
                "author": comment.author,
                "created_at": (
                    comment.create_date.isoformat()
                    if comment.create_date else None
                ),
            }
            for comment in post.comments
        ],
    })