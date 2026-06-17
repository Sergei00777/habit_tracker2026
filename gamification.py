from flask import jsonify
from flask_login import current_user
from models import db, Achievement, UserAchievement, UserLevel, UserInventory
from datetime import datetime, date, timedelta
import math


# Формула опыта для уровней
def xp_for_level(level):
    return 100 * level * (level + 1) // 2  # 100, 300, 600, 1000...


def calculate_level(xp):
    level = 1
    while xp >= xp_for_level(level):
        xp -= xp_for_level(level)
        level += 1
    return level


def add_xp(user_id, xp_amount):
    """Добавить опыт пользователю"""
    user_level = UserLevel.query.filter_by(user_id=user_id).first()
    if not user_level:
        user_level = UserLevel(user_id=user_id, level=1, xp=0, total_xp=0)
        db.session.add(user_level)

    user_level.xp += xp_amount
    user_level.total_xp += xp_amount

    old_level = user_level.level
    new_level = calculate_level(user_level.total_xp)

    if new_level > old_level:
        user_level.level = new_level
        user_level.xp = user_level.total_xp - sum(xp_for_level(l) for l in range(1, new_level))
        return True, new_level  # Повышение уровня
    db.session.commit()
    return False, old_level


def add_coins(user_id, coins_amount):
    """Добавить монеты пользователю"""
    inventory = UserInventory.query.filter_by(user_id=user_id).first()
    if not inventory:
        inventory = UserInventory(user_id=user_id, coins=0, gems=0)
        db.session.add(inventory)
    inventory.coins += coins_amount
    db.session.commit()
    return inventory.coins


def check_and_unlock_achievements(user_id):
    """Проверить и выдать достижения"""
    inventory = UserInventory.query.filter_by(user_id=user_id).first()
    if not inventory:
        inventory = UserInventory(user_id=user_id)
        db.session.add(inventory)
        db.session.commit()

    unlocked = []
    achievements = Achievement.query.all()
    user_achievements = {ua.achievement_id for ua in UserAchievement.query.filter_by(user_id=user_id).all()}

    for ach in achievements:
        if ach.id in user_achievements:
            continue

        achieved = False

        if ach.requirement_type == 'streak':
            if inventory.max_streak >= ach.requirement_value:
                achieved = True
        elif ach.requirement_type == 'total_habits':
            if inventory.total_habits_completed >= ach.requirement_value:
                achieved = True
        elif ach.requirement_type == 'total_days':
            if inventory.total_days_active >= ach.requirement_value:
                achieved = True
        elif ach.requirement_type == 'level':
            user_level = UserLevel.query.filter_by(user_id=user_id).first()
            if user_level and user_level.level >= ach.requirement_value:
                achieved = True
        elif ach.requirement_type == 'coins':
            if inventory.coins >= ach.requirement_value:
                achieved = True

        if achieved:
            user_ach = UserAchievement(
                user_id=user_id,
                achievement_id=ach.id,
                unlocked_at=datetime.utcnow()
            )
            db.session.add(user_ach)
            add_xp(user_id, ach.xp_reward)
            add_coins(user_id, ach.coins_reward)
            unlocked.append(ach)

    db.session.commit()
    return unlocked


