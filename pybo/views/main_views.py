from flask import Blueprint,render_template,url_for,redirect

from pybo.models import Post

bp = Blueprint('main',__name__,url_prefix='/')


@bp.get('/')
def index():
    return  redirect(url_for("post.post_list"))