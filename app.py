from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
from flask_login import LoginManager, login_required, current_user
from datetime import datetime, date, timedelta
import calendar
import json

# Импортируем модели
from models import (
    db, User, Habit, MonthlyGoal, Completion, MonthGoalText, DailyGoal,
    WeeklyTask, WeeklyHabit, WeeklyHabitCompletion, WeeklyNote,
    FinanceCategory, FinanceTransaction, FinanceMonthlyPlan, FinanceSaving,
    UserSession, UserActionLog,
    ShopCategory, ShopItem, UserPurchase, UserWishlist
)

# Импортируем модули приложения
from auth import init_auth_routes
from admin import init_admin_routes
from gamification import (
    init_achievements, get_user_gamification_data,
    add_xp, add_coins, update_streak, update_habit_completion_count,
    check_and_unlock_achievements
)
from shop import init_shop_routes, init_shop_items

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///habits.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = 'luxury-habit-tracker-2026-secret-key'

# Инициализация БД
db.init_app(app)

# Инициализация LoginManager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = '🔐 Пожалуйста, войдите в систему'
login_manager.login_message_category = 'warning'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# Создаём таблицы и админа
with app.app_context():
    db.create_all()

    # Создаём админа (Сергей)
    admin = User.query.filter_by(username='Сергей').first()
    if not admin:
        admin = User(
            username='Сергей',
            email='admin@habittrack.ru',
            is_admin=True,
            is_active=True
        )
        admin.set_password('336996ZZz!')
        db.session.add(admin)
        db.session.commit()
        print("✅ Администратор Сергей создан")

    # Создаём стандартные категории финансов для админа
    if FinanceCategory.query.count() == 0:
        default_categories = [
            # Поступления
            ('Зарплата', 'income'), ('Фриланс', 'income'), ('Бизнес / Дивиденды', 'income'),
            ('Пассивный доход', 'income'), ('Подарки и переводы', 'income'), ('Продажа вещей', 'income'),
            ('Стипендия / Грант', 'income'), ('Социальные выплаты', 'income'), ('Прочие поступления', 'income'),
            # Платежи
            ('Жилые', 'payment'), ('Связь и интернет', 'payment'), ('Страхование', 'payment'),
            ('Абонементы', 'payment'), ('Подписки', 'payment'),
            # Расходы
            ('Жилые расходы', 'expense'), ('Семейные расходы', 'expense'), ('Личные расходы', 'expense'),
            ('Транспорт', 'expense'), ('Еда и напитки', 'expense'), ('Автомобиль', 'expense'),
            ('Развлечения и отдых', 'expense'), ('Покупки и вещи', 'expense'), ('Маркетплейсы', 'expense'),
            ('Образование и развитие', 'expense'), ('Здоровье', 'expense'),
            # Долги
            ('Кредиты', 'debt'), ('Долги', 'debt'), ('Кредитные карты', 'debt'),
            ('Ипотека', 'debt'), ('Задолженности', 'debt')
        ]
        for name, cat_type in default_categories:
            db.session.add(FinanceCategory(user_id=admin.id, name=name, type=cat_type))
        db.session.commit()

    # Инициализация достижений
    init_achievements()

    # Инициализация магазина
    init_shop_items()

    print("✅ База данных готова")

MONTHS = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь',
          'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь']
DAYS = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье']

# Передаём MONTHS в конфиг для доступа из других модулей
app.config['MONTHS'] = MONTHS

# Инициализация маршрутов
init_auth_routes(app)
init_admin_routes(app)
init_shop_routes(app)


# ========== ОСНОВНЫЕ МАРШРУТЫ ==========

@app.route('/')
@login_required
def index():
    habits = Habit.query.filter_by(user_id=current_user.id).all()
    total_completions = Completion.query.filter_by(user_id=current_user.id, is_completed=True).count()

    monthly_data = []
    for month in range(1, 13):
        month_completions = Completion.query.filter(
            Completion.user_id == current_user.id,
            db.extract('month', Completion.completion_date) == month,
            db.extract('year', Completion.completion_date) == 2026,
            Completion.is_completed == True
        ).count()
        monthly_data.append({'month': MONTHS[month - 1], 'count': month_completions})

    return render_template('index.html', habits=habits, months=MONTHS,
                           total_completions=total_completions, monthly_data=json.dumps(monthly_data))


