from flask import render_template, request, jsonify
from flask_login import login_required, current_user
from models import db, ShopCategory, ShopItem, UserPurchase, UserWishlist, UserInventory
from sqlalchemy import func


def init_shop_routes(app):
    @app.route('/shop')
    @login_required
    def shop_page():
        """Главная страница магазина"""
        # Получаем инвентарь пользователя
        inventory = UserInventory.query.filter_by(user_id=current_user.id).first()
        coins = inventory.coins if inventory else 0

        total_spent = db.session.query(func.sum(UserPurchase.price_paid)).filter_by(
            user_id=current_user.id).scalar() or 0
        total_purchases = UserPurchase.query.filter_by(user_id=current_user.id).count()

        # Получаем ID купленных товаров
        purchased_ids = {p.item_id for p in UserPurchase.query.filter_by(user_id=current_user.id).all()}

        # ========== РАСШИРЕННЫЙ СПИСОК ТОВАРОВ (100+ товаров) ==========
        shop_items = [
            # ========== 1. АВТОМОБИЛИ (20 товаров) ==========
            {'id': 1, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '🚲 Велосипед',
             'description': 'Стильный городской велосипед для прогулок', 'price': 50, 'rarity': 'common',
             'image': 'fa-bicycle'},
            {'id': 2, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '🛵 Скутер',
             'description': 'Экономичный скутер для передвижения по городу', 'price': 200, 'rarity': 'rare',
             'image': 'fa-motorcycle'},
            {'id': 3, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '🚗 Lada Granta',
             'description': 'Классика российского автопрома', 'price': 1000, 'rarity': 'epic', 'image': 'fa-car'},
            {'id': 4, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '🚙 BMW X5',
             'description': 'Немецкое качество и премиум комфорт', 'price': 5000, 'rarity': 'legendary',
             'image': 'fa-car-side'},
            {'id': 5, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '🏎️ Ferrari',
             'description': 'Мечта каждого автолюбителя', 'price': 20000, 'rarity': 'legendary', 'image': 'fa-car'},
            {'id': 6, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '⚡ Tesla Model S',
             'description': 'Электромобиль будущего', 'price': 15000, 'rarity': 'legendary', 'image': 'fa-car'},
            {'id': 7, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '🐎 Mustang Shelby',
             'description': 'Американская легенда', 'price': 18000, 'rarity': 'legendary', 'image': 'fa-car'},
            {'id': 8, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '👑 Rolls-Royce',
             'description': 'Королевский автомобиль', 'price': 50000, 'rarity': 'legendary', 'image': 'fa-car'},
            {'id': 9, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '🏍️ Harley Davidson',
             'description': 'Культовый мотоцикл', 'price': 8000, 'rarity': 'epic', 'image': 'fa-motorcycle'},
            {'id': 10, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '🚚 Грузовик',
             'description': 'Для перевозки грузов', 'price': 3000, 'rarity': 'rare', 'image': 'fa-truck'},
            {'id': 11, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '🚌 Автобус',
             'description': 'Для перевозки пассажиров', 'price': 5000, 'rarity': 'rare', 'image': 'fa-bus'},
            {'id': 12, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '🚑 Скорая помощь',
             'description': 'Спасает жизни', 'price': 4000, 'rarity': 'epic', 'image': 'fa-ambulance'},
            {'id': 13, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '🚓 Полицейский автомобиль',
             'description': 'Служит правопорядку', 'price': 4500, 'rarity': 'epic', 'image': 'fa-car'},
            {'id': 14, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '🚜 Трактор',
             'description': 'Для сельского хозяйства', 'price': 2000, 'rarity': 'rare', 'image': 'fa-tractor'},
            {'id': 15, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '🏍️ Квадроцикл',
             'description': 'Для бездорожья', 'price': 1500, 'rarity': 'rare', 'image': 'fa-motorcycle'},
            {'id': 16, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '✈️ Аэромобиль',
             'description': 'Машина будущего', 'price': 100000, 'rarity': 'legendary', 'image': 'fa-car'},
            {'id': 17, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '🤖 Автопилот',
             'description': 'Робот-водитель', 'price': 50000, 'rarity': 'legendary', 'image': 'fa-robot'},
            {'id': 18, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '⛽ Заправка',
             'description': 'Собственная АЗС', 'price': 10000, 'rarity': 'epic', 'image': 'fa-gas-pump'},
            {'id': 19, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '🅿️ Парковка',
             'description': 'Вместительный паркинг', 'price': 5000, 'rarity': 'rare', 'image': 'fa-parking'},
            {'id': 20, 'cat_name': 'Автомобили', 'cat_icon': 'fa-car', 'name': '🏁 Гоночная трасса',
             'description': 'Личный трек', 'price': 25000, 'rarity': 'legendary', 'image': 'fa-flag-checkered'},

            # ========== 2. НЕДВИЖИМОСТЬ (20 товаров) ==========
            {'id': 21, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '🏢 Офис',
             'description': 'Собственный офис для бизнеса', 'price': 1500, 'rarity': 'epic', 'image': 'fa-building'},
            {'id': 22, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '🏠 Квартира-студия',
             'description': 'Уютная квартира в центре города', 'price': 3000, 'rarity': 'epic', 'image': 'fa-home'},
            {'id': 23, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '🏡 Загородный дом',
             'description': 'Дом с садом и бассейном', 'price': 7500, 'rarity': 'legendary', 'image': 'fa-house'},
            {'id': 24, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '🏝️ Тропический остров',
             'description': 'Собственный райский уголок', 'price': 50000, 'rarity': 'legendary',
             'image': 'fa-umbrella-beach'},
            {'id': 25, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '🏰 Замок',
             'description': 'Средневековый замок', 'price': 100000, 'rarity': 'legendary', 'image': 'fa-castle'},
            {'id': 26, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '🏬 Торговый центр',
             'description': 'Пассивный доход', 'price': 25000, 'rarity': 'legendary', 'image': 'fa-store'},
            {'id': 27, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '🏭 Завод',
             'description': 'Промышленная недвижимость', 'price': 15000, 'rarity': 'epic', 'image': 'fa-industry'},
            {'id': 28, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '🏨 Отель',
             'description': 'Гостиничный бизнес', 'price': 20000, 'rarity': 'legendary', 'image': 'fa-hotel'},
            {'id': 29, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '🏥 Клиника',
             'description': 'Медицинский центр', 'price': 18000, 'rarity': 'epic', 'image': 'fa-hospital'},
            {'id': 30, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '🎓 Образовательный центр',
             'description': 'Школа или университет', 'price': 12000, 'rarity': 'epic', 'image': 'fa-graduation-cap'},
            {'id': 31, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '🏟️ Стадион',
             'description': 'Спортивная арена', 'price': 30000, 'rarity': 'legendary', 'image': 'fa-futbol'},
            {'id': 32, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '🏛️ Музей',
             'description': 'Культурное наследие', 'price': 15000, 'rarity': 'epic', 'image': 'fa-landmark'},
            {'id': 33, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '🎭 Театр',
             'description': 'Искусство и культура', 'price': 12000, 'rarity': 'epic', 'image': 'fa-theater-masks'},
            {'id': 34, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '🛍️ Торговый пассаж',
             'description': 'Бутики и магазины', 'price': 18000, 'rarity': 'epic', 'image': 'fa-shopping-bag'},
            {'id': 35, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '🍽️ Ресторан',
             'description': 'Бизнес в сфере общепита', 'price': 8000, 'rarity': 'rare', 'image': 'fa-utensils'},
            {'id': 36, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '☕ Кофейня',
             'description': 'Уютное заведение', 'price': 4000, 'rarity': 'rare', 'image': 'fa-mug-hot'},
            {'id': 37, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '🏋️ Фитнес-центр',
             'description': 'Тренажёрный зал', 'price': 6000, 'rarity': 'rare', 'image': 'fa-dumbbell'},
            {'id': 38, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '💇‍♂️ Салон красоты',
             'description': 'Бьюти-бизнес', 'price': 3000, 'rarity': 'rare', 'image': 'fa-cut'},
            {'id': 39, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '🐾 Зоопарк',
             'description': 'Животные со всего мира', 'price': 20000, 'rarity': 'legendary', 'image': 'fa-paw'},
            {'id': 40, 'cat_name': 'Недвижимость', 'cat_icon': 'fa-building', 'name': '🎡 Парк аттракционов',
             'description': 'Развлечения для всей семьи', 'price': 35000, 'rarity': 'legendary',
             'image': 'fa-ferris-wheel'},

            # ========== 3. ЭЛЕКТРОНИКА (20 товаров) ==========
            {'id': 41, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '🎧 Наушники',
             'description': 'Беспроводные наушники с шумоподавлением', 'price': 30, 'rarity': 'common',
             'image': 'fa-headphones'},
            {'id': 42, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '⌚ Умные часы',
             'description': 'Следите за здоровьем и спортом', 'price': 80, 'rarity': 'common', 'image': 'fa-clock'},
            {'id': 43, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '📱 iPhone 16 Pro',
             'description': 'Флагманский смартфон Apple', 'price': 500, 'rarity': 'epic', 'image': 'fa-mobile-alt'},
            {'id': 44, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '💻 MacBook Pro',
             'description': 'Мощный ноутбук для работы', 'price': 1000, 'rarity': 'epic', 'image': 'fa-laptop'},
            {'id': 45, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '🎮 PlayStation 6',
             'description': 'Игровая консоль нового поколения', 'price': 800, 'rarity': 'rare', 'image': 'fa-gamepad'},
            {'id': 46, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '📷 Камера Sony',
             'description': 'Профессиональная камера', 'price': 700, 'rarity': 'epic', 'image': 'fa-camera'},
            {'id': 47, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '🎧 AirPods Pro',
             'description': 'Премиум наушники', 'price': 150, 'rarity': 'rare', 'image': 'fa-headphones'},
            {'id': 48, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '⌨️ Механическая клавиатура',
             'description': 'Для профессиональной печати', 'price': 60, 'rarity': 'common', 'image': 'fa-keyboard'},
            {'id': 49, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '🖥️ Монитор 4K',
             'description': 'Для дизайнеров и геймеров', 'price': 300, 'rarity': 'rare', 'image': 'fa-desktop'},
            {'id': 50, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '⌚ Apple Watch Ultra',
             'description': 'Спортивные часы', 'price': 400, 'rarity': 'epic', 'image': 'fa-clock'},
            {'id': 51, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '📺 Телевизор OLED',
             'description': 'Кристально чистое изображение', 'price': 600, 'rarity': 'epic', 'image': 'fa-tv'},
            {'id': 52, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '🔊 Колонка JBL',
             'description': 'Мощный звук', 'price': 100, 'rarity': 'common', 'image': 'fa-music'},
            {'id': 53, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '📱 Samsung Galaxy S25',
             'description': 'Флагман Android', 'price': 450, 'rarity': 'epic', 'image': 'fa-mobile-alt'},
            {'id': 54, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '💻 iPad Pro',
             'description': 'Планшет для творчества', 'price': 800, 'rarity': 'epic', 'image': 'fa-tablet-alt'},
            {'id': 55, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '🎮 Xbox Series X',
             'description': 'Игровая консоль', 'price': 750, 'rarity': 'rare', 'image': 'fa-gamepad'},
            {'id': 56, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '⌨️ Мышь Logitech',
             'description': 'Игровая мышь', 'price': 40, 'rarity': 'common', 'image': 'fa-mouse'},
            {'id': 57, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '🎮 Nintendo Switch',
             'description': 'Портативная консоль', 'price': 350, 'rarity': 'rare', 'image': 'fa-gamepad'},
            {'id': 58, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '💾 Внешний SSD',
             'description': '1 ТБ памяти', 'price': 120, 'rarity': 'common', 'image': 'fa-hdd'},
            {'id': 59, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '🔌 Зарядная станция',
             'description': 'Беспроводная зарядка', 'price': 25, 'rarity': 'common', 'image': 'fa-bolt'},
            {'id': 60, 'cat_name': 'Электроника', 'cat_icon': 'fa-laptop', 'name': '🎥 Дрон DJI',
             'description': 'Квадрокоптер с камерой', 'price': 1200, 'rarity': 'epic', 'image': 'fa-drone'},

            # ========== 4. ПУТЕШЕСТВИЯ (20 товаров) ==========
            {'id': 61, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '🏔️ Тур в горы',
             'description': 'Недельный тур в Альпы с гидом', 'price': 300, 'rarity': 'rare', 'image': 'fa-mountain'},
            {'id': 62, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '🏖️ Путёвка в Турцию',
             'description': 'Отдых на побережье all inclusive', 'price': 500, 'rarity': 'rare',
             'image': 'fa-umbrella-beach'},
            {'id': 63, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '🗽 Нью-Йорк',
             'description': '5 дней в городе мечты', 'price': 1500, 'rarity': 'epic', 'image': 'fa-city'},
            {'id': 64, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '🌍 Кругосветное',
             'description': 'Вокруг света за 80 дней', 'price': 10000, 'rarity': 'legendary', 'image': 'fa-globe'},
            {'id': 65, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '🗿 Египет',
             'description': 'Тур к пирамидам', 'price': 400, 'rarity': 'rare', 'image': 'fa-landmark'},
            {'id': 66, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '🏯 Япония',
             'description': 'Тур по древним храмам', 'price': 800, 'rarity': 'epic', 'image': 'fa-temple'},
            {'id': 67, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '🦘 Австралия',
             'description': 'Путешествие в Сидней', 'price': 1200, 'rarity': 'epic', 'image': 'fa-tree'},
            {'id': 68, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '🏜️ Сафари',
             'description': 'Африканское сафари', 'price': 900, 'rarity': 'epic', 'image': 'fa-paw'},
            {'id': 69, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '❄️ Антарктида',
             'description': 'Экстремальное путешествие', 'price': 2000, 'rarity': 'legendary', 'image': 'fa-snowflake'},
            {'id': 70, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '🏰 Европейское турне',
             'description': '10 стран за 30 дней', 'price': 5000, 'rarity': 'legendary', 'image': 'fa-flag'},
            {'id': 71, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '🏝️ Мальдивы',
             'description': 'Райский отдых', 'price': 700, 'rarity': 'epic', 'image': 'fa-umbrella-beach'},
            {'id': 72, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '🏔️ Байкал',
             'description': 'Озеро глубин', 'price': 350, 'rarity': 'rare', 'image': 'fa-water'},
            {'id': 73, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '🎢 Диснейленд',
             'description': 'Сказочное приключение', 'price': 600, 'rarity': 'rare', 'image': 'fa-fairy'},
            {'id': 74, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '🏯 Китай',
             'description': 'Великая стена', 'price': 700, 'rarity': 'epic', 'image': 'fa-wall'},
            {'id': 75, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '🗽 Рио-де-Жанейро',
             'description': 'Карнавал в Бразилии', 'price': 650, 'rarity': 'epic', 'image': 'fa-city'},
            {'id': 76, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '🏰 Индия',
             'description': 'Тадж-Махал', 'price': 550, 'rarity': 'epic', 'image': 'fa-landmark'},
            {'id': 77, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '🌋 Исландия',
             'description': 'Северное сияние', 'price': 800, 'rarity': 'epic', 'image': 'fa-volcano'},
            {'id': 78, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '🏔️ Непал', 'description': 'Гималаи',
             'price': 600, 'rarity': 'rare', 'image': 'fa-mountain'},
            {'id': 79, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '⛲ Венеция',
             'description': 'Город на воде', 'price': 450, 'rarity': 'rare', 'image': 'fa-water'},
            {'id': 80, 'cat_name': 'Путешествия', 'cat_icon': 'fa-plane', 'name': '🌿 Таиланд',
             'description': 'Экзотический отдых', 'price': 400, 'rarity': 'rare', 'image': 'fa-tree'},

            # ========== 5. ОСОБЫЕ (20 товаров) ==========
            {'id': 81, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '👑 Золотая медаль',
             'description': 'Эксклюзивная награда за достижения', 'price': 1000, 'rarity': 'legendary',
             'image': 'fa-crown'},
            {'id': 82, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '🎁 Секретный сундук',
             'description': 'Случайный приз с ценным подарком', 'price': 50, 'rarity': 'epic', 'image': 'fa-gift'},
            {'id': 83, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '💎 VIP статус',
             'description': 'Премиум статус навсегда', 'price': 5000, 'rarity': 'legendary', 'image': 'fa-gem'},
            {'id': 84, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '🦄 Магазин нереальных вещей',
             'description': 'Исполнение одного желания', 'price': 100000, 'rarity': 'legendary', 'image': 'fa-star'},
            {'id': 85, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '🎖️ Медаль героя',
             'description': 'За выдающиеся достижения', 'price': 2500, 'rarity': 'legendary', 'image': 'fa-medal'},
            {'id': 86, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '⭐ Золотая звезда',
             'description': 'Знак отличия', 'price': 800, 'rarity': 'epic', 'image': 'fa-star'},
            {'id': 87, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '🔮 Хрустальный шар',
             'description': 'Предсказывает будущее', 'price': 300, 'rarity': 'rare', 'image': 'fa-crystal-ball'},
            {'id': 88, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '⚡ Молния Зевса',
             'description': 'Сила богов', 'price': 2000, 'rarity': 'legendary', 'image': 'fa-bolt'},
            {'id': 89, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '🐉 Дракон',
             'description': 'Легендарный питомец', 'price': 15000, 'rarity': 'legendary', 'image': 'fa-dragon'},
            {'id': 90, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '💰 Мешок золота',
             'description': '+1000 монет мгновенно', 'price': 800, 'rarity': 'epic', 'image': 'fa-coins'},
            {'id': 91, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '🧙‍♂️ Волшебная палочка',
             'description': 'Магическая сила', 'price': 5000, 'rarity': 'legendary', 'image': 'fa-magic'},
            {'id': 92, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '🏆 Кубок чемпиона',
             'description': 'Трофей победителя', 'price': 3000, 'rarity': 'legendary', 'image': 'fa-trophy'},
            {'id': 93, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '🕰️ Машина времени',
             'description': 'Путешествие в прошлое', 'price': 20000, 'rarity': 'legendary', 'image': 'fa-hourglass'},
            {'id': 94, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '🌿 Эликсир бессмертия',
             'description': 'Вечная молодость', 'price': 50000, 'rarity': 'legendary', 'image': 'fa-flask'},
            {'id': 95, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '🚀 Космический корабль',
             'description': 'Полёт в космос', 'price': 50000, 'rarity': 'legendary', 'image': 'fa-rocket'},
            {'id': 96, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '🏺 Древний артефакт',
             'description': 'Магическая реликвия', 'price': 1500, 'rarity': 'epic', 'image': 'fa-archway'},
            {'id': 97, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '🎭 Маска тайны',
             'description': 'Скрывает личность', 'price': 400, 'rarity': 'rare', 'image': 'fa-mask'},
            {'id': 98, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '📜 Древний свиток',
             'description': 'Знания предков', 'price': 500, 'rarity': 'rare', 'image': 'fa-scroll'},
            {'id': 99, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '🔱 Трезубец Посейдона',
             'description': 'Власть над морями', 'price': 10000, 'rarity': 'legendary', 'image': 'fa-water'},
            {'id': 100, 'cat_name': 'Особые', 'cat_icon': 'fa-crown', 'name': '🎆 Фейерверк успеха',
             'description': 'Поздравление с победой', 'price': 200, 'rarity': 'common', 'image': 'fa-fireworks'},
        ]

        # Добавляем информацию о покупке
        for item in shop_items:
            item['is_purchased'] = item['id'] in purchased_ids

        # Группируем товары по категориям
        categories_list = []
        cat_names = {}
        for item in shop_items:
            cat_name = item['cat_name']
            if cat_name not in cat_names:
                cat_names[cat_name] = {
                    'name': cat_name,
                    'icon': item['cat_icon'],
                    'products': []
                }
                categories_list.append(cat_names[cat_name])
            cat_names[cat_name]['products'].append(item)

        return render_template('shop.html',
                               months=app.config.get('MONTHS', []),
                               categories=categories_list,
                               coins=coins,
                               total_spent=total_spent,
                               total_purchases=total_purchases)

    @app.route('/api/shop/buy/<int:item_id>', methods=['POST'])
    @login_required
    def buy_item(item_id):
        """Купить товар"""
        # Полный список товаров (для проверки цены) - все 100 товаров
        shop_items = [
            {'id': i, 'name': 'Товар', 'price': 0} for i in range(1, 101)
        ]

        # Фактические цены для каждого товара
        prices = {
            1: 50, 2: 200, 3: 1000, 4: 5000, 5: 20000, 6: 15000, 7: 18000, 8: 50000, 9: 8000, 10: 3000,
            11: 5000, 12: 4000, 13: 4500, 14: 2000, 15: 1500, 16: 100000, 17: 50000, 18: 10000, 19: 5000, 20: 25000,
            21: 1500, 22: 3000, 23: 7500, 24: 50000, 25: 100000, 26: 25000, 27: 15000, 28: 20000, 29: 18000, 30: 12000,
            31: 30000, 32: 15000, 33: 12000, 34: 18000, 35: 8000, 36: 4000, 37: 6000, 38: 3000, 39: 20000, 40: 35000,
            41: 30, 42: 80, 43: 500, 44: 1000, 45: 800, 46: 700, 47: 150, 48: 60, 49: 300, 50: 400,
            51: 600, 52: 100, 53: 450, 54: 800, 55: 750, 56: 40, 57: 350, 58: 120, 59: 25, 60: 1200,
            61: 300, 62: 500, 63: 1500, 64: 10000, 65: 400, 66: 800, 67: 1200, 68: 900, 69: 2000, 70: 5000,
            71: 700, 72: 350, 73: 600, 74: 700, 75: 650, 76: 550, 77: 800, 78: 600, 79: 450, 80: 400,
            81: 1000, 82: 50, 83: 5000, 84: 100000, 85: 2500, 86: 800, 87: 300, 88: 2000, 89: 15000, 90: 800,
            91: 5000, 92: 3000, 93: 20000, 94: 50000, 95: 50000, 96: 1500, 97: 400, 98: 500, 99: 10000, 100: 200
        }

        names = {
            1: 'Велосипед', 2: 'Скутер', 3: 'Lada Granta', 4: 'BMW X5', 5: 'Ferrari', 6: 'Tesla Model S',
            7: 'Mustang Shelby', 8: 'Rolls-Royce', 9: 'Harley Davidson', 10: 'Грузовик',
            11: 'Автобус', 12: 'Скорая помощь', 13: 'Полицейский автомобиль', 14: 'Трактор', 15: 'Квадроцикл',
            16: 'Аэромобиль', 17: 'Автопилот', 18: 'Заправка', 19: 'Парковка', 20: 'Гоночная трасса',
            21: 'Офис', 22: 'Квартира-студия', 23: 'Загородный дом', 24: 'Тропический остров', 25: 'Замок',
            26: 'Торговый центр', 27: 'Завод', 28: 'Отель', 29: 'Клиника', 30: 'Образовательный центр',
            31: 'Стадион', 32: 'Музей', 33: 'Театр', 34: 'Торговый пассаж', 35: 'Ресторан', 36: 'Кофейня',
            37: 'Фитнес-центр', 38: 'Салон красоты', 39: 'Зоопарк', 40: 'Парк аттракционов',
            41: 'Наушники', 42: 'Умные часы', 43: 'iPhone 16 Pro', 44: 'MacBook Pro', 45: 'PlayStation 6',
            46: 'Камера Sony', 47: 'AirPods Pro', 48: 'Механическая клавиатура', 49: 'Монитор 4K',
            50: 'Apple Watch Ultra',
            51: 'Телевизор OLED', 52: 'Колонка JBL', 53: 'Samsung Galaxy S25', 54: 'iPad Pro', 55: 'Xbox Series X',
            56: 'Мышь Logitech', 57: 'Nintendo Switch', 58: 'Внешний SSD', 59: 'Зарядная станция', 60: 'Дрон DJI',
            61: 'Тур в горы', 62: 'Путёвка в Турцию', 63: 'Нью-Йорк', 64: 'Кругосветное', 65: 'Египет',
            66: 'Япония', 67: 'Австралия', 68: 'Сафари', 69: 'Антарктида', 70: 'Европейское турне',
            71: 'Мальдивы', 72: 'Байкал', 73: 'Диснейленд', 74: 'Китай', 75: 'Рио-де-Жанейро',
            76: 'Индия', 77: 'Исландия', 78: 'Непал', 79: 'Венеция', 80: 'Таиланд',
            81: 'Золотая медаль', 82: 'Секретный сундук', 83: 'VIP статус', 84: 'Магазин нереальных вещей',
            85: 'Медаль героя', 86: 'Золотая звезда', 87: 'Хрустальный шар', 88: 'Молния Зевса',
            89: 'Дракон', 90: 'Мешок золота', 91: 'Волшебная палочка', 92: 'Кубок чемпиона',
            93: 'Машина времени', 94: 'Эликсир бессмертия', 95: 'Космический корабль',
            96: 'Древний артефакт', 97: 'Маска тайны', 98: 'Древний свиток', 99: 'Трезубец Посейдона',
            100: 'Фейерверк успеха'
        }

        item_name = names.get(item_id, 'Товар')
        item_price = prices.get(item_id, 0)

        if item_price == 0:
            return jsonify({'success': False, 'error': 'Товар не найден'})

        inventory = UserInventory.query.filter_by(user_id=current_user.id).first()

        if not inventory:
            inventory = UserInventory(user_id=current_user.id, coins=0, gems=0)
            db.session.add(inventory)
            db.session.commit()

        if inventory.coins < item_price:
            return jsonify(
                {'success': False, 'error': f'Недостаточно монет! Нужно {item_price}, у вас {inventory.coins}'})

        # Проверка, не куплен ли уже
        existing = UserPurchase.query.filter_by(user_id=current_user.id, item_id=item_id).first()
        if existing:
            return jsonify({'success': False, 'error': 'Товар уже куплен'})

        # Покупка
        inventory.coins -= item_price
        purchase = UserPurchase(user_id=current_user.id, item_id=item_id, price_paid=item_price)
        db.session.add(purchase)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'🎉 Поздравляем! Вы купили {item_name}!',
            'new_balance': inventory.coins,
            'item_name': item_name
        })

    return app


def init_shop_items():
    """Инициализация товаров в магазине - используем статические данные"""
    pass