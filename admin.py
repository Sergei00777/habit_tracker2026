from flask import render_template, request, jsonify, redirect, url_for, flash
from flask_login import login_required, current_user
from functools import wraps
from models import db, User, UserSession, UserActionLog, Habit, Completion, FinanceTransaction
from datetime import datetime, timedelta

# Месяцы для шаблонов
MONTHS = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь',
          'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь']


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('⛔ Доступ запрещен. Требуются права администратора.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)

    return decorated_function


def init_admin_routes(app):
    @app.route('/admin')
    @login_required
    @admin_required
    def admin_dashboard():
        """Главная админ-панель"""
        # Статистика пользователей
        total_users = User.query.count()
        active_users = User.query.filter_by(is_active=True).count()
        blocked_users = User.query.filter_by(is_active=False).count()
        admin_users = User.query.filter_by(is_admin=True).count()

        # Статистика за сегодня
        today = datetime.utcnow().date()
        today_logins = UserSession.query.filter(
            db.func.date(UserSession.login_time) == today
        ).count()

        today_actions = UserActionLog.query.filter(
            db.func.date(UserActionLog.timestamp) == today
        ).count()

        # Статистика по привычкам
        total_habits = Habit.query.count()
        total_completions = Completion.query.filter_by(is_completed=True).count()

        # Статистика по финансам
        total_transactions = FinanceTransaction.query.count()

        # Последние действия
        recent_actions = UserActionLog.query.order_by(UserActionLog.timestamp.desc()).limit(10).all()

        # Активные сессии за последние 24 часа
        day_ago = datetime.utcnow() - timedelta(hours=24)
        active_sessions = UserSession.query.filter(UserSession.login_time > day_ago).count()

        # Регистрации по дням (последние 7 дней)
        reg_by_day = []
        for i in range(6, -1, -1):
            day = datetime.utcnow().date() - timedelta(days=i)
            count = User.query.filter(db.func.date(User.created_at) == day).count()
            reg_by_day.append({'date': day.strftime('%d.%m'), 'count': count})

        return render_template('admin/dashboard.html', months=MONTHS,
                               total_users=total_users, active_users=active_users, blocked_users=blocked_users,
                               admin_users=admin_users,
                               today_logins=today_logins, today_actions=today_actions,
                               total_habits=total_habits, total_completions=total_completions,
                               total_transactions=total_transactions, active_sessions=active_sessions,
                               recent_actions=recent_actions, reg_by_day=reg_by_day
                               )

    @app.route('/admin/users')
    @login_required
    @admin_required
    def admin_users():
        """Управление пользователями"""
        users = User.query.order_by(User.created_at.desc()).all()
        return render_template('admin/users.html', months=MONTHS, users=users)

    @app.route('/admin/user/<int:user_id>/toggle')
    @login_required
    @admin_required
    def admin_toggle_user(user_id):
        """Блокировка/разблокировка пользователя"""
        user = User.query.get_or_404(user_id)
        if user.id == current_user.id:
            flash('❌ Нельзя заблокировать самого себя', 'danger')
            return redirect(url_for('admin_users'))

        user.is_active = not user.is_active
        db.session.commit()

        action_log = UserActionLog(
            user_id=current_user.id,
            action=f"{'🔓 Разблокировал' if user.is_active else '🔒 Заблокировал'} пользователя {user.username}",
            page='/admin/users'
        )
        db.session.add(action_log)
        db.session.commit()

        flash(f'✅ Пользователь {user.username} {"разблокирован" if user.is_active else "заблокирован"}', 'success')
        return redirect(url_for('admin_users'))

    @app.route('/admin/user/<int:user_id>/make_admin')
    @login_required
    @admin_required
    def admin_make_admin(user_id):
        """Назначить/снять права администратора"""
        user = User.query.get_or_404(user_id)
        if user.id == current_user.id:
            flash('❌ Нельзя изменить свои права', 'danger')
            return redirect(url_for('admin_users'))

        user.is_admin = not user.is_admin
        db.session.commit()

        action_log = UserActionLog(
            user_id=current_user.id,
            action=f"{'👑 Назначил админом' if user.is_admin else '🗑️ Снял админа'} пользователя {user.username}",
            page='/admin/users'
        )
        db.session.add(action_log)
        db.session.commit()

        flash(f'✅ Права администратора {"даны" if user.is_admin else "забраны"} у {user.username}', 'success')
        return redirect(url_for('admin_users'))

    @app.route('/admin/user/<int:user_id>/delete')
    @login_required
    @admin_required
    def admin_delete_user(user_id):
        """Полное удаление пользователя и всех его данных"""
        user = User.query.get_or_404(user_id)
        if user.id == current_user.id:
            flash('❌ Нельзя удалить самого себя', 'danger')
            return redirect(url_for('admin_users'))

        username = user.username

        # Удаляем все связанные данные
        Habit.query.filter_by(user_id=user.id).delete()
        WeeklyTask.query.filter_by(user_id=user.id).delete()
        WeeklyHabit.query.filter_by(user_id=user.id).delete()
        WeeklyHabitCompletion.query.filter_by(user_id=user.id).delete()
        WeeklyNote.query.filter_by(user_id=user.id).delete()
        FinanceCategory.query.filter_by(user_id=user.id).delete()
        FinanceTransaction.query.filter_by(user_id=user.id).delete()
        FinanceMonthlyPlan.query.filter_by(user_id=user.id).delete()
        FinanceSaving.query.filter_by(user_id=user.id).delete()
        UserSession.query.filter_by(user_id=user.id).delete()
        UserActionLog.query.filter_by(user_id=user.id).delete()

        db.session.delete(user)
        db.session.commit()

        flash(f'✅ Пользователь {username} полностью удален', 'success')
        return redirect(url_for('admin_users'))

    @app.route('/admin/user/<int:user_id>/data')
    @login_required
    @admin_required
    def admin_user_data(user_id):
        """Просмотр всех данных пользователя"""
        user = User.query.get_or_404(user_id)

        habits = Habit.query.filter_by(user_id=user_id).all()
        completions = Completion.query.filter_by(user_id=user_id, is_completed=True).count()
        transactions = FinanceTransaction.query.filter_by(user_id=user_id).count()
        sessions = UserSession.query.filter_by(user_id=user_id).count()
        actions = UserActionLog.query.filter_by(user_id=user_id).count()

        return render_template('admin/user_data.html', months=MONTHS,
                               user=user, habits=habits, completions=completions,
                               transactions=transactions, sessions=sessions, actions=actions
                               )

    @app.route('/admin/stats')
    @login_required
    @admin_required
    def admin_stats():
        """Статистика по сайту"""
        # Регистрации по месяцам (последние 6)
        reg_monthly = []
        for i in range(5, -1, -1):
            month_date = datetime.utcnow().replace(day=1) - timedelta(days=30 * i)
            count = User.query.filter(
                db.extract('year', User.created_at) == month_date.year,
                db.extract('month', User.created_at) == month_date.month
            ).count()
            reg_monthly.append({'month': month_date.strftime('%B'), 'count': count})

        # Активность по дням (последние 14 дней)
        activity_daily = []
        for i in range(13, -1, -1):
            day = datetime.utcnow().date() - timedelta(days=i)
            count = UserActionLog.query.filter(db.func.date(UserActionLog.timestamp) == day).count()
            activity_daily.append({'date': day.strftime('%d.%m'), 'count': count})

        # Популярные страницы
        page_stats = db.session.query(
            UserActionLog.page,
            db.func.count(UserActionLog.id)
        ).group_by(UserActionLog.page).order_by(db.func.count(UserActionLog.id).desc()).limit(10).all()

        return render_template('admin/stats.html', months=MONTHS,
                               reg_monthly=reg_monthly, activity_daily=activity_daily, page_stats=page_stats
                               )

    @app.route('/admin/logs')
    @login_required
    @admin_required
    def admin_logs():
        """Логи действий пользователей"""
        logs = UserActionLog.query.order_by(UserActionLog.timestamp.desc()).limit(200).all()
        return render_template('admin/logs.html', months=MONTHS, logs=logs)

    return app