@app.route('/month/<int:month_id>')
@login_required
def month_view(month_id):
    if month_id < 1 or month_id > 12: month_id = 1
    month_name = MONTHS[month_id - 1]
    habits = Habit.query.filter_by(user_id=current_user.id).all()

    month_stats = []
    for habit in habits:
        completed = Completion.query.filter(
            Completion.user_id == current_user.id,
            Completion.habit_id == habit.id,
            db.extract('month', Completion.completion_date) == month_id,
            db.extract('year', Completion.completion_date) == 2026,
            Completion.is_completed == True
        ).count()
        goal = MonthlyGoal.query.filter_by(user_id=current_user.id, habit_id=habit.id, month=month_id,
                                           year=2026).first()
        target = goal.target_count if goal else 0
        progress = round((completed / target * 100), 1) if target > 0 else 0
        month_stats.append(
            {'habit_id': habit.id, 'habit': habit.name, 'completed': completed, 'target': target, 'progress': progress})

    month_goal_obj = MonthGoalText.query.filter_by(user_id=current_user.id, month=month_id, year=2026).first()
    month_goal = month_goal_obj.goal_text if month_goal_obj else ''
    days_in_month = calendar.monthrange(2026, month_id)[1]

    completions = {}
    for habit in habits:
        for day in range(1, days_in_month + 1):
            completion = Completion.query.filter_by(user_id=current_user.id, habit_id=habit.id,
                                                    completion_date=date(2026, month_id, day)).first()
            completions[f"{habit.id}_{day}"] = completion.is_completed if completion else False

    daily_goals = DailyGoal.query.filter_by(user_id=current_user.id, month=month_id, year=2026).all()
    daily_goals_dict = {g.day: g.goal_text for g in daily_goals}
    avg_progress = sum(s['progress'] for s in month_stats) / len(month_stats) if month_stats else 0

    return render_template('month.html', month_id=month_id, month_name=month_name, months=MONTHS,
                           month_stats=month_stats, avg_progress=round(avg_progress, 1),
                           days_in_month=days_in_month, current_year=2026,
                           month_goal=month_goal, habits=habits, completions=completions,
                           daily_goals=json.dumps(daily_goals_dict))


# ========== МАРШРУТЫ ДЛЯ НЕДЕЛЬНОГО ПЛАНЕРА ==========

@app.route('/weekly')
@login_required
def weekly_planner():
    date_str = request.args.get('date', '')
    if date_str:
        week_start = datetime.strptime(date_str, '%Y-%m-%d').date()
    else:
        today = date.today()
        week_start = today - timedelta(days=today.weekday())

    tasks = {}
    for day in range(7):
        tasks[day] = WeeklyTask.query.filter_by(user_id=current_user.id, week_start=week_start,
                                                day_of_week=day).order_by(WeeklyTask.order_index).all()

    weekly_habits = WeeklyHabit.query.filter_by(user_id=current_user.id).order_by(WeeklyHabit.order_index).all()

    habit_completions = {}
    for habit in weekly_habits:
        for day in range(7):
            completion = WeeklyHabitCompletion.query.filter_by(
                user_id=current_user.id, habit_id=habit.id, week_start=week_start, day_of_week=day
            ).first()
            habit_completions[f"{habit.id}_{day}"] = completion.is_completed if completion else False

    notes = WeeklyNote.query.filter_by(user_id=current_user.id, week_start=week_start, note_type='note').order_by(
        WeeklyNote.order_index).all()
    improves = WeeklyNote.query.filter_by(user_id=current_user.id, week_start=week_start, note_type='improve').order_by(
        WeeklyNote.order_index).all()
    gratitudes = WeeklyNote.query.filter_by(user_id=current_user.id, week_start=week_start,
                                            note_type='grateful').order_by(WeeklyNote.order_index).all()

    day_progress = []
    for day in range(7):
        day_tasks = WeeklyTask.query.filter_by(user_id=current_user.id, week_start=week_start, day_of_week=day).all()
        if day_tasks:
            completed = sum(1 for t in day_tasks if t.is_completed)
            progress = round(completed / len(day_tasks) * 100)
        else:
            progress = 0
        day_progress.append(progress)

    all_tasks = WeeklyTask.query.filter_by(user_id=current_user.id, week_start=week_start).all()
    total_progress = 0
    if all_tasks:
        completed = sum(1 for t in all_tasks if t.is_completed)
        total_progress = round(completed / len(all_tasks) * 100)

    week_dates = [(week_start + timedelta(days=i)).strftime('%d.%m.%Y') for i in range(7)]

    return render_template('weekly_planner.html', months=MONTHS,
                           week_start=week_start, week_dates=week_dates, days=DAYS,
                           tasks=tasks, weekly_habits=weekly_habits,
                           habit_completions=habit_completions, notes=notes,
                           improves=improves, gratitudes=gratitudes,
                           day_progress=day_progress, total_progress=total_progress)


