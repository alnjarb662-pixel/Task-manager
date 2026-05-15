from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

# 👤 المستخدم
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    username = db.Column(db.String(100), unique=True)

    password = db.Column(db.String(100))

    # ✅ اللغة المفضلة
    language = db.Column(db.String(10), default="en")


# 📌 المهام
class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(db.String(200))

    deadline = db.Column(db.String(20))

    complete = db.Column(db.Boolean, default=False)

    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))

    status = db.Column(db.String(20), default="pending")


# 💬 الآراء
class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    rating = db.Column(db.Integer)

    comment = db.Column(db.String(300))

    date = db.Column(db.DateTime, default=datetime.utcnow)

    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))

    user = db.relationship('User')

