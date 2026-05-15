from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import date

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id       = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email    = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

    expenses = db.relationship('Expense', backref='owner', lazy=True, cascade='all, delete-orphan')
    incomes  = db.relationship('Income',  backref='owner', lazy=True, cascade='all, delete-orphan')


class Expense(db.Model):
    __tablename__ = 'expenses'
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    amount      = db.Column(db.Float, nullable=False)
    category    = db.Column(db.String(50), nullable=False)
    description = db.Column(db.String(200), nullable=False)
    date        = db.Column(db.Date, nullable=False, default=date.today)


class Income(db.Model):
    __tablename__ = 'incomes'
    id      = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    amount  = db.Column(db.Float, nullable=False)
    source  = db.Column(db.String(100), nullable=False)
    date    = db.Column(db.Date, nullable=False, default=date.today)