@app.route('/weekly/copy')
@login_required
def weekly_planner_copy():
    return render_template('weekly_planner_old.html', months=MONTHS, days=DAYS)


# ========== МАРШРУТЫ ДЛЯ ФИНАНСОВ ==========

@app.route('/finance')
@login_required
def finance_dashboard():
    year = request.args.get('year', date.today().year, type=int)
    month = request.args.get('month', date.today().month, type=int)

    income_actual = db.session.query(db.func.sum(FinanceTransaction.amount)).filter(
        FinanceTransaction.user_id == current_user.id,
        FinanceTransaction.type == 'income',
        db.extract('year', FinanceTransaction.date) == year,
        db.extract('month', FinanceTransaction.date) == month
    ).scalar() or 0

    payment_actual = db.session.query(db.func.sum(FinanceTransaction.amount)).filter(
        FinanceTransaction.user_id == current_user.id,
        FinanceTransaction.type == 'payment',
        db.extract('year', FinanceTransaction.date) == year,
        db.extract('month', FinanceTransaction.date) == month
    ).scalar() or 0

    expense_actual = db.session.query(db.func.sum(FinanceTransaction.amount)).filter(
        FinanceTransaction.user_id == current_user.id,
        FinanceTransaction.type == 'expense',
        db.extract('year', FinanceTransaction.date) == year,
        db.extract('month', FinanceTransaction.date) == month
    ).scalar() or 0

    debt_actual = db.session.query(db.func.sum(FinanceTransaction.amount)).filter(
        FinanceTransaction.user_id == current_user.id,
        FinanceTransaction.type == 'debt',
        db.extract('year', FinanceTransaction.date) == year,
        db.extract('month', FinanceTransaction.date) == month
    ).scalar() or 0

    income_plan = db.session.query(db.func.sum(FinanceMonthlyPlan.plan_amount)).filter(
        FinanceMonthlyPlan.user_id == current_user.id,
        FinanceMonthlyPlan.year == year, FinanceMonthlyPlan.month == month,
        FinanceMonthlyPlan.type == 'income'
    ).scalar() or 0

    payment_plan = db.session.query(db.func.sum(FinanceMonthlyPlan.plan_amount)).filter(
        FinanceMonthlyPlan.user_id == current_user.id,
        FinanceMonthlyPlan.year == year, FinanceMonthlyPlan.month == month,
        FinanceMonthlyPlan.type == 'payment'
    ).scalar() or 0

    expense_plan = db.session.query(db.func.sum(FinanceMonthlyPlan.plan_amount)).filter(
        FinanceMonthlyPlan.user_id == current_user.id,
        FinanceMonthlyPlan.year == year, FinanceMonthlyPlan.month == month,
        FinanceMonthlyPlan.type == 'expense'
    ).scalar() or 0

    debt_plan = db.session.query(db.func.sum(FinanceMonthlyPlan.plan_amount)).filter(
        FinanceMonthlyPlan.user_id == current_user.id,
        FinanceMonthlyPlan.year == year, FinanceMonthlyPlan.month == month,
        FinanceMonthlyPlan.type == 'debt'
    ).scalar() or 0

    balance = income_actual - payment_actual - expense_actual - debt_actual

    categories = FinanceCategory.query.filter_by(user_id=current_user.id).all()
    category_data = []
    for cat in categories:
        actual = db.session.query(db.func.sum(FinanceTransaction.amount)).filter(
            FinanceTransaction.user_id == current_user.id,
            FinanceTransaction.category_id == cat.id,
            db.extract('year', FinanceTransaction.date) == year,
            db.extract('month', FinanceTransaction.date) == month
        ).scalar() or 0
        category_data.append({'id': cat.id, 'name': cat.name, 'type': cat.type, 'actual': actual})

    return render_template('finance/dashboard.html', months=MONTHS,
                           year=year, month=month, month_name=MONTHS[month - 1],
                           income_actual=income_actual, income_plan=income_plan,
                           payment_actual=payment_actual, payment_plan=payment_plan,
                           expense_actual=expense_actual, expense_plan=expense_plan,
                           debt_actual=debt_actual, debt_plan=debt_plan,
                           balance=balance, categories=category_data)


@app.route('/finance/monthly')
@login_required
def finance_monthly():
    year = request.args.get('year', date.today().year, type=int)
    month = request.args.get('month', date.today().month, type=int)

    categories = FinanceCategory.query.filter_by(user_id=current_user.id).all()
    categories_list = [{'id': c.id, 'name': c.name, 'type': c.type} for c in categories]

    payments = FinanceTransaction.query.filter(
        FinanceTransaction.user_id == current_user.id,
        FinanceTransaction.type == 'payment',
        db.extract('year', FinanceTransaction.date) == year,
        db.extract('month', FinanceTransaction.date) == month
    ).all()

    expenses = FinanceTransaction.query.filter(
        FinanceTransaction.user_id == current_user.id,
        FinanceTransaction.type == 'expense',
        db.extract('year', FinanceTransaction.date) == year,
        db.extract('month', FinanceTransaction.date) == month
    ).all()

    debts = FinanceTransaction.query.filter(
        FinanceTransaction.user_id == current_user.id,
        FinanceTransaction.type == 'debt',
        db.extract('year', FinanceTransaction.date) == year,
        db.extract('month', FinanceTransaction.date) == month
    ).all()

    incomes = FinanceTransaction.query.filter(
        FinanceTransaction.user_id == current_user.id,
        FinanceTransaction.type == 'income',
        db.extract('year', FinanceTransaction.date) == year,
        db.extract('month', FinanceTransaction.date) == month
    ).all()

    return render_template('finance/monthly.html', months=MONTHS,
                           year=year, month=month, month_name=MONTHS[month - 1],
                           payments=payments, expenses=expenses, debts=debts, incomes=incomes,
                           categories=categories_list)


@app.route('/finance/yearly')
@login_required
def finance_yearly():
    year = request.args.get('year', date.today().year, type=int)

    monthly_data = []
    for month in range(1, 13):
        income = db.session.query(db.func.sum(FinanceTransaction.amount)).filter(
            FinanceTransaction.user_id == current_user.id,
            FinanceTransaction.type == 'income',
            db.extract('year', FinanceTransaction.date) == year,
            db.extract('month', FinanceTransaction.date) == month
        ).scalar() or 0

        expense = db.session.query(db.func.sum(FinanceTransaction.amount)).filter(
            FinanceTransaction.user_id == current_user.id,
            FinanceTransaction.type == 'expense',
            db.extract('year', FinanceTransaction.date) == year,
            db.extract('month', FinanceTransaction.date) == month
        ).scalar() or 0

        payment = db.session.query(db.func.sum(FinanceTransaction.amount)).filter(
            FinanceTransaction.user_id == current_user.id,
            FinanceTransaction.type == 'payment',
            db.extract('year', FinanceTransaction.date) == year,
            db.extract('month', FinanceTransaction.date) == month
        ).scalar() or 0

        debt = db.session.query(db.func.sum(FinanceTransaction.amount)).filter(
            FinanceTransaction.user_id == current_user.id,
            FinanceTransaction.type == 'debt',
            db.extract('year', FinanceTransaction.date) == year,
            db.extract('month', FinanceTransaction.date) == month
        ).scalar() or 0

        monthly_data.append(
            {'month': MONTHS[month - 1], 'income': income, 'expense': expense, 'payment': payment, 'debt': debt})

    return render_template('finance/yearly.html', months=MONTHS, year=year, monthly_data=monthly_data)


