from flask import Flask, render_template, request, redirect, flash
from flask_sqlalchemy import SQLAlchemy
from marshmallow import Schema, fields, validate, ValidationError
from flask import session

app = Flask(__name__)
app.secret_key = "feedback_secret"

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///feedback.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# -----------------------------
# DATABASE MODELS
# -----------------------------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))


class Feedback(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100))
    mail = db.Column(db.String(50))
    message = db.Column(db.String(500))


# -----------------------------
# MARSHMALLOW SCHEMAS
# -----------------------------

class FeedbackSchema(Schema):

    username = fields.String(required=True, validate=validate.Length(min=2))
    mail = fields.Email(required=True)
    message = fields.String(required=True, validate=validate.Length(min=5))


class LoginSchema(Schema):

    email = fields.Email(required=True)
    password = fields.String(required=True, validate=validate.Length(min=4))


# create tables
with app.app_context():
    db.create_all()

# -----------------------------
# FEEDBACK ROUTE
# -----------------------------

@app.route("/feedback", methods=["GET","POST"])
def feedback():

    if request.method == "POST":

        name = request.form.get("username")
        email = request.form.get("mail")
        message = request.form.get("message")

        data = {
            "username": name,
            "mail": email,
            "message": message
        }

        schema = FeedbackSchema()

        try:
            schema.load(data)

            new_feedback = Feedback(
                username=name,
                mail=email,
                message=message
            )

            db.session.add(new_feedback)
            db.session.commit()

            return render_template("thankyou.html", user=name)

        except ValidationError as err:

            for field, messages in err.messages.items():
                for msg in messages:
                    flash(f"{field}: {msg}")

            return redirect("/feedback")

    return render_template("feedback.html")


# -----------------------------
# LOGIN ROUTE
# -----------------------------

@app.route("/login", methods=["GET","POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email")
        password = request.form.get("password")

        data = {
            "email": email,
            "password": password
        }

        schema = LoginSchema()

        try:
            schema.load(data)

        except ValidationError as err:

            for field, messages in err.messages.items():
                for msg in messages:
                    flash(f"{field}: {msg}")

            return redirect("/login")

        user = User.query.filter_by(email=email).first()

        if not user:
            flash("Admin not found. Please signup.")
            return redirect("/signup")

        if user.password != password:
            flash("Invalid password")
            return redirect("/login")

        session["admin"] = email

        return redirect("/admin")

    return render_template("login.html")



@app.route("/logout")
def logout():

    session.pop("admin", None)

    return redirect("/login")

@app.route("/signup", methods=["GET","POST"])
def signup():

    if request.method == "POST":

        email = request.form.get("email")
        password = request.form.get("password")

        data = {
            "email": email,
            "password": password
        }

        schema = LoginSchema()

        try:
            schema.load(data)

        except ValidationError as err:

            for field, messages in err.messages.items():
                for msg in messages:
                    flash(f"{field}: {msg}")

            return redirect("/signup")

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("Admin already exists")
            return redirect("/signup")

        user = User(email=email, password=password)

        db.session.add(user)
        db.session.commit()

        flash("Admin account created. Please login.")
        return redirect("/login")

    return render_template("signup.html")


# -----------------------------
# ADMIN PAGE
# -----------------------------

@app.route("/admin")
def admin():

    if "admin" not in session:
        return redirect("/login")

    all_feedback = Feedback.query.all()

    return render_template("admin.html", data=all_feedback)

# -----------------------------
# DELETE FEEDBACK
# -----------------------------

@app.route("/delete/<int:id>")
def delete(id):

    feedback = Feedback.query.get(id)

    if feedback:
        db.session.delete(feedback)
        db.session.commit()

    return redirect("/admin")


# -----------------------------
# EDIT FEEDBACK
# -----------------------------

@app.route("/edit/<int:id>", methods=["GET","POST"])
def edit(id):

    feedback = Feedback.query.get(id)

    if request.method == "POST":

        feedback.username = request.form.get("username")
        feedback.mail = request.form.get("mail")
        feedback.message = request.form.get("message")

        db.session.commit()

        return redirect("/admin")

    return render_template("edit.html", data=feedback)


# -----------------------------
# RUN APP
# -----------------------------

if __name__ == "__main__":
    app.run(debug=True)