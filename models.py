from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime, date
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


# ============================================================
# МОДЕЛИ ПОЛЬЗОВАТЕЛЕЙ И АВТОРИЗАЦИИ
# ============================================================

class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'is_active': self.is_active,
            'is_admin': self.is_admin,
            'created_at': self.created_at.strftime('%d.%m.%Y %H:%M') if self.created_at else '',
            'last_login': self.last_login.strftime('%d.%m.%Y %H:%M') if self.last_login else 'Никогда'
        }


class UserSession(db.Model):
    __tablename__ = 'user_sessions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    ip_address = db.Column(db.String(50))
    user_agent = db.Column(db.String(500))
    login_time = db.Column(db.DateTime, default=datetime.utcnow)
    logout_time = db.Column(db.DateTime)

    user = db.relationship('User', backref='sessions')


class UserActionLog(db.Model):
    __tablename__ = 'user_action_logs'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    action = db.Column(db.String(200))
    page = db.Column(db.String(200))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='actions')


# ============================================================
# МОДЕЛИ ПРИВЫЧЕК (с привязкой к пользователю)
# ============================================================

class Habit(db.Model):
    __tablename__ = 'habits'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), default='Обычная')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='habits')
    monthly_goals = db.relationship('MonthlyGoal', backref='habit', lazy=True, cascade='all, delete-orphan')
    completions = db.relationship('Completion', backref='habit', lazy=True, cascade='all, delete-orphan')


class MonthlyGoal(db.Model):
    __tablename__ = 'monthly_goals'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    habit_id = db.Column(db.Integer, db.ForeignKey('habits.id'), nullable=False)
    month = db.Column(db.Integer, nullable=False)
    year = db.Column(db.Integer, default=2026)
    target_count = db.Column(db.Integer, default=0)

    user = db.relationship('User', backref='monthly_goals')


class Completion(db.Model):
    __tablename__ = 'completions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    habit_id = db.Column(db.Integer, db.ForeignKey('habits.id'), nullable=False)
    completion_date = db.Column(db.Date, nullable=False)
    is_completed = db.Column(db.Boolean, default=False)

    user = db.relationship('User', backref='completions')

    __table_args__ = (db.UniqueConstraint('user_id', 'habit_id', 'completion_date', name='unique_user_habit_date'),)


class MonthGoalText(db.Model):
    __tablename__ = 'month_goals_text'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    month = db.Column(db.Integer, nullable=False)
    year = db.Column(db.Integer, default=2026)
    goal_text = db.Column(db.Text, default='')

    user = db.relationship('User', backref='month_goals_text')

    @staticmethod
    def get_questions():
        return [
            "Что именно я хочу улучшить в этом месяце?",
            "Как эта цель приблизит меня к моим глобальным привычкам?",
            "Что я почувствую, когда достигну этого результата?"
        ]


class DailyGoal(db.Model):
    __tablename__ = 'daily_goals'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    month = db.Column(db.Integer, nullable=False)
    day = db.Column(db.Integer, nullable=False)
    year = db.Column(db.Integer, default=2026)
    goal_text = db.Column(db.Text, default='')

    user = db.relationship('User', backref='daily_goals')


# ============================================================
# МОДЕЛИ НЕДЕЛЬНОГО ПЛАНЕРА (с привязкой к пользователю)
# ============================================================

class WeeklyTask(db.Model):
    __tablename__ = 'weekly_tasks'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    week_start = db.Column(db.Date, nullable=False)
    day_of_week = db.Column(db.Integer, nullable=False)
    task_text = db.Column(db.Text, default='')
    is_completed = db.Column(db.Boolean, default=False)
    order_index = db.Column(db.Integer, default=0)

    user = db.relationship('User', backref='weekly_tasks')


class WeeklyHabit(db.Model):
    __tablename__ = 'weekly_habits'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    order_index = db.Column(db.Integer, default=0)

    user = db.relationship('User', backref='weekly_habits')
    completions = db.relationship('WeeklyHabitCompletion', backref='habit', lazy=True, cascade='all, delete-orphan')


class WeeklyHabitCompletion(db.Model):
    __tablename__ = 'weekly_habit_completions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    habit_id = db.Column(db.Integer, db.ForeignKey('weekly_habits.id'), nullable=False)
    week_start = db.Column(db.Date, nullable=False)
    day_of_week = db.Column(db.Integer, nullable=False)
    is_completed = db.Column(db.Boolean, default=False)

    user = db.relationship('User', backref='weekly_habit_completions')

    __table_args__ = (
        db.UniqueConstraint('user_id', 'habit_id', 'week_start', 'day_of_week', name='unique_user_habit_week_day'),)


class WeeklyNote(db.Model):
    __tablename__ = 'weekly_notes'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    week_start = db.Column(db.Date, nullable=False)
    note_type = db.Column(db.String(50), default='note')
    content = db.Column(db.Text, default='')
    order_index = db.Column(db.Integer, default=0)

    user = db.relationship('User', backref='weekly_notes')


# ============================================================
# МОДЕЛИ ФИНАНСОВ (с привязкой к пользователю)
# ============================================================

