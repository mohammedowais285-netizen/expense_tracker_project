import os
import json
from datetime import datetime, date
from collections import defaultdict

from flask import (Flask, render_template, redirect, url_for,
                   request, flash, session, jsonify, make_response)
from flask_login import (LoginManager, login_user, logout_user,
                         login_required, current_user)
from flask_bcrypt import Bcrypt

from models import db, User, Expense, Income

# ── App setup ──────────────────────────────────────────────────────────────
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
app.config['SECRET_KEY'] = 'expense-tracker-secret-2024-xk92'
app.config['SQLALCHEMY_DATABASE_URI'] = (
    'sqlite:///' + os.path.join(BASE_DIR, 'database', 'expense_tracker.db'))
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

os.makedirs(os.path.join(BASE_DIR, 'database'), exist_ok=True)

db.init_app(app)
bcrypt = Bcrypt(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

CATEGORIES = ['Food', 'Travel', 'Shopping', 'Bills',
              'Entertainment', 'Health', 'Education', 'Other']


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# ── Auth routes ────────────────────────────────────────────────────────────

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email    = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        confirm  = request.form.get('confirm_password', '').strip()

        if not all([username, email, password, confirm]):
            flash('All fields are required.', 'danger')
        elif password != confirm:
            flash('Passwords do not match.', 'danger')
        elif User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
        elif User.query.filter_by(username=username).first():
            flash('Username already taken.', 'danger')
        else:
            hashed = bcrypt.generate_password_hash(password).decode('utf-8')
            user = User(username=username, email=email, password=hashed)
            db.session.add(user)
            db.session.commit()
            flash('Account created! Please log in.', 'success')
            return redirect(url_for('login'))
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        email    = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        user = User.query.filter_by(email=email).first()
        if user and bcrypt.check_password_hash(user.password, password):
            login_user(user, remember=True)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard'))
        flash('Invalid email or password.', 'danger')
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


# ── Dashboard ──────────────────────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    expenses = (Expense.query.filter_by(user_id=current_user.id)
                .order_by(Expense.date.desc()).all())
    incomes  = (Income.query.filter_by(user_id=current_user.id)
                .order_by(Income.date.desc()).all())

    # Search / filter
    q        = request.args.get('q', '').strip().lower()
    cat      = request.args.get('category', '')
    date_from = request.args.get('date_from', '')
    date_to   = request.args.get('date_to', '')

    filtered = expenses
    if q:
        filtered = [e for e in filtered
                    if q in e.description.lower() or q in e.category.lower()]
    if cat:
        filtered = [e for e in filtered if e.category == cat]
    if date_from:
        df = datetime.strptime(date_from, '%Y-%m-%d').date()
        filtered = [e for e in filtered if e.date >= df]
    if date_to:
        dt = datetime.strptime(date_to, '%Y-%m-%d').date()
        filtered = [e for e in filtered if e.date <= dt]

    total_income   = sum(i.amount for i in incomes)
    total_expenses = sum(e.amount for e in expenses)
    balance        = total_income - total_expenses

    return render_template('dashboard.html',
                           expenses=filtered,
                           incomes=incomes,
                           categories=CATEGORIES,
                           total_income=total_income,
                           total_expenses=total_expenses,
                           balance=balance,
                           q=q, cat=cat,
                           date_from=date_from, date_to=date_to)


# ── Expense CRUD ───────────────────────────────────────────────────────────

@app.route('/add_expense', methods=['POST'])
@login_required
def add_expense():
    amount      = request.form.get('amount', '')
    category    = request.form.get('category', '')
    description = request.form.get('description', '').strip()
    exp_date    = request.form.get('date', '')

    if not all([amount, category, description, exp_date]):
        flash('All expense fields are required.', 'danger')
        return redirect(url_for('dashboard'))
    try:
        amount = float(amount)
        if amount <= 0:
            raise ValueError
    except ValueError:
        flash('Enter a valid positive amount.', 'danger')
        return redirect(url_for('dashboard'))

    expense = Expense(
        user_id=current_user.id,
        amount=amount,
        category=category,
        description=description,
        date=datetime.strptime(exp_date, '%Y-%m-%d').date()
    )
    db.session.add(expense)
    db.session.commit()
    flash('Expense added successfully!', 'success')
    return redirect(url_for('dashboard'))


@app.route('/edit_expense/<int:expense_id>', methods=['GET', 'POST'])
@login_required
def edit_expense(expense_id):
    expense = Expense.query.get_or_404(expense_id)
    if expense.user_id != current_user.id:
        flash('Unauthorized action.', 'danger')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        try:
            expense.amount      = float(request.form.get('amount', 0))
            expense.category    = request.form.get('category', '')
            expense.description = request.form.get('description', '').strip()
            expense.date        = datetime.strptime(
                request.form.get('date', ''), '%Y-%m-%d').date()
            db.session.commit()
            flash('Expense updated!', 'success')
            return redirect(url_for('dashboard'))
        except Exception:
            flash('Error updating expense.', 'danger')

    return render_template('edit_expense.html',
                           expense=expense, categories=CATEGORIES)


