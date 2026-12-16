from datetime import datetime

from flask import Blueprint,render_template,request,url_for
from werkzeug.utils import redirect 

from pybo import db
from pybo.models import Post
from pybo.forms import PostForm


bp =Blueprint('post',__name__,url_prefix='/board')

@bp.get('/')
def post_list():
    kw=request.args.get('kw',default='',type=str)
    post_list=Post.query
    if kw:
        search=f'%{kw}%'
        post_list=post_list.filter(
            Post.subject.ilike(search) |
            Post.content.ilike(search)
        )
    post_list=post_list.order_by(
            Post.create_date.desc()
    ).all()
    return render_template(
            'post/post.html',
            post_list=post_list,
            kw=kw
    )

@bp.get("/detail/<int:post_id>/")
def detail(post_id):
    post=db.get_or_404(Post,post_id)
    return render_template("post/post_detail.html",post=post)

@bp.route('/create/',methods=('GET','POST'))
def create():
    form=PostForm()
    if form.validate_on_submit():
        post=Post(subject=form.subject.data,content=form.content.data,create_date=datetime.now(),author=form.author.data,tags=form.tags.data or "")
        db.session.add(post)
        db.session.commit()
        return redirect(url_for('main.index'))
    return render_template('post/post_form.html',form=form)