class FinanceCategory(db.Model):
    __tablename__ = 'finance_categories'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(50), default='expense')
    parent_id = db.Column(db.Integer, default=0)
    order_index = db.Column(db.Integer, default=0)

    user = db.relationship('User', backref='finance_categories')
    transactions = db.relationship('FinanceTransaction', backref='category', lazy=True, cascade='all, delete-orphan')
    plans = db.relationship('FinanceMonthlyPlan', backref='category', lazy=True, cascade='all, delete-orphan')


class FinanceTransaction(db.Model):
    __tablename__ = 'finance_transactions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('finance_categories.id'), nullable=False)
    type = db.Column(db.String(50), nullable=False)
    amount = db.Column(db.Float, default=0)
    plan_amount = db.Column(db.Float, default=0)
    note = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='finance_transactions')


class FinanceMonthlyPlan(db.Model):
    __tablename__ = 'finance_monthly_plans'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    month = db.Column(db.Integer, nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('finance_categories.id'), nullable=False)
    type = db.Column(db.String(50), nullable=False)
    plan_amount = db.Column(db.Float, default=0)

    user = db.relationship('User', backref='finance_monthly_plans')


class FinanceSaving(db.Model):
    __tablename__ = 'finance_savings'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    month = db.Column(db.Integer, nullable=False)
    amount = db.Column(db.Float, default=0)
    type = db.Column(db.String(50), default='saving')

    user = db.relationship('User', backref='finance_savings')


# ============================================================
# МОДЕЛИ ДЛЯ ГЕЙМИФИКАЦИИ (ДОСТИЖЕНИЯ И НАГРАДЫ)
# ============================================================

class Achievement(db.Model):
    __tablename__ = 'achievements'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=False)
    category = db.Column(db.String(50), default='habit')
    icon = db.Column(db.String(50), default='fa-trophy')
    badge_color = db.Column(db.String(20), default='#D4AF37')
    xp_reward = db.Column(db.Integer, default=100)
    coins_reward = db.Column(db.Integer, default=50)
    requirement_type = db.Column(db.String(50))
    requirement_value = db.Column(db.Integer)
    is_hidden = db.Column(db.Boolean, default=False)
    order_index = db.Column(db.Integer, default=0)


class UserAchievement(db.Model):
    __tablename__ = 'user_achievements'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    achievement_id = db.Column(db.Integer, db.ForeignKey('achievements.id'), nullable=False)
    unlocked_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_seen = db.Column(db.Boolean, default=False)

    user = db.relationship('User', backref='achievements_unlocked')
    achievement = db.relationship('Achievement')


class UserLevel(db.Model):
    __tablename__ = 'user_levels'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    level = db.Column(db.Integer, default=1)
    xp = db.Column(db.Integer, default=0)
    total_xp = db.Column(db.Integer, default=0)

    user = db.relationship('User', backref='level_data')


class UserInventory(db.Model):
    __tablename__ = 'user_inventory'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    coins = db.Column(db.Integer, default=0)
    gems = db.Column(db.Integer, default=0)
    streak_days = db.Column(db.Integer, default=0)
    max_streak = db.Column(db.Integer, default=0)
    last_streak_date = db.Column(db.Date)
    total_habits_completed = db.Column(db.Integer, default=0)
    total_days_active = db.Column(db.Integer, default=0)

    user = db.relationship('User', backref='inventory')


class DailyQuest(db.Model):
    __tablename__ = 'daily_quests'

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(500))
    requirement_type = db.Column(db.String(50))
    requirement_value = db.Column(db.Integer)
    reward_xp = db.Column(db.Integer, default=50)
    reward_coins = db.Column(db.Integer, default=25)
    is_completed = db.Column(db.Boolean, default=False)


class UserQuest(db.Model):
    __tablename__ = 'user_quests'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    quest_id = db.Column(db.Integer, db.ForeignKey('daily_quests.id'), nullable=False)
    progress = db.Column(db.Integer, default=0)
    is_completed = db.Column(db.Boolean, default=False)
    completed_at = db.Column(db.DateTime)


# ============================================================
# МОДЕЛИ ДЛЯ МАГАЗИНА И ПОКУПОК
# ============================================================

class ShopCategory(db.Model):
    """Категория товаров в магазине"""
    __tablename__ = 'shop_categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    icon = db.Column(db.String(50), default='fa-store')
    order_index = db.Column(db.Integer, default=0)

    # Связь с товарами (исправлено)
    items = db.relationship('ShopItem', backref='category', lazy='dynamic', cascade='all, delete-orphan')


class ShopItem(db.Model):
    """Товар в магазине"""
    __tablename__ = 'shop_items'

    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey('shop_categories.id'), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(500), default='')
    price = db.Column(db.Integer, default=0)
    image_icon = db.Column(db.String(50), default='fa-gem')
    rarity = db.Column(db.String(20), default='common')
    is_limited = db.Column(db.Boolean, default=False)
    stock = db.Column(db.Integer, default=-1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class UserPurchase(db.Model):
    """Покупки пользователя"""
    __tablename__ = 'user_purchases'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey('shop_items.id'), nullable=False)
    price_paid = db.Column(db.Integer, default=0)
    purchased_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='purchases')
    item = db.relationship('ShopItem')


class UserWishlist(db.Model):
    """Список желаний пользователя"""
    __tablename__ = 'user_wishlists'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey('shop_items.id'), nullable=False)
    added_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='wishlist')
    item = db.relationship('ShopItem')