from pybo import db


class Post(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    subject=db.Column(db.String(200),nullable=False)
    content=db.Column(db.Text(),nullable=False)
    create_date=db.Column(db.DateTime(),nullable=False)
    tags=db.Column(db.String(200),nullable=False,server_default="")
    author=db.Column(db.String(200),
        nullable=False,
        server_default="익명"
    )

    comments=db.relationship("Comment",order_by="Comment.id")

class Comment(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    post_id=db.Column(db.Integer,db.ForeignKey("post.id"),nullable=False)
    content=db.Column(db.Text,nullable=False)
    create_date=db.Column(db.DateTime())
    author=db.Column(db.String(200))
