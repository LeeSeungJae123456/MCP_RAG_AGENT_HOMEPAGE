from datetime import datetime

from flask import Blueprint,url_for,request
from werkzeug.utils import redirect

from pybo import db
from pybo.models import Post,Comment

bp=Blueprint('answer',__name__,url_prefix='/answer')
@bp.post('/create/<int:post_id>')
def create(post_id):
    post=db.get_or_404(Post,post_id)
    content=request.form.get("content","").strip()
    author=request.form.get("author","").strip()
    if author and content:
        db.session.add(Comment(post_id=post.id,content=content,author=author,create_date=datetime.now()))
        db.session.commit()
    return redirect(url_for('post.detail', post_id=post.id))