def update_streak(user_id):
    """Обновить стрик (серию выполнения)"""
    inventory = UserInventory.query.filter_by(user_id=user_id).first()
    if not inventory:
        inventory = UserInventory(user_id=user_id)
        db.session.add(inventory)
        db.session.commit()

    today = date.today()

    if inventory.last_streak_date == today:
        return None
    elif inventory.last_streak_date == today - timedelta(days=1):
        inventory.streak_days += 1
    else:
        inventory.streak_days = 1

    inventory.last_streak_date = today
    inventory.total_days_active += 1

    if inventory.streak_days > inventory.max_streak:
        inventory.max_streak = inventory.streak_days

    db.session.commit()

    # Бонус за стрик
    if inventory.streak_days % 7 == 0:
        bonus_xp = 50 * (inventory.streak_days // 7)
        add_xp(user_id, bonus_xp)
        add_coins(user_id, bonus_xp // 2)
        return f"🎉 Бонус за {inventory.streak_days} дней стрика! +{bonus_xp} XP"

    return None


def update_habit_completion_count(user_id):
    """Обновить счётчик выполненных привычек"""
    inventory = UserInventory.query.filter_by(user_id=user_id).first()
    if not inventory:
        inventory = UserInventory(user_id=user_id)
        db.session.add(inventory)
        db.session.commit()

    inventory.total_habits_completed += 1
    db.session.commit()


def init_achievements():
    """Инициализация достижений (запустить один раз)"""
    if Achievement.query.count() > 0:
        return

    achievements_data = [
        # Привычки
        ("🎯 Первый шаг", "Выполнил первую привычку", "habit", "fa-check-circle", "#2ecc71", 50, 25, "total_habits", 1),
        ("🔥 Энтузиаст", "Выполнил 10 привычек", "habit", "fa-fire", "#e67e22", 100, 50, "total_habits", 10),
        ("💪 Мастер привычек", "Выполнил 50 привычек", "habit", "fa-star", "#f1c40f", 250, 100, "total_habits", 50),
        ("👑 Легенда", "Выполнил 100 привычек", "habit", "fa-crown", "#D4AF37", 500, 250, "total_habits", 100),

        # Стрики
        ("📅 Первая неделя", "7 дней подряд", "habit", "fa-calendar-check", "#3498db", 100, 50, "streak", 7),
        ("⚡ Неудержимый", "14 дней подряд", "habit", "fa-bolt", "#9b59b6", 200, 100, "streak", 14),
        ("🔥 Огненный стрик", "30 дней подряд", "habit", "fa-fire", "#e74c3c", 500, 250, "streak", 30),
        ("🏆 Марафонец", "100 дней подряд", "habit", "fa-trophy", "#D4AF37", 1000, 500, "streak", 100),

        # Финансы
        ("💰 Первый доход", "Добавил первую финансовую операцию", "finance", "fa-coins", "#27ae60", 50, 25, "special",
         1),

        # Уровни
        ("🌟 Новичок", "Достиг 2 уровня", "special", "fa-seedling", "#2ecc71", 0, 0, "level", 2),
        ("⚙️ Продвинутый", "Достиг 5 уровня", "special", "fa-cogs", "#3498db", 0, 0, "level", 5),
        ("🎓 Эксперт", "Достиг 10 уровня", "special", "fa-graduation-cap", "#9b59b6", 0, 0, "level", 10),
        ("👑 Мастер", "Достиг 20 уровня", "special", "fa-crown", "#D4AF37", 0, 0, "level", 20),
    ]

    for name, desc, category, icon, color, xp, coins, req_type, req_val in achievements_data:
        ach = Achievement(
            name=name,
            description=desc,
            category=category,
            icon=icon,
            badge_color=color,
            xp_reward=xp,
            coins_reward=coins,
            requirement_type=req_type,
            requirement_value=req_val
        )
        db.session.add(ach)

    db.session.commit()
    print("✅ Достижения инициализированы")


def get_user_gamification_data(user_id):
    """Получить все данные геймификации для пользователя"""
    inventory = UserInventory.query.filter_by(user_id=user_id).first()
    if not inventory:
        inventory = UserInventory(user_id=user_id)
        db.session.add(inventory)
        db.session.commit()

    user_level = UserLevel.query.filter_by(user_id=user_id).first()
    if not user_level:
        user_level = UserLevel(user_id=user_id, level=1, xp=0)
        db.session.add(user_level)
        db.session.commit()

    # Полученные достижения
    unlocked_achievements = db.session.query(UserAchievement, Achievement).join(
        Achievement, UserAchievement.achievement_id == Achievement.id
    ).filter(UserAchievement.user_id == user_id).all()

    # Все достижения с прогрессом
    all_achievements = []
    for ach in Achievement.query.all():
        is_unlocked = any(ua.achievement_id == ach.id for ua, _ in unlocked_achievements)
        progress_current = 0
        progress_max = ach.requirement_value or 100

        if ach.requirement_type == 'streak':
            progress_current = inventory.max_streak
        elif ach.requirement_type == 'total_habits':
            progress_current = inventory.total_habits_completed
        elif ach.requirement_type == 'level':
            progress_current = user_level.level
        elif ach.requirement_type == 'coins':
            progress_current = inventory.coins
        else:
            progress_max = 1
            progress_current = 1 if is_unlocked else 0

        all_achievements.append({
            'id': ach.id,
            'name': ach.name,
            'description': ach.description,
            'icon': ach.icon,
            'color': ach.badge_color,
            'xp_reward': ach.xp_reward,
            'coins_reward': ach.coins_reward,
            'is_unlocked': is_unlocked,
            'progress_current': progress_current,
            'progress_max': progress_max,
            'progress_percent': min(100, int(progress_current / progress_max * 100)) if progress_max > 0 else 0
        })

    # Следующий уровень
    next_level_xp = xp_for_level(user_level.level)
    xp_to_next = max(0, next_level_xp - user_level.xp)

    return {
        'level': user_level.level,
        'xp': user_level.xp,
        'total_xp': user_level.total_xp,
        'xp_to_next': xp_to_next,
        'next_level_xp': next_level_xp,
        'coins': inventory.coins,
        'gems': inventory.gems,
        'streak': inventory.streak_days,
        'max_streak': inventory.max_streak,
        'total_habits': inventory.total_habits_completed,
        'total_days': inventory.total_days_active,
        'achievements': all_achievements,
        'unlocked_count': len(unlocked_achievements),
        'total_achievements': Achievement.query.count()
    }