@app.route('/finance/daily')
@login_required
def finance_daily():
    year = request.args.get('year', date.today().year, type=int)
    month = request.args.get('month', date.today().month, type=int)

    transactions = FinanceTransaction.query.filter(
        FinanceTransaction.user_id == current_user.id,
        db.extract('year', FinanceTransaction.date) == year,
        db.extract('month', FinanceTransaction.date) == month
    ).order_by(FinanceTransaction.date).all()

    categories = {c.id: c.name for c in FinanceCategory.query.filter_by(user_id=current_user.id).all()}

    return render_template('finance/daily.html', months=MONTHS,
                           year=year, month=month, month_name=MONTHS[month - 1],
                           transactions=transactions, categories=categories)


@app.route('/finance/charts')
@login_required
def finance_charts():
    year = request.args.get('year', date.today().year, type=int)

    monthly_data = []
    for month in range(1, 13):
        income = db.session.query(db.func.sum(FinanceTransaction.amount)).filter(
            FinanceTransaction.user_id == current_user.id,
            FinanceTransaction.type == 'income',
            db.extract('year', FinanceTransaction.date) == year,
            db.extract('month', FinanceTransaction.date) == month
        ).scalar() or 0

        expense = db.session.query(db.func.sum(FinanceTransaction.amount)).filter(
            FinanceTransaction.user_id == current_user.id,
            FinanceTransaction.type == 'expense',
            db.extract('year', FinanceTransaction.date) == year,
            db.extract('month', FinanceTransaction.date) == month
        ).scalar() or 0

        payment = db.session.query(db.func.sum(FinanceTransaction.amount)).filter(
            FinanceTransaction.user_id == current_user.id,
            FinanceTransaction.type == 'payment',
            db.extract('year', FinanceTransaction.date) == year,
            db.extract('month', FinanceTransaction.date) == month
        ).scalar() or 0

        debt = db.session.query(db.func.sum(FinanceTransaction.amount)).filter(
            FinanceTransaction.user_id == current_user.id,
            FinanceTransaction.type == 'debt',
            db.extract('year', FinanceTransaction.date) == year,
            db.extract('month', FinanceTransaction.date) == month
        ).scalar() or 0

        monthly_data.append({'income': income, 'expense': expense, 'payment': payment, 'debt': debt})

    expense_by_category = []
    categories = FinanceCategory.query.filter_by(user_id=current_user.id, type='expense').all()
    for cat in categories:
        total = db.session.query(db.func.sum(FinanceTransaction.amount)).filter(
            FinanceTransaction.user_id == current_user.id,
            FinanceTransaction.category_id == cat.id,
            db.extract('year', FinanceTransaction.date) == year
        ).scalar() or 0
        if total > 0:
            expense_by_category.append({'name': cat.name, 'amount': total})

    income_by_category = []
    income_cats = FinanceCategory.query.filter_by(user_id=current_user.id, type='income').all()
    for cat in income_cats:
        total = db.session.query(db.func.sum(FinanceTransaction.amount)).filter(
            FinanceTransaction.user_id == current_user.id,
            FinanceTransaction.category_id == cat.id,
            db.extract('year', FinanceTransaction.date) == year
        ).scalar() or 0
        if total > 0:
            income_by_category.append({'name': cat.name, 'amount': total})

    return render_template('finance/charts.html', months=MONTHS, year=year,
                           monthly_data=json.dumps(monthly_data),
                           expense_by_category=json.dumps(expense_by_category),
                           income_by_category=json.dumps(income_by_category))


# ========== ГЕЙМИФИКАЦИЯ ==========

@app.route('/gamification')
@login_required
def gamification_page():
    """Страница с достижениями и наградами"""
    data = get_user_gamification_data(current_user.id)
    return render_template('gamification.html', months=MONTHS, data=data)


@app.route('/api/gamification/data')
@login_required
def api_gamification_data():
    """API для получения данных геймификации"""
    data = get_user_gamification_data(current_user.id)
    return jsonify(data)


# ========== API ДЛЯ ПРИВЫЧЕК (С ГЕЙМИФИКАЦИЕЙ) ==========

@app.route('/api/habit/add', methods=['POST'])
@login_required
def add_habit():
    data = request.json
    name = data.get('name')
    if not name: return jsonify({'success': False, 'error': 'Название обязательно'})
    if Habit.query.filter_by(user_id=current_user.id, name=name).first():
        return jsonify({'success': False, 'error': 'Такая привычка уже есть'})
    habit = Habit(user_id=current_user.id, name=name, category=data.get('category', 'Обычная'))
    db.session.add(habit)
    db.session.commit()
    return jsonify({'success': True, 'habit_id': habit.id})


@app.route('/api/habit/delete/<int:habit_id>', methods=['DELETE'])
@login_required
def delete_habit(habit_id):
    habit = Habit.query.filter_by(id=habit_id, user_id=current_user.id).first()
    if habit:
        db.session.delete(habit)
        db.session.commit()
        return jsonify({'success': True})
    return jsonify({'success': False})


@app.route('/api/habit/update_target', methods=['POST'])
@login_required
def update_target():
    data = request.json
    goal = MonthlyGoal.query.filter_by(user_id=current_user.id, habit_id=data['habit_id'], month=data['month'],
                                       year=2026).first()
    if goal:
        goal.target_count = data['target']
    else:
        goal = MonthlyGoal(user_id=current_user.id, habit_id=data['habit_id'], month=data['month'], year=2026,
                           target_count=data['target'])
    db.session.add(goal)
    db.session.commit()
    return jsonify({'success': True})


@app.route('/api/habit/toggle', methods=['POST'])
@login_required
def toggle_habit():
    data = request.json
    completion_date = datetime.strptime(data['date'], '%Y-%m-%d').date()
    completion = Completion.query.filter_by(user_id=current_user.id, habit_id=data['habit_id'],
                                            completion_date=completion_date).first()

    was_completed = completion.is_completed if completion else False

    if completion:
        completion.is_completed = not completion.is_completed
    else:
        completion = Completion(user_id=current_user.id, habit_id=data['habit_id'], completion_date=completion_date,
                                is_completed=True)
        db.session.add(completion)

    db.session.commit()

    # Если отметили выполнение (а не сняли) - начисляем опыт и проверяем достижения
    if not was_completed and completion.is_completed:
        update_habit_completion_count(current_user.id)
        streak_bonus = update_streak(current_user.id)
        check_and_unlock_achievements(current_user.id)

        if streak_bonus:
            flash(streak_bonus, 'success')

    return jsonify({'success': True})


@app.route('/api/month/goal', methods=['POST'])
@login_required
def save_month_goal():
    data = request.json
    goal = MonthGoalText.query.filter_by(user_id=current_user.id, month=data['month'], year=2026).first()
    if goal:
        goal.goal_text = data['goal_text']
    else:
        goal = MonthGoalText(user_id=current_user.id, month=data['month'], year=2026, goal_text=data['goal_text'])
    db.session.add(goal)
    db.session.commit()
    return jsonify({'success': True})


@app.route('/api/daily/goal', methods=['POST'])
@login_required
def save_daily_goal():
    data = request.json
    goal = DailyGoal.query.filter_by(user_id=current_user.id, month=data['month'], day=data['day'], year=2026).first()
    if goal:
        goal.goal_text = data['goal_text']
    else:
        goal = DailyGoal(user_id=current_user.id, month=data['month'], day=data['day'], year=2026,
                         goal_text=data['goal_text'])
    db.session.add(goal)
    db.session.commit()
    return jsonify({'success': True})


# ========== API ДЛЯ НЕДЕЛЬНОГО ПЛАНЕРА ==========

@app.route('/api/weekly/task/add', methods=['POST'])
@login_required
def add_weekly_task():
    data = request.json
    week_start = datetime.strptime(data['week_start'], '%Y-%m-%d').date()
    task = WeeklyTask(user_id=current_user.id, week_start=week_start, day_of_week=data['day_of_week'],
                      task_text=data['task_text'])
    db.session.add(task)
    db.session.commit()
    return jsonify({'success': True})


@app.route('/api/weekly/task/delete/<int:task_id>', methods=['DELETE'])
@login_required
def delete_weekly_task(task_id):
    task = WeeklyTask.query.filter_by(id=task_id, user_id=current_user.id).first()
    if task:
        db.session.delete(task)
        db.session.commit()
        return jsonify({'success': True})
    return jsonify({'success': False})


@app.route('/api/weekly/task/toggle/<int:task_id>', methods=['POST'])
@login_required
def toggle_weekly_task(task_id):
    task = WeeklyTask.query.filter_by(id=task_id, user_id=current_user.id).first()
    if task:
        task.is_completed = not task.is_completed
        db.session.commit()
        return jsonify({'success': True})
    return jsonify({'success': False})


@app.route('/api/weekly/habit/add', methods=['POST'])
@login_required
def add_weekly_habit():
    data = request.json
    habit = WeeklyHabit(user_id=current_user.id, name=data['name'])
    db.session.add(habit)
    db.session.commit()
    return jsonify({'success': True})


@app.route('/api/weekly/habit/toggle', methods=['POST'])
@login_required
def toggle_weekly_habit():
    data = request.json
    week_start = datetime.strptime(data['week_start'], '%Y-%m-%d').date()
    completion = WeeklyHabitCompletion.query.filter_by(
        user_id=current_user.id, habit_id=data['habit_id'], week_start=week_start, day_of_week=data['day_of_week']
    ).first()
    if completion:
        completion.is_completed = not completion.is_completed
    else:
        completion = WeeklyHabitCompletion(
            user_id=current_user.id, habit_id=data['habit_id'], week_start=week_start,
            day_of_week=data['day_of_week'], is_completed=True
        )
        db.session.add(completion)
    db.session.commit()
    return jsonify({'success': True})


@app.route('/api/weekly/note/add', methods=['POST'])
@login_required
def add_weekly_note():
    data = request.json
    week_start = datetime.strptime(data['week_start'], '%Y-%m-%d').date()
    note = WeeklyNote(user_id=current_user.id, week_start=week_start, note_type=data['note_type'],
                      content=data['content'])
    db.session.add(note)
    db.session.commit()
    return jsonify({'success': True})


@app.route('/api/weekly/note/delete/<int:note_id>', methods=['DELETE'])
@login_required
def delete_weekly_note(note_id):
    note = WeeklyNote.query.filter_by(id=note_id, user_id=current_user.id).first()
    if note:
        db.session.delete(note)
        db.session.commit()
        return jsonify({'success': True})
    return jsonify({'success': False})


# ========== API ДЛЯ ФИНАНСОВ ==========

@app.route('/api/finance/transaction/add', methods=['POST'])
@login_required
def add_finance_transaction():
    data = request.json
    transaction = FinanceTransaction(
        user_id=current_user.id,
        date=datetime.strptime(data['date'], '%Y-%m-%d').date(),
        category_id=data['category_id'],
        type=data['type'],
        amount=data['amount'],
        plan_amount=data.get('plan_amount', 0),
        note=data.get('note', '')
    )
    db.session.add(transaction)
    db.session.commit()
    return jsonify({'success': True, 'id': transaction.id})


@app.route('/api/finance/transaction/delete/<int:trans_id>', methods=['DELETE'])
@login_required
def delete_finance_transaction(trans_id):
    trans = FinanceTransaction.query.filter_by(id=trans_id, user_id=current_user.id).first()
    if trans:
        db.session.delete(trans)
        db.session.commit()
        return jsonify({'success': True})
    return jsonify({'success': False})


@app.route('/api/finance/categories')
@login_required
def get_finance_categories():
    categories = FinanceCategory.query.filter_by(user_id=current_user.id).all()
    return jsonify([{'id': c.id, 'name': c.name, 'type': c.type} for c in categories])

@app.route('/test-shop')
@login_required
def test_shop():
    """Тестовая страница для проверки магазина"""
    categories = ShopCategory.query.order_by(ShopCategory.order_index).all()
    items = ShopItem.query.all()
    return render_template('test_shop.html', categories=categories, items=items)




@app.route('/help')
@login_required
def help_page():
    """Страница справки и информации о программе"""
    return render_template('help.html', months=MONTHS)


if __name__ == '__main__':
    app.run(debug=True, port=5000)