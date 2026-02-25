import os
import json
import hmac
import hashlib
import urllib.parse
import sqlite3
# Для Render раскомментируй строку ниже и используй PostgreSQL
# import psycopg2 
from flask import Flask, render_template_string, request, redirect, url_for, session, jsonify, g
from functools import wraps
from datetime import datetime

# ==============================================================================
# КОНФИГУРАЦИЯ
# ==============================================================================
class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'habitmaster-super-secret-key-2026-production')
    BOT_TOKEN = "8534219584:AAHW2T8MTmoR3dJN_bQDtru49lUSx401QqA"
    # Для Render: используй DATABASE_URL из переменных окружения
    DATABASE_FILE = os.environ.get('DATABASE_URL', 'habitmaster.db') 
    DEBUG_MODE = True

app = Flask(__name__)
app.config.from_object(Config)

# ==============================================================================
# ПОЛНАЯ БАЗА ЗНАНИЙ (ВСЕ 7 ТЕМ ИЗ fff.txt)
# ==============================================================================
KNOWLEDGE_BASE = [
    {
        "category": "Энергия и физиология",
        "icon": "⚡",
        "articles": [
            {
                "title": "Батарейка: почему без энергии не работают техники",
                "content": """Ты когда-нибудь пробовал заставить себя учиться, когда хочешь спать? Энергия — это наша батарейка. Нет энергии — нет концентрации.
                
1. Сон (7-8 часов). Система очистки мозга. Недосып снижает IQ.
2. Еда. Топливо. Сахар дает всплеск и обвал. Медленные углеводы дают ровный фон.
3. Вода. Обезвоживание на 2% снижает концентрацию на 20%.
4. Дыхание и кислород. Проветривание комнаты важнее таблеток.
5. Движение. 10 минут разминки дают +2 часа бодрости.

Чек-лист: Выспался? Поел нормально? Попил воды? Проветрил? Подвигался?""",
                "read_time": "11 мин",
                "tags": ["База", "Здоровье"]
            },
            {
                "title": "Сон — суперсила",
                "content": """Сон — это инвестиция. Во сне мозг выводит токсины и закрепляет навыки.
Правила: Темнота, тишина, прохлада (18-20°C), никаких экранов за час до сна.
Высыпаясь, ты становишься умнее и спокойнее.""",
                "read_time": "9 мин",
                "tags": ["Сон", "Восстановление"]
            },
            {
                "title": "Еда как топливо",
                "content": """Сахарные качели: съел сладкое -> всплеск -> обвал.
Ровная линия: белки, жиры, медленные углеводы.
Правила: Завтрак обязателен. Сладкое только после еды. Еда без экранов.""",
                "read_time": "10 мин",
                "tags": ["Питание", "Мозг"]
            },
            {
                "title": "Вода, дыхание, движение",
                "content": """База, которую игнорируют.
Вода: 30 мл на 1 кг веса.
Дыхание: дыши животом, проветривай комнату.
Движение: вставай каждые 45 минут.""",
                "read_time": "8 мин",
                "tags": ["Здоровье", "Привычки"]
            }
        ]
    },
    {
        "category": "Привычки и система",
        "icon": "🔄",
        "articles": [
            {
                "title": "Система Минимума",
                "content": """Почему мы бросаем на 3 день? Потому что планируем подвиги.
Суть: определи смехотворно маленькое действие (надеть форму, открыть книгу).
Правила: 1% каждый день. Не двух нулей подряд. Празднуй победы.""",
                "read_time": "12 мин",
                "tags": ["Система", "Мотивация"]
            },
            {
                "title": "Трекер привычек",
                "content": """Бумага работает лучше приложений. Визуализация цепочки мотивирует.
Правила: Не больше 5-7 привычек. Заполнять вечером. Никакой вины за крестики.""",
                "read_time": "7 мин",
                "tags": ["Инструменты", "Фокус"]
            },
            {
                "title": "Правило не двух нулей",
                "content": """Один пропуск — случайность. Два подряд — тренд.
Если пропустил день — на следующий ОБЯЗАН сделать минимум любой ценой.""",
                "read_time": "6 мин",
                "tags": ["Дисциплина", "Психология"]
            },
            {
                "title": "От привычки к мастерству",
                "content": """Когда минимум станет легким, прогрессируй плавно (на 5% в неделю).
Направления: объем, интенсивность, частота. Не меняй минимум слишком часто.""",
                "read_time": "8 мин",
                "tags": ["Развитие", "Рост"]
            }
        ]
    },
    {
        "category": "Психология и дофамин",
        "icon": "🧠",
        "articles": [
            {
                "title": "Дофаминовая яма",
                "content": """После TikTok мир кажется серым. Это дофаминовая яма.
Приложения дают дешевый дофамин. Мозг разучился получать удовольствие от сложных вещей.
Профилактика: лимиты на экраны, сладкое только после еды.""",
                "read_time": "11 мин",
                "tags": ["Дофамин", "Зависимость"]
            },
            {
                "title": "Протокол 72 часов",
                "content": """Как выбраться из ямы:
1. Физический сброс (душ, вода, еда).
2. День тихого отхода (лимит экранов 1 час).
3. Возвращение к минимумам.
Через 3 дня мозг восстановится.""",
                "read_time": "10 мин",
                "tags": ["Детокс", "Восстановление"]
            },
            {
                "title": "Сила воли — это бензин",
                "content": """Сила воли конечна. Утром бак полный, к вечеру пустой.
Экономь бензин: автоматизируй действия, убирай соблазны, принимай решения утром.""",
                "read_time": "9 мин",
                "tags": ["Ресурс", "Энергия"]
            },
            {
                "title": "Цена и награда",
                "content": """Мы срываемся, потому что видим цену отказа, но не видим награду.
Проговаривай вслух: «Игра даст кайф сейчас, но цена — разбитое утро». Осознавай выбор.""",
                "read_time": "10 мин",
                "tags": ["Выбор", "Мотивация"]
            }
        ]
    },
    {
        "category": "Движение и тело",
        "icon": "🏃",
        "articles": [
            {
                "title": "Спорт без насилия",
                "content": """Не надо становиться олимпийцем. Надо просто двигаться.
Минимум: надеть форму, выйти на улицу, сделать 5 приседаний. Движение рождает движение.""",
                "read_time": "11 мин",
                "tags": ["Спорт", "Лень"]
            },
            {
                "title": "Микро-движение",
                "content": """10 способов добавить активность: лестница вместо лифта, прогулки, турник дома, растяжка вечером.
Мелочи складываются в результат.""",
                "read_time": "9 мин",
                "tags": ["Активность", "Здоровье"]
            },
            {
                "title": "Восстановление",
                "content": """Отдых важнее тренировок. Мышцы растут во сне.
Плановые выходные, разгрузочные недели, сон — приоритет.""",
                "read_time": "9 мин",
                "tags": ["Отдых", "Баланс"]
            },
            {
                "title": "Осанка и спина",
                "content": """Осанка влияет на энергию и уверенность.
Упражнения: сведение лопаток, вис на турнике, кошечка. Держи телефон на уровне глаз.""",
                "read_time": "9 мин",
                "tags": ["Здоровье", "Тело"]
            }
        ]
    },
    {
        "category": "Ментальная чистота",
        "icon": "🧘",
        "articles": [
            {
                "title": "Информационная диета",
                "content": """Твой мозг — не помойка. Удали новостные приложения, отпишись от негатива.
Утро без телефона. Спрашивай «Зачем?» перед открытием ленты.""",
                "read_time": "11 мин",
                "tags": ["Инфошум", "Фокус"]
            },
            {
                "title": "Цифровой детокс",
                "content": """Периодический отказ от гаджетов перезагружает мозг.
Попробуй один день в неделю без соцсетей. Ты удивишься, сколько появится времени.""",
                "read_time": "9 мин",
                "tags": ["Детокс", "Жизнь"]
            },
            {
                "title": "Стресс и тревога",
                "content": """Стресс — реакция на угрозу. Управляй им через дыхание, воду, движение и сон.
Техника 5-4-3-2-1 для заземления.""",
                "read_time": "10 мин",
                "tags": ["Психология", "Спокойствие"]
            },
            {
                "title": "Один источник — одна привычка",
                "content": """Хаос в голове лечится фокусом. Выбери одну книгу/метод на 30 дней. Действуй, а не собирай знания.""",
                "read_time": "9 мин",
                "tags": ["Обучение", "Фокус"]
            }
        ]
    },
    {
        "category": "Цели и планирование",
        "icon": "🎯",
        "articles": [
            {
                "title": "12 недель вместо года",
                "content": """Год слишком длинный. Работай циклами по 12 недель.
Выбери ОДНУ цель. Разбей на этапы. Действуй каждый день.""",
                "read_time": "10 мин",
                "tags": ["Планирование", "Фокус"]
            },
            {
                "title": "День Х: чек-лист",
                "content": """Если всё пошло под откос: признай факт, физический сброс, сделай минимум, выспись.
Не добивай себя виной.""",
                "read_time": "7 мин",
                "tags": ["Кризис", "Восстановление"]
            },
            {
                "title": "Процесс как цель",
                "content": """Полюби процесс, а не жди результата. Кайфуй от чтения, движения, учебы. Результат придет сам.""",
                "read_time": "8 мин",
                "tags": ["Ментальность", "Путь"]
            },
            {
                "title": "Устойчивость",
                "content": """Главный навык — не падать, а быстро вставать.
Сокращай время между падением и подъемом. Ты не проиграл, пока не перестал пытаться.""",
                "read_time": "10 мин",
                "tags": ["Характер", "Стойкость"]
            }
        ]
    },
    {
        "category": "Окружение и среда",
        "icon": "🌍",
        "articles": [
            {
                "title": "Окружение решает всё",
                "content": """Сделай хорошие действия легкими, а плохие — трудными. Убери триггеры, добавь подсказки.""",
                "read_time": "9 мин",
                "tags": ["Среда", "Привычки"]
            },
            {
                "title": "Цифровая экология",
                "content": """Укроти телефон: серый экран, папки на последнем экране, отключи уведомления.""",
                "read_time": "8 мин",
                "tags": ["Цифра", "Фокус"]
            },
            {
                "title": "Социальный ландшафт",
                "content": """Ты — среднее арифметическое 5 друзей. Расширяй круг общения.""",
                "read_time": "9 мин",
                "tags": ["Люди", "Рост"]
            },
            {
                "title": "Договор с близкими",
                "content": """Не проповедуй, показывай результат. Проси поддержки конкретно.""",
                "read_time": "7 мин",
                "tags": ["Семья", "Коммуникация"]
            }
        ]
    }
]