@app.route('/delete_expense/<int:expense_id>', methods=['POST'])
@login_required
def delete_expense(expense_id):
    expense = Expense.query.get_or_404(expense_id)
    if expense.user_id != current_user.id:
        flash('Unauthorized action.', 'danger')
        return redirect(url_for('dashboard'))
    db.session.delete(expense)
    db.session.commit()
    flash('Expense deleted.', 'success')
    return redirect(url_for('dashboard'))


# ── Income routes ──────────────────────────────────────────────────────────

@app.route('/add_income', methods=['POST'])
@login_required
def add_income():
    amount   = request.form.get('amount', '')
    source   = request.form.get('source', '').strip()
    inc_date = request.form.get('date', '')

    if not all([amount, source, inc_date]):
        flash('All income fields are required.', 'danger')
        return redirect(url_for('dashboard'))
    try:
        amount = float(amount)
        if amount <= 0:
            raise ValueError
    except ValueError:
        flash('Enter a valid positive amount.', 'danger')
        return redirect(url_for('dashboard'))

    income = Income(
        user_id=current_user.id,
        amount=amount,
        source=source,
        date=datetime.strptime(inc_date, '%Y-%m-%d').date()
    )
    db.session.add(income)
    db.session.commit()
    flash('Income added!', 'success')
    return redirect(url_for('dashboard'))


@app.route('/delete_income/<int:income_id>', methods=['POST'])
@login_required
def delete_income(income_id):
    income = Income.query.get_or_404(income_id)
    if income.user_id != current_user.id:
        flash('Unauthorized action.', 'danger')
        return redirect(url_for('dashboard'))
    db.session.delete(income)
    db.session.commit()
    flash('Income deleted.', 'success')
    return redirect(url_for('dashboard'))


# ── Chart API ──────────────────────────────────────────────────────────────

@app.route('/api/stats')
@login_required
def api_stats():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()

    # Category breakdown
    cat_totals = defaultdict(float)
    for e in expenses:
        cat_totals[e.category] += e.amount

    # Monthly (last 6 months)
    monthly = defaultdict(float)
    for e in expenses:
        key = e.date.strftime('%b %Y')
        monthly[key] += e.amount

    # Sort monthly by date
    sorted_months = sorted(monthly.keys(),
                           key=lambda x: datetime.strptime(x, '%b %Y'))[-6:]
    monthly_vals = [monthly[m] for m in sorted_months]

    return jsonify({
        'categories': list(cat_totals.keys()),
        'cat_values': list(cat_totals.values()),
        'months': sorted_months,
        'monthly_values': monthly_vals,
    })


# ── PDF Export ─────────────────────────────────────────────────────────────

@app.route('/export_pdf')
@login_required
def export_pdf():
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle,
                                    Paragraph, Spacer)
    from io import BytesIO

    expenses = (Expense.query.filter_by(user_id=current_user.id)
                .order_by(Expense.date.desc()).all())
    incomes  = (Income.query.filter_by(user_id=current_user.id).all())

    total_income   = sum(i.amount for i in incomes)
    total_expenses = sum(e.amount for e in expenses)
    balance        = total_income - total_expenses

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                            topMargin=40, bottomMargin=40,
                            leftMargin=40, rightMargin=40)
    styles = getSampleStyleSheet()
    elements = []

    # Title
    title_style = ParagraphStyle('title', fontSize=20, fontName='Helvetica-Bold',
                                 textColor=colors.HexColor('#6c63ff'),
                                 spaceAfter=6)
    elements.append(Paragraph('Expense Tracker Report', title_style))
    elements.append(Paragraph(
        f'Generated for <b>{current_user.username}</b> on {date.today().strftime("%d %b %Y")}',
        styles['Normal']))
    elements.append(Spacer(1, 16))

    # Summary
    summary_data = [
        ['Total Income', f'Rs {total_income:,.2f}'],
        ['Total Expenses', f'Rs {total_expenses:,.2f}'],
        ['Remaining Balance', f'Rs {balance:,.2f}'],
    ]
    summary_table = Table(summary_data, colWidths=[200, 150])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f0eeff')),
        ('FONTNAME',   (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE',   (0, 0), (-1, -1), 11),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1),
         [colors.HexColor('#ede9ff'), colors.HexColor('#f7f5ff'), colors.HexColor('#e8f5e9')]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 20))

    # Expense table
    elements.append(Paragraph('Expense History', styles['Heading2']))
    elements.append(Spacer(1, 8))
    if expenses:
        exp_data = [['Date', 'Category', 'Description', 'Amount']]
        for e in expenses:
            exp_data.append([
                e.date.strftime('%d %b %Y'),
                e.category,
                e.description[:40],
                f'Rs {e.amount:,.2f}'
            ])
        exp_table = Table(exp_data, colWidths=[90, 90, 220, 90])
        exp_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6c63ff')),
            ('TEXTCOLOR',  (0, 0), (-1, 0), colors.white),
            ('FONTNAME',   (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1),
             [colors.white, colors.HexColor('#f8f8ff')]),
            ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#cccccc')),
            ('PADDING', (0, 0), (-1, -1), 6),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
        ]))
        elements.append(exp_table)
    else:
        elements.append(Paragraph('No expenses recorded.', styles['Normal']))

    doc.build(elements)
    buffer.seek(0)
    response = make_response(buffer.read())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = (
        f'attachment; filename=expense_report_{current_user.username}.pdf')
    return response


# ── Main ────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
