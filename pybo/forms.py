from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField
from wtforms.validators import DataRequired

class PostForm(FlaskForm):
    subject=StringField('제목',validators=[DataRequired()])
    content=TextAreaField('내용',validators=[DataRequired()])
    author =StringField('작성자',validators=[DataRequired()])
    tags=StringField('태그')