# ==============================================================================
# РАБОТА С БАЗОЙ ДАННЫХ
# ==============================================================================
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        # Если используется PostgreSQL на Render
        if app.config['DATABASE_FILE'].startswith('postgres'):
            # db = psycopg2.connect(app.config['DATABASE_FILE'])
            # Для простоты примера оставим SQLite, но для продакшена на Render нужен psycopg2
            pass 
        db = g._database = sqlite3.connect(app.config['DATABASE_FILE'] if not app.config['DATABASE_FILE'].startswith('postgres') else 'habitmaster_local.db')
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        c = db.cursor()
        
        # Таблицы
        c.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id TEXT UNIQUE NOT NULL,
            username TEXT, first_name TEXT, photo_url TEXT,
            balance INTEGER DEFAULT 100, xp INTEGER DEFAULT 0, level INTEGER DEFAULT 1, streak INTEGER DEFAULT 0
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT, category TEXT, content TEXT, read_time TEXT, tags TEXT
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS user_reads (
            user_id INTEGER, article_id INTEGER, is_read BOOLEAN DEFAULT 0,
            PRIMARY KEY (user_id, article_id)
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT, price INTEGER, icon TEXT, desc TEXT
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS purchases (
            user_id INTEGER, product_id INTEGER,
            PRIMARY KEY (user_id, product_id)
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS achievements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT, desc TEXT, icon TEXT, condition_val INTEGER
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS user_achievements (
            user_id INTEGER, achievement_id INTEGER,
            PRIMARY KEY (user_id, achievement_id)
        )''')

        # Заполнение данными
        c.execute("SELECT count(*) FROM articles")
        if c.fetchone()[0] == 0:
            print("📚 Загрузка полной базы знаний...")
            for theme in KNOWLEDGE_BASE:
                for art in theme['articles']:
                    tags_str = ",".join(art.get('tags', []))
                    c.execute("INSERT INTO articles (title, category, content, read_time, tags) VALUES (?, ?, ?, ?, ?)",
                              (art['title'], theme['category'], art['content'], art['read_time'], tags_str))
            
        c.execute("SELECT count(*) FROM products")
        if c.fetchone()[0] == 0:
            prods = [("Защита серии", 500, "🛡️", "Сохранит серию"), ("XP Бустер", 300, "⚡", "x2 опыта"), 
                     ("Премиум аватар", 1000, "💎", "Рамка"), ("Набор мотивации", 200, "🔥", "+100 монет")]
            c.executemany("INSERT INTO products (name, price, icon, desc) VALUES (?, ?, ?, ?)", prods)
            
        c.execute("SELECT count(*) FROM achievements")
        if c.fetchone()[0] == 0:
            achs = [("Новичок", "Первая статья", "🌱", 1), ("Книголюб", "10 статей", "📚", 10), ("Богач", "1000 монет", "💰", 1000)]
            c.executemany("INSERT INTO achievements (name, desc, icon, condition_val) VALUES (?, ?, ?, ?)", achs)
            
        db.commit()
        print("✅ База готова!")

# ==============================================================================
# АВТОРИЗАЦИЯ И МАРШРУТЫ
# ==============================================================================
def check_telegram_auth(init_data_str):
    if not init_data_str: return None
    try:
        parsed = urllib.parse.parse_qs(init_data_str)
        hash_val = parsed.get('hash', [''])[0]
        data_list = [f"{k}={parsed[k][0]}" for k in sorted(parsed.keys()) if k != 'hash']
        secret = hashlib.sha256(Config.BOT_TOKEN.encode()).digest()
        hmac_hash = hmac.new(secret, '\n'.join(data_list).encode(), hashlib.sha256).hexdigest()
        if hmac_hash == hash_val:
            return json.loads(parsed.get('user', ['{}'])[0])
    except Exception as e:
        print(f"Auth Error: {e}")
    return None

def login_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if 'user_id' not in session: return redirect(url_for('index'))
        return f(*args, **kwargs)
    return wrap

@app.route('/')
def index():
    init_data = request.args.get('tgWebAppData', '')
    user = check_telegram_auth(init_data)
    
    if user:
        session['user_id'] = str(user['id'])
        session['name'] = user.get('first_name', 'User')
        session['username'] = user.get('username', '')
        session['photo'] = user.get('photo_url', '')
    else:
        session['user_id'] = 'demo_' + str(os.urandom(4).hex())
        session['name'] = 'Гость'
        session['username'] = 'demo'
        session['photo'] = ''
    
    db = get_db()
    db.execute("INSERT OR IGNORE INTO users (telegram_id, username, first_name, photo_url) VALUES (?, ?, ?, ?)",
               (session['user_id'], session['username'], session['name'], session['photo']))
    db.commit()
    return redirect(url_for('home'))

@app.route('/home')
@login_required
def home():
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE telegram_id = ?", (session['user_id'],)).fetchone()
    return render_template_string(HTML_HOME, user=user)

@app.route('/library')
@login_required
def library():
    db = get_db()
    articles = db.execute("SELECT * FROM articles ORDER BY category").fetchall()
    uid = db.execute("SELECT id FROM users WHERE telegram_id = ?", (session['user_id'],)).fetchone()['id']
    reads = [r['article_id'] for r in db.execute("SELECT article_id FROM user_reads WHERE user_id = ?", (uid,)).fetchall()]
    
    cats = {}
    for a in articles:
        d = dict(a); d['is_read'] = a['id'] in reads
        cats.setdefault(a['category'], []).append(d)
    return render_template_string(HTML_LIBRARY, categories=cats, total=len(articles), read_count=len(reads))

@app.route('/shop')
@login_required
def shop():
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE telegram_id = ?", (session['user_id'],)).fetchone()
    uid = user['id']
    bought = [p['product_id'] for p in db.execute("SELECT product_id FROM purchases WHERE user_id = ?", (uid,)).fetchall()]
    
    items = []
    for i in db.execute("SELECT * FROM products").fetchall():
        d = dict(i); d['bought'] = i['id'] in bought; d['can_buy'] = user['balance'] >= i['price']
        items.append(d)
    return render_template_string(HTML_SHOP, items=items, user=user)

@app.route('/stats')
@login_required
def stats():
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE telegram_id = ?", (session['user_id'],)).fetchone()
    top = db.execute("SELECT first_name, xp, level FROM users ORDER BY xp DESC LIMIT 10").fetchall()
    return render_template_string(HTML_STATS, user=user, top=top)

@app.route('/profile')
@login_required
def profile():
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE telegram_id = ?", (session['user_id'],)).fetchone()
    uid = user['id']
    earned = db.execute("SELECT count(*) FROM user_achievements WHERE user_id = ?", (uid,)).fetchone()[0]
    total = db.execute("SELECT count(*) FROM achievements").fetchone()[0]
    return render_template_string(HTML_PROFILE, user=user, earned_ach=earned, total_ach=total)

@app.route('/api/read/<int:aid>', methods=['POST'])
@login_required
def api_read(aid):
    db = get_db()
    uid = db.execute("SELECT id FROM users WHERE telegram_id = ?", (session['user_id'],)).fetchone()['id']
    db.execute("INSERT OR REPLACE INTO user_reads (user_id, article_id, is_read) VALUES (?, ?, 1)", (uid, aid))
    db.execute("UPDATE users SET xp = xp + 10, balance = balance + 5 WHERE id = ?", (uid,))
    db.commit()
    return jsonify({'ok': True})

@app.route('/api/buy/<int:pid>', methods=['POST'])
@login_required
def api_buy(pid):
    db = get_db()
    u = db.execute("SELECT id, balance FROM users WHERE telegram_id = ?", (session['user_id'],)).fetchone()
    p = db.execute("SELECT price FROM products WHERE id = ?", (pid,)).fetchone()
    if u['balance'] >= p['price']:
        db.execute("UPDATE users SET balance = balance - ? WHERE id = ?", (p['price'], u['id']))
        db.execute("INSERT OR IGNORE INTO purchases (user_id, product_id) VALUES (?, ?)", (u['id'], pid))
        if pid == 4: db.execute("UPDATE users SET balance = balance + 100 WHERE id = ?", (u['id'],))
        db.commit()
        return jsonify({'ok': True, 'new_bal': u['balance'] - p['price']})
    return jsonify({'ok': False}), 400

# ==============================================================================
# HTML ШАБЛОНЫ (Встроены)
# ==============================================================================
CSS = """
:root { --bg: #0f0f13; --card: #1e1e24; --accent: #00ff88; --text: #fff; }
* { box-sizing: border-box; margin: 0; padding: 0; font-family: sans-serif; }
body { background: var(--bg); color: var(--text); padding-bottom: 80px; }
.container { max-width: 600px; margin: 0 auto; padding: 20px; }
h1 { color: var(--accent); margin-bottom: 20px; }
.card { background: var(--card); padding: 15px; border-radius: 12px; margin-bottom: 15px; border: 1px solid #333; }
.btn { background: var(--accent); color: #000; border: none; padding: 10px; border-radius: 8px; width: 100%; font-weight: bold; cursor: pointer; margin-top: 10px; }
.btn:disabled { background: #444; color: #888; }
.nav { position: fixed; bottom: 0; left: 0; right: 0; background: var(--card); display: flex; justify-content: space-around; padding: 10px; border-top: 1px solid #333; }
.nav a { color: #aaa; text-decoration: none; font-size: 12px; text-align: center; }
.nav a.active { color: var(--accent); }
.modal { position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.9); z-index: 200; display: none; justify-content: center; align-items: center; padding: 20px; }
.modal.open { display: flex; }
.modal-content { background: var(--card); width: 100%; max-width: 500px; max-height: 80vh; overflow-y: auto; padding: 20px; border-radius: 12px; position: relative; }
.modal-text { white-space: pre-wrap; margin-top: 15px; line-height: 1.6; }
.stat-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.stat-box { background: rgba(255,255,255,0.05); padding: 15px; border-radius: 10px; text-align: center; }
.stat-val { font-size: 24px; font-weight: bold; color: var(--accent); }
"""

HTML_BASE = f"""
<!DOCTYPE html>
<html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>HabitMaster</title><style>{CSS}</style>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<script>window.Telegram.WebApp.ready(); window.Telegram.WebApp.expand();</script>
</head><body><div class="container">{{{{ block_content }}}}</div>
<nav class="nav">
<a href="/home" class="{{{{ 'active' if request.endpoint == 'home' else '' }}}}" >🏠<br>Главная</a>
<a href="/library" class="{{{{ 'active' if request.endpoint == 'library' else '' }}}}" >📚<br>Библиотека</a>
<a href="/shop" class="{{{{ 'active' if request.endpoint == 'shop' else '' }}}}" >🛒<br>Магазин</a>
<a href="/stats" class="{{{{ 'active' if request.endpoint == 'stats' else '' }}}}" >📊<br>Топ</a>
<a href="/profile" class="{{{{ 'active' if request.endpoint == 'profile' else '' }}}}" >👤<br>Профиль</a>
</nav>
<div class="modal" id="modal"><div class="modal-content">
<button onclick="document.getElementById('modal').classList.remove('open')" style="position:absolute;right:15px;top:15px;background:none;border:none;color:#fff;font-size:24px;cursor:pointer;">×</button>
<h2 id="mTitle" style="color:var(--accent)"></h2><div id="mMeta" style="font-size:12px;color:#888"></div>
<div id="mText" class="modal-text"></div>
<button class="btn" id="mBtn" onclick="markRead()">Отметить прочитанным (+10 XP)</button>
</div></div>
<script>
let curId=null;
function openArt(id,t,tim,c,r){{ curId=id; document.getElementById('mTitle').innerText=t; document.getElementById('mMeta').innerText='⏱ '+tim; document.getElementById('mText').innerText=c; const b=document.getElementById('mBtn'); if(r){{ b.disabled=true;b.innerText='✓ Прочитано';b.style.background='#444'; }}else{{ b.disabled=false;b.innerText='Отметить прочитанным (+10 XP)';b.style.background='var(--accent)'; }} document.getElementById('modal').classList.add('open'); }}
async function markRead(){{ if(!curId)return; const r=await fetch('/api/read/'+curId,{{method:'POST'}}); const d=await r.json(); if(d.ok){{ alert('Статья прочитана! +10 XP'); location.reload(); }} }}
async function buyItem(id){{ if(!confirm('Купить?'))return; const r=await fetch('/api/buy/'+id,{{method:'POST'}}); const d=await r.json(); if(d.ok){{ alert('Куплено!'); location.reload(); }}else{{ alert('Не хватает монет!'); }} }}
</script>
</body></html>
"""

HTML_HOME = """{% extends "base" %}{% block block_content %}
<h1>Привет, {{ user.first_name }}!</h1>
<div style="background:rgba(0,255,136,0.1); color:var(--accent); padding:10px; border-radius:20px; display:inline-block; margin-bottom:20px; font-weight:bold;">💰 {{ user.balance }} монет</div>
<div class="stat-grid">
<div class="stat-box"><div class="stat-val">{{ user.level }}</div><div>Уровень</div></div>
<div class="stat-box"><div class="stat-val">{{ user.xp }}</div><div>XP</div></div>
<div class="stat-box"><div class="stat-val">{{ user.streak }}</div><div>Серия</div></div>
<div class="stat-box"><div class="stat-val">🔥</div><div>В игре</div></div>
</div>
<div class="card" style="margin-top:20px;"><h3>Твой путь</h3><p style="color:#aaa; margin-top:10px;">Читай статьи, выполняй привычки и покупай бустеры.</p></div>
<h3 style="margin:20px 0 15px;">Быстрый доступ</h3>
<div class="card" onclick="location.href='/library'" style="cursor:pointer; display:flex; align-items:center; gap:15px;"><div style="font-size:30px;">📚</div><div><b>Библиотека</b><br><small style="color:#888">Читать и получать XP</small></div></div>
<div class="card" onclick="location.href='/shop'" style="cursor:pointer; display:flex; align-items:center; gap:15px;"><div style="font-size:30px;">🛒</div><div><b>Магазин</b><br><small style="color:#888">Тратить монеты</small></div></div>
{% endblock %}"""

HTML_LIBRARY = """{% extends "base" %}{% block block_content %}
<h1>Библиотека</h1><p style="margin-bottom:20px;">Прочитано: {{ read_count }}/{{ total }}</p>
{% for cat, arts in categories.items() %}
<h3 style="color:var(--accent); margin:20px 0 10px;">📂 {{ cat }}</h3>
{% for art in arts %}
<div class="card" onclick="openArt({{ art.id }}, '{{ art.title }}', '{{ art.read_time }}', '{{ art.content|replace("'", "\\'")|replace('\n', '\\n') }}', {{ 'true' if art.is_read else 'false' }})" style="cursor:pointer;">
<div style="display:flex; justify-content:space-between;"><b>{{ art.title }}</b><span style="background:#333; padding:2px 8px; border-radius:4px; font-size:12px;">{{ '✓' if art.is_read else art.read_time }}</span></div>
<p style="font-size:13px; color:#aaa; margin-top:5px;">{{ art.content[:80] }}...</p>
</div>
{% endfor %}{% endfor %}
{% endblock %}"""

HTML_SHOP = """{% extends "base" %}{% block block_content %}
<h1>Магазин</h1><div style="color:var(--accent); font-weight:bold; margin-bottom:15px; font-size:20px;">💰 {{ user.balance }}</div>
{% for item in items %}
<div class="card" style="display:flex; align-items:center; gap:15px;">
<div style="font-size:30px; background:rgba(255,255,255,0.05); width:50px; height:50px; display:flex; align-items:center; justify-content:center; border-radius:10px;">{{ item.icon }}</div>
<div style="flex:1;"><b>{{ item.name }}</b><br><small style="color:#aaa">{{ item.desc }}</small><br><span style="color:var(--accent); font-weight:bold;">{{ item.price }} монет</span></div>
<div style="width:80px;">
{% if item.bought %}<button class="btn" disabled style="padding:5px; font-size:12px;">Куплено</button>
{% elif item.can_buy %}<button class="btn" onclick="buyItem({{ item.id }})" style="padding:5px; font-size:12px;">Купить</button>
{% else %}<button class="btn" disabled style="background:#444; padding:5px; font-size:12px;">Нет денег</button>{% endif %}
</div></div>{% endfor %}
{% endblock %}"""

HTML_STATS = """{% extends "base" %}{% block block_content %}
<h1>Рейтинг</h1><div class="card"><h3 style="color:var(--accent);">Топ игроков</h3>
{% for p in top %}
<div style="display:flex; justify-content:space-between; padding:10px 0; border-bottom:1px solid #333;">
<span>#{{ loop.index }} {{ p.first_name }} (Lvl {{ p.level }})</span><span style="color:var(--accent); font-weight:bold;">{{ p.xp }} XP</span>
</div>{% endfor %}</div>
<div class="card" style="margin-top:20px;"><h3>Твоя статистика</h3>
<div style="display:flex; justify-content:space-between; padding:10px 0;"><span>Уровень</span><b>{{ user.level }}</b></div>
<div style="display:flex; justify-content:space-between; padding:10px 0;"><span>Опыт</span><b>{{ user.xp }}</b></div>
<div style="display:flex; justify-content:space-between; padding:10px 0;"><span>Баланс</span><b>{{ user.balance }}</b></div>
</div>{% endblock %}"""

HTML_PROFILE = """{% extends "base" %}{% block block_content %}
<h1>Профиль</h1>
<div class="card" style="text-align:center; padding:30px 20px;">
<div style="width:80px; height:80px; background:#333; border-radius:50%; margin:0 auto 15px; display:flex; align-items:center; justify-content:center; font-size:30px; border:3px solid var(--accent);">{{ user.first_name[0] }}</div>
<h2>{{ user.first_name }}</h2><p style="color:#888;">@{{ user.username or 'anon' }}</p><p style="color:#666; font-size:12px;">ID: {{ user.telegram_id }}</p>
</div>
<div class="stat-grid" style="margin-top:20px;">
<div class="stat-box"><div class="stat-val">{{ earned_ach }}/{{ total_ach }}</div><div>Достижения</div></div>
<div class="stat-box"><div class="stat-val">{{ user.streak }}</div><div>Дней подряд</div></div>
</div>{% endblock %}"""

def render_template_string(template, **kwargs):
    from flask import render_template_string as rts
    return rts(template.replace('{{ block_content }}', '{% block content %}{% endblock %}'), **kwargs)

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=Config.DEBUG_MODE)
