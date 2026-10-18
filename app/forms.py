from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, TextAreaField, IntegerField, BooleanField, FileField, SubmitField
from wtforms.validators import DataRequired, Email, Length, NumberRange, Optional

class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()]); password = PasswordField("Password", validators=[DataRequired()]); submit = SubmitField("Sign in")
class ContactForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=120)]); email = StringField("Email", validators=[DataRequired(), Email()])
    subject = StringField("Subject", validators=[Optional(), Length(max=255)]); body = TextAreaField("Message", validators=[DataRequired(), Length(min=10)])
    submit = SubmitField("Send message")
class FeedbackForm(FlaskForm):
    name = StringField("Name", validators=[Optional(), Length(max=120)]); email = StringField("Email", validators=[Optional(), Email()])
    rating = IntegerField("Rating", validators=[DataRequired(), NumberRange(min=1, max=5)]); comment = TextAreaField("Feedback", validators=[DataRequired(), Length(min=3)])
    submit = SubmitField("Submit feedback")
class RecordForm(FlaskForm):
    name = StringField("Name", validators=[Optional()]); title = StringField("Title", validators=[Optional()])
    description = TextAreaField("Description", validators=[Optional()]); submit = SubmitField("Save")
class UploadForm(FlaskForm):
    file = FileField("File", validators=[Optional()]); submit = SubmitField("Save")
