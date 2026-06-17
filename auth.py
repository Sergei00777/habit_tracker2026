from flask import render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from models import db, User, UserSession, UserActionLog
from datetime import datetime
import re


def init_auth_routes(app):
    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if current_user.is_authenticated:
            if current_user.is_admin:
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('index'))

        if request.method == 'POST':
            username = request.form.get('username')
            password = request.form.get('password')
            remember = request.form.get('remember') == 'on'

            user = User.query.filter_by(username=username).first()

            if user and user.check_password(password):
                if not user.is_active:
                    flash('⚠️ Аккаунт заблокирован. Обратитесь к администратору.', 'danger')
                    return render_template('login.html')

                login_user(user, remember=remember)
                user.last_login = datetime.utcnow()

                # Логируем сессию
                session_log = UserSession(
                    user_id=user.id,
                    ip_address=request.remote_addr,
                    user_agent=request.headers.get('User-Agent', '')[:500]
                )
                # Логируем действие
                action_log = UserActionLog(
                    user_id=user.id,
                    action='Вход в систему',
                    page='/login'
                )
                db.session.add(session_log)
                db.session.add(action_log)
                db.session.commit()

                flash(f'✨ Добро пожаловать, {user.username}!', 'success')

                if user.is_admin:
                    return redirect(url_for('admin_dashboard'))
                return redirect(url_for('index'))
            else:
                flash('❌ Неверное имя пользователя или пароль', 'danger')

        return render_template('login.html')

    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for('index'))

        if request.method == 'POST':
            username = request.form.get('username')
            email = request.form.get('email')
            password = request.form.get('password')
            confirm_password = request.form.get('confirm_password')

            errors = []

            # Валидация
            if len(username) < 3:
                errors.append('Имя пользователя должно содержать минимум 3 символа')
            if not re.match(r'^[a-zA-Z0-9_]+$', username):
                errors.append('Имя пользователя может содержать только буквы, цифры и подчеркивание')
            if not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
                errors.append('Неверный формат email')
            if len(password) < 6:
                errors.append('Пароль должен содержать минимум 6 символов')
            if password != confirm_password:
                errors.append('Пароли не совпадают')

            if User.query.filter_by(username=username).first():
                errors.append('Пользователь с таким именем уже существует')
            if User.query.filter_by(email=email).first():
                errors.append('Пользователь с таким email уже существует')

            if errors:
                for error in errors:
                    flash(f'❌ {error}', 'danger')
                return render_template('register.html')

            # Создаём пользователя
            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()

            # Логируем регистрацию
            action_log = UserActionLog(
                user_id=user.id,
                action='Регистрация',
                page='/register'
            )
            db.session.add(action_log)
            db.session.commit()

            flash('✅ Регистрация успешна! Теперь вы можете войти.', 'success')
            return redirect(url_for('login'))

        return render_template('register.html')

    @app.route('/logout')
    @login_required
    def logout():
        # Логируем выход
        action_log = UserActionLog(
            user_id=current_user.id,
            action='Выход из системы',
            page='/logout'
        )
        db.session.add(action_log)
        db.session.commit()

        # Обновляем сессию
        last_session = UserSession.query.filter_by(user_id=current_user.id).order_by(
            UserSession.login_time.desc()).first()
        if last_session and not last_session.logout_time:
            last_session.logout_time = datetime.utcnow()
            db.session.commit()

        logout_user()
        flash('👋 Вы вышли из системы', 'info')
        return redirect(url_for('login'))

    return app