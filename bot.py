#!/usr/bin/env python3
"""
КАВКАЗСКИЙ БОТ ДЛЯ МУЖСКОЙ ГРУППЫ
Автор: Братский джамаат
"""

import logging
import random
import re
import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any

from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
    CallbackQueryHandler,
)

# ========== НАСТРОЙКИ ==========
TOKEN = "8542157802:AAEINyWpeetRCT9qJ_0QnSz2bh8q39PEl60"  # ← ЗАМЕНИТЕ НА СВОЙ ТОКЕН!

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Файл для сохранения состояния бота
STATE_FILE = "bot_state.json"

# Глобальные настройки бота
BOT_SETTINGS = {
    "active": True,  # Бот активен по умолчанию
    "silent_mode": False,  # Тихий режим
    "groups_active": {},  # Состояние по группам {chat_id: True/False}
    "admin_only": False,  # Только для админов
}

# Загружаем сохранённое состояние
def load_state():
    """Загрузить состояние бота из файла"""
    global BOT_SETTINGS
    try:
        if os.path.exists(STATE_FILE):
            with open(STATE_FILE, 'r', encoding='utf-8') as f:
                saved_state = json.load(f)
                BOT_SETTINGS.update(saved_state)
                logger.info("Состояние бота загружено из файла")
    except Exception as e:
        logger.error(f"Ошибка при загрузке состояния: {e}")

def save_state():
    """Сохранить состояние бота в файл"""
    try:
        with open(STATE_FILE, 'w', encoding='utf-8') as f:
            json.dump(BOT_SETTINGS, f, ensure_ascii=False, indent=2)
        logger.info("Состояние бота сохранено")
    except Exception as e:
        logger.error(f"Ошибка при сохранении состояния: {e}")

# Загружаем состояние при старте
load_state()

# Контекст пользователей
user_contexts: Dict[int, Dict] = {}
conversation_history: Dict[int, List[Dict]] = {}

# ========== ФУНКЦИИ ДЛЯ УПРАВЛЕНИЯ АКТИВНОСТЬЮ ==========

def is_bot_active(chat_id: Optional[int] = None) -> bool:
    """Проверить, активен ли бот в чате/группе"""
    if not BOT_SETTINGS["active"]:
        return False

    if chat_id is not None:
        # Проверяем настройки для конкретной группы
        return BOT_SETTINGS["groups_active"].get(str(chat_id), True)

    return True

def set_bot_active(active: bool, chat_id: Optional[int] = None):
    """Установить активность бота"""
    if chat_id is not None:
        BOT_SETTINGS["groups_active"][str(chat_id)] = active
    else:
        BOT_SETTINGS["active"] = active

    save_state()
    logger.info(f"Бот {'активирован' if active else 'деактивирован'} "
                f"{f'в чате {chat_id}' if chat_id else 'глобально'}")

def toggle_silent_mode(active: bool):
    """Включить/выключить тихий режим"""
    BOT_SETTINGS["silent_mode"] = active
    save_state()
    logger.info(f"Тихий режим {'включен' if active else 'выключен'}")

def is_admin(update: Update) -> bool:
    """Проверить, является ли пользователь администратором"""
    user = update.effective_user
    chat = update.effective_chat

    # В личных сообщениях считаем админом
    if chat.type in ["private", "bot"]:
        return True

    # В группах проверяем права
    try:
        member = update.effective_chat.get_member(user.id)
        return member.status in ['creator', 'administrator']
    except:
        return False

# ========== БАЗА ДАННЫХ КАВКАЗСКОЙ МУДРОСТИ ==========

# Приветствия по-кавказски
GREETINGS = [
    "Ассаламу алейкум, братан! 🤲",
    "Салам алейкум, джамаат! 🏔️",
    "Маршалла ду хьоьга! (Здравствуй, брат!)",
    "Салам, йигит! 💪",
    "Ахьмад, стха! (Привет, брат!)"
]

# Кавказская мудрость
WISDOM = [
    "В горах говорят: «Честь дороже жизни» 👑",
    "Аксакалы учат: «Слово джигита - закон» 🤝",
    "Старики говаривали: «Один в поле не воин, а джамаат - крепость» 🏰",
    "Машалла! Терпение - ключ от Рая 🗝️",
    "У нас говорят: «Умный промолчит, глупый скажет» 🤫",
    "Помни: «Кто родителей почитает, того и Аллах любит» 👨👩",
    "«Смелость города берет, а мудрость удерживает» 🏹",
    "«Лучше быть первым в ауле, чем последним в городе» 🏞️"
]

# Поддержка для братьев
SUPPORT = [
    "Эй, братан! Не вешай нос! Помни: за каждой горой - долина! 🏔️➡️🌄",
    "Бро, в Дагестане говорят: «Слезы высохнут, а честь останется» 💧➡️👑",
    "Держись, джамаат! Ты же горец - кровь воинов в тебе! ⚔️",
    "Сабур, брат! Сабур! Терпение вознаграждается 🕰️",
    "Аллах испытает только сильных! Значит, ты сильный! 💪",
    "Вспомни наших дедов - они через что прошли! Ты справишься! 🦅",
    "Не кисни, земляк! Завтра новый кураж! ☀️",
    "Как говорят в Чечне: «Йоьхь тхо!» (Держись, брат!) 🤜🤛"
]

# Шутки и приколы для разрядки
JOKES = [
    "Что говорит лезгин, когда заводит BMW? - «Бах-ма-вах!» 🚗",
    "Почему джигит всегда берет с собой двух друзей? Чтобы один сказал «машалла», а второй «иншааллах»! 😄",
    "Как отличить кавказского студента? Он знает три языка: родной, русский и язык жестов в общежитии! 🎓",
    "Что такое кавказский Wi-Fi? Когда весь аул знает твой пароль от соседа! 📡",
    "Почему горцы не боятся высоты? Потому что они родились выше облаков! ☁️"
]

# Тосты
TOASTS = [
    "За наш джамаат! Чтобы всегда держались вместе! 🤝",
    "За горы наши! Чтобы всегда стояли! 🏔️",
    "За честь мужскую! Чтобы никогда не теряли! 👑",
    "За братьев! Чтобы всегда поддерживали! 💪",
    "За предков! Чтобы помнили и чтили! 🕊️"
]

# Кавказские рецепты
RECIPES = {
    "чай": """
🫖 **КАВКАЗСКИЙ ЧАЙ:**
Ингредиенты:
• Горный чай
• Чабрец (зира)
• Мята
• Мед
• Лимон

Как готовить:
1. Вскипятить воду в турке
2. Добавить чай и травы
3. Настаивать 7 минут
4. Добавить мед (не в кипяток!)
5. Пить медленно, думая о горах

Эффект: Успокаивает душу, проясняет ум! ✨
""",

    "шашлык": """
🍖 **СЕКРЕТНЫЙ ШАШЛЫК:**
Маринад:
• Лук (много!)
• Соль, перец
• Кинза
• Гранатовый сок
• Кефир (секретный ингредиент)

Правила:
1. Мясо резать крупно
2. Мариновать 12 часов
3. Жарить на углях, не на огне
4. Переворачивать каждые 5 мин
5. Подавать с лавашом и зеленью

Совет: Шашлык должен «потеть», а не гореть! 🔥
""",

    "хинкал": """
🥟 **ДАГЕСТАНСКИЙ ХИНКАЛ:**
Тесто:
• Мука
• Вода
• Соль
• Яйцо

Секреты:
1. Тесто должно отдыхать
2. Раскатывать тонко
3. Варить в кипящей воде
4. Подавать с бараниной и бульоном
5. Обязательно - чесночная заправка

Помни: Хинкал - это состояние души! ❤️
"""
}

# ========== БАЗА ЗНАНИЙ ДЛЯ ГЛУБОКОГО ОБЩЕНИЯ И ОТНОШЕНИЙ ==========

# Фразы для начала глубоких разговоров
DEEP_CONVERSATION_STARTERS = [
    "Брат, скажи честно... что сейчас самое важное в твоей жизни? 🤔",
    "Если бы ты мог изменить что-то одно в своей жизни, что бы это было? 💭",
    "О чём ты чаще всего думаешь перед сном? 🌙",
    "Что для тебя значит быть настоящим мужчиной в наше время? 👨‍🦳",
    "Есть ли у тебя мечта, о которой ты никому не рассказывал? ✨",
    "Что тебя больше всего беспокоит в последнее время? 🧠",
    "Как ты определяешь для себя успех? 🏆",
]

# Советы по общению с девушками в современных реалиях
RELATIONSHIP_ADVICE = {
    "modern_dating": {
        "title": "💑 Знакомства в цифровую эпоху",
        "advice": [
            "Будь собой, но показывай лучшую версию себя. Девушки ценят искренность.",
            "В соцсетях - не только лайки. Пиши осмысленные сообщения, интересуйся её жизнью.",
            "Предлагай реальные встречи. Виртуальное общение не заменит взгляда в глаза.",
            "Уважай её личное пространство. Не пиши каждые 5 минут, если не отвечает.",
            "Будь джентльменом. Открыть дверь, подать руку - это не старо, это уважение."
        ]
    },
    "communication": {
        "title": "💬 Искусство общения",
        "advice": [
            "Слушай больше, чем говоришь. Девушки ценят, когда их действительно слышат.",
            "Задавай открытые вопросы: 'Что тебя вдохновляет?' вместо 'Как дела?'",
            "Говори о чувствах, но без жалости к себе. 'Мне было приятно...' вместо 'Ты меня игнорируешь'.",
            "Избегай клише и шаблонных комплиментов. Заметил деталь - скажи об этом.",
            "Юмор - твой союзник, но не переходи на сарказм и колкости."
        ]
    },
    "respect_tradition": {
        "title": "🕌 Уважение традиций и современность",
        "advice": [
            "Знакомь с семьёй, когда отношения станут серьёзными. Это показывает твои намерения.",
            "Уважай её религиозные взгляды, даже если они отличаются от твоих.",
            "Будь готов к диалогу между традициями и современными ценностями.",
            "Проявляй уважение к её родителям - это многое говорит о тебе.",
            "Сохраняй свои принципы, но будь гибким в мелочах."
        ]
    },
    "self_development": {
        "title": "💪 Работа над собой",
        "advice": [
            "Развивайся духовно и интеллектуально. Умный мужчина - это привлекательно.",
            "Заботься о здоровье и внешнем виде. Это не нарциссизм, а уважение к себе.",
            "Имей своё дело или цель в жизни. Целеустремлённость - важное качество.",
            "Учись готовить! Умение сделать вкусный ужин покоряет сердца.",
            "Развивай эмоциональный интеллект. Умей распознавать и выражать чувства."
        ]
    },
    "serious_relationships": {
        "title": "❤️ Серьёзные отношения",
        "advice": [
            "Будь честен о своих намерениях с самого начала.",
            "Учись решать конфликты спокойно, без криков и обвинений.",
            "Поддерживай её мечты и цели, как свои собственные.",
            "Находи баланс между личным пространством и совместным временем.",
            "Помни: отношения - это не 50/50, а 100/100 от каждого."
        ]
    }
}

# Мудрость о жизни и отношениях
LIFE_WISDOM = {
    "family": [
        "Семья - это не просто кровные узы, это люди, которые принимают тебя любым. 👨‍👩‍👧‍👦",
        "Уважение к родителям - основа твоего благополучия. Благословение отца и матери сильнее любой молитвы. 🙏",
        "Будь опорой для младших братьев и сестёр. Они смотрят на тебя и учатся жизни. 👦👧",
        "В семье главное - не кто прав, а чтобы все были счастливы. ❤️",
        "Традиции важны, но слепая приверженность им может разрушить отношения. Ищи баланс. ⚖️"
    ],
    "friendship": [
        "Настоящий друг не тот, кто всегда соглашается, а тот, кто говорит правду, даже когда она горькая. 👊",
        "В дружбе, как и в любви, важна искренность. Не бойся показать свою уязвимость. 🤝",
        "Друзья детства - это бриллианты, новые друзья - золото. Цени и тех, и других. 💎",
        "Если друг в беде - будь рядом. Не словами, а делами. 🛠️",
        "Умей прощать друзей. Все мы ошибаемся. 🌈"
    ],
    "self_love": [
        "Полюби себя, чтобы уметь любить других. Это не эгоизм, а необходимость. 💖",
        "Твоё счастье не должно зависеть от других людей. Найди его внутри себя. ☀️",
        "Принимай свои недостатки. Совершенных людей не существует. 🌸",
        "Иногда нужно побыть одному, чтобы понять, кто ты и чего хочешь. 🧘",
        "Заботься о своём психическом здоровье так же, как о физическом. 🧠"
    ],
    "success": [
        "Успех - это не только деньги и статус. Это гармония во всех сферах жизни. 🌟",
        "Маленькие шаги каждый день важнее больших скачков раз в год. 🐢",
        "Не сравнивай свой путь с чужим. У каждого своя дорога и своё время. 🛣️",
        "Настоящий успех - когда ты просыпаешься с радостью и засыпаешь с благодарностью. 😴",
        "Помни: Аллах даёт испытания по силам. Трудности - это ступени к успеху. 🪜"
    ]
}

# Эмоциональная поддержка
EMOTIONAL_SUPPORT = {
    "sad": [
        "Позволь себе погрустить, брат. Это нормально. Слёзы очищают душу. 😢",
        "Тёмные ночи делают звёзды ярче. Эта грусть тоже пройдёт. 🌟",
        "Иногда нужно просто посидеть в тишине и почувствовать свою боль. Так она уходит. 🕊️",
        "Ты не один в своих чувствах. Многие проходят через это. Мы сильнее, чем кажемся. 💪",
        "Напиши свои мысли на бумаге. Иногда слова на бумаге легче, чем в голове. 📝"
    ],
    "anxious": [
        "Дыши глубоко, брат. Вдох-выдох. Этот момент пройдёт. 🌬️",
        "Раздели большую проблему на маленькие шаги. Так легче идти. 👣",
        "Что самое страшное может случиться? Чаще всего наши страхи преувеличены. 👻",
        "Сосредоточься на том, что можешь контролировать. Остальное отпусти. 🎈",
        "Вспомни трудности, которые ты уже преодолел. Ты справишься и с этим. 🏆"
    ],
    "lonely": [
        "Одиночество - это возможность узнать себя лучше. Используй это время. 🕯️",
        "Позвони старому другу. Иногда нужно сделать первый шаг. 📞",
        "Выйди на природу. Горы и деревья - лучшие слушатели. 🌲",
        "Запишись на курсы или в спортзал. Новые знакомства ждут тебя. 🏋️",
        "Помни: ты всегда можешь поговорить со мной. Я здесь для тебя. 💬"
    ],
    "angry": [
        "Гнев - это нормально, но важно как ты его выражаешь. 🧘",
        "Сделай 10 глубоких вдохов прежде чем ответить. Это помогает. 🌬️",
        "Попробуй выплеснуть эмоции через спорт. Бег, бокс, борьба - всё помогает. 🥊",
        "Спроси себя: 'Будет ли это важно через год?' Часто ответ 'нет'. 📅",
        "Иногда лучше промолчать, чем сказать то, о чём пожалеешь. 🤫"
    ]
}

# Ответы на благодарность
THANKS_RESPONSES = [
    "Не за что, братан! 🤝",
    "Всегда пожалуйста! Мы же джамаат! 🏔️",
    "Рахмат и тебе! 💪",
    "Баркала! Обращайся! ❤️"
]

# Общие ответы
GENERAL_RESPONSES = [
    "Ясенец, братан? Говори, слушаю! 👂",
    "Что на сердце, джамаат? 💬",
    "Рассказывай, не держи в себе! 🗣️",
    "Слушаю тебя, брат! ❤️"
]

# Вопросы о делах
HOW_ARE_YOU_RESPONSES = [
    "Альхамдулиллах, нормально! А ты как, братан? 🏔️",
    "Машалла, всё хорошо! Как твои дела? 💪",
    "Слава Аллаху, отлично! Рассказывай про себя! 😄"
]

# Команды для группы
GROUP_COMMANDS_INFO = """
🎯 **КОМАНДЫ ДЛЯ ГРУППЫ:**

**Основные:**
/start - Приветствие и настройка
/help - Помощь и команды
/wisdom - Мудрость аксакалов
/support - Поддержка брату
/joke - Кавказский юмор

**Управление ботом (только админы):**
/on - Включить бота в этой группе
/off - Выключить бота в этой группе
/silent - Тихий режим (только на команды)
/active - Активный режим (реагирует на сообщения)
/status - Статус бота

**Для глубокого общения:**
/deeptalk - Поговорить по душам
/advice - Советы по отношениям
/mood - Проверить настроение
/reset - Сбросить разговор

**Для группы:**
/roll - Бросить кубик (для решений)
/toast - Тост для компании
/time - Текущее время

**Развлечения:**
/dance - Включить лезгинку! 💃
/tea - Рецепт кавказского чая
/shashlik - Секрет шашлыка

**Говори со мной как с братом - я понимаю контекст и эмоции!** 🏔️
"""

# ========== ФУНКЦИИ ДЛЯ УПРАВЛЕНИЯ КОНТЕКСТОМ ==========

def get_user_context(user_id: int) -> Dict:
    """Получить или создать контекст пользователя"""
    if user_id not in user_contexts:
        user_contexts[user_id] = {
            "state": "initial",
            "mood": "neutral",
            "last_topic": None,
            "message_count": 0,
            "trust_level": 0,
            "last_active": datetime.now(),
            "emotional_state": {
                "happiness": 5,
                "stress": 5,
                "confidence": 5,
                "loneliness": 5
            },
            "conversation_depth": 0
        }
    return user_contexts[user_id]

def update_user_context(user_id: int, updates: Dict):
    """Обновить контекст пользователя"""
    context = get_user_context(user_id)
    context.update(updates)
    context["last_active"] = datetime.now()
    context["message_count"] += 1

    # Увеличиваем уровень доверия при глубоких разговорах
    if context.get("conversation_depth", 0) > 2:
        context["trust_level"] = min(context.get("trust_level", 0) + 0.1, 10)

def add_to_history(user_id: int, role: str, text: str):
    """Добавить сообщение в историю"""
    if user_id not in conversation_history:
        conversation_history[user_id] = []

    conversation_history[user_id].append({
        "role": role,
        "text": text,
        "timestamp": datetime.now(),
        "topic": get_user_context(user_id).get("last_topic")
    })

    # Ограничиваем историю 15 последними сообщениями
    if len(conversation_history[user_id]) > 15:
        conversation_history[user_id] = conversation_history[user_id][-15:]

# ========== АНАЛИЗ СООБЩЕНИЙ ==========

def analyze_message_with_context(text: str, user_context: Dict) -> Tuple[str, Dict[str, Any]]:
    """Анализировать сообщение с учётом контекста"""
    text_lower = text.lower()

    # Детектор эмоций
    emotion_scores = {
        "sad": len(re.findall(r'\b(грустно|печаль|тоска|плач|слез|несчаст)\w*\b', text_lower)),
        "happy": len(re.findall(r'\b(рад|счастлив|весел|ура|крут|супер|отлич)\w*\b', text_lower)),
        "angry": len(re.findall(r'\b(зло|злюсь|бесит|раздражает|ненавижу|ярость)\w*\b', text_lower)),
        "anxious": len(re.findall(r'\b(страх|боюсь|тревог|волнуюсь|паник|нервнич)\w*\b', text_lower)),
        "lonely": len(re.findall(r'\b(один|одинок|покинут|никто|некому)\w*\b', text_lower)),
        "love": len(re.findall(r'\b(любов|любим|сердце|чувства|отношен)\w*\b', text_lower)),
    }

    # Определение доминирующей эмоции
    dominant_emotion = max(emotion_scores.items(), key=lambda x: x[1])
    dominant_emotion = dominant_emotion[0] if dominant_emotion[1] > 0 else "neutral"

    # Детектор тем
    topics = []
    topic_keywords = {
        "relationships": ['девушк', 'женщин', 'любов', 'отношен', 'свидан', 'брак', 'семь'],
        "family": ['семь', 'родител', 'мать', 'отец', 'брат', 'сестр', 'родствен'],
        "work": ['работ', 'карьер', 'начальник', 'зарплат', 'проект', 'офис', 'бизнес'],
        "friendship": ['друг', 'подруг', 'компани', 'общени', 'предат', 'довери'],
        "spiritual": ['аллах', 'вера', 'религи', 'молитв', 'грех', 'душ', 'бог'],
        "self_development": ['развит', 'учусь', 'учёб', 'книг', 'курс', 'навык', 'рост'],
    }

    for topic, keywords in topic_keywords.items():
        if any(keyword in text_lower for keyword in keywords):
            topics.append(topic)

    # Определение типа сообщения
    message_type = "casual"
    if dominant_emotion != "neutral" and emotion_scores[dominant_emotion] > 1:
        message_type = "emotional"
    elif any(word in text_lower for word in ['совет', 'помощь', 'помоги', 'что делать', 'как быть']):
        message_type = "asking_advice"
    elif any(word in text_lower for word in ['почему', 'зачем', 'в чём смысл', 'философ']):
        message_type = "philosophical"
    elif len(topics) > 0 and len(text.split()) > 8:
        message_type = "deep_topic"
    elif text_lower.startswith(('салам', 'ассаламу', 'привет', 'здравств')):
        message_type = "greeting"

    return message_type, {
        "emotion": dominant_emotion,
        "topics": topics,
        "word_count": len(text.split()),
        "is_question": text.strip().endswith('?'),
        "contains_problem": any(word in text_lower for word in ['проблем', 'трудност', 'сложно', 'не могу', 'не знаю'])
    }

# ========== ГЕНЕРАТОР ОТВЕТОВ ==========

def generate_intelligent_response(
        message_type: str,
        analysis: Dict[str, Any],
        user_context: Dict,
        original_text: str
) -> str:
    """Генерация интеллектуального ответа"""

    trust_level = user_context.get("trust_level", 0)
    conversation_depth = user_context.get("conversation_depth", 0)

    # Ответы на приветствия
    if message_type == "greeting":
        greeting = random.choice(GREETINGS)
        if conversation_depth > 0:
            return f"{greeting}\nРад снова тебя видеть, братан! Как жизнь? 🏔️"
        return greeting

    # Эмоциональные ответы
    elif message_type == "emotional":
        emotion = analysis["emotion"]
        if emotion in EMOTIONAL_SUPPORT:
            response = random.choice(EMOTIONAL_SUPPORT[emotion])
            if trust_level > 3 and conversation_depth > 2:
                response += "\n\n" + random.choice([
                    "Хочешь рассказать подробнее? Иногда проговаривание помогает.",
                    "Я здесь, чтобы слушать. Говори, что на душе.",
                    "Знаешь, через это проходят многие. Ты не один."
                ])
            return response

    # Запрос советов
    elif message_type == "asking_advice":
        topics = analysis.get("topics", [])
        if "relationships" in topics:
            # Выбираем случайную тему отношений
            topic_key = random.choice(list(RELATIONSHIP_ADVICE.keys()))
            advice = RELATIONSHIP_ADVICE[topic_key]
            response = f"**{advice['title']}**\n\n"
            response += random.choice(advice["advice"])
            if trust_level > 2:
                response += f"\n\nХочешь обсудить это подробнее? 💬"
            return response
        elif topics:
            # Мудрость по теме
            topic = topics[0]
            if topic in LIFE_WISDOM:
                return random.choice(LIFE_WISDOM[topic])

    # Философские вопросы
    elif message_type == "philosophical":
        return random.choice([
            "Жизнь - это не ответы, а вопросы. И в этом её красота. 🌌",
            "Иногда нужно просто жить, а не искать смысл в каждом шаге. 🚶",
            "Мудрость приходит, когда ты перестаёшь искать её и начинаешь жить. 🧘",
        ])

    # Глубокие темы
    elif message_type == "deep_topic":
        topics = analysis.get("topics", [])
        if topics:
            deep_questions = [
                f"А как ты сам относишься к этой теме? Что для тебя {topics[0]}?",
                f"Были ли у тебя случаи, когда {topics[0]} особенно сильно повлияли на твою жизнь?",
                f"Как ты думаешь, что самое важное в {topics[0]} для мужчины в наше время?",
            ]
            return random.choice(deep_questions)

    # Для начала разговора
    if conversation_depth < 2:
        if analysis["is_question"]:
            return random.choice([
                "Интересный вопрос, брат. Дай подумать... 🤔",
                "Хм, ты затронул важную тему. Давай обсудим? 💭",
            ])
        else:
            return random.choice([
                "Понимаю тебя, братан. Хочешь рассказать подробнее? 👂",
                "Чувствую, что это не просто слова. Что на самом деле у тебя на душе? ❤️",
            ])

    # Универсальный ответ для глубоких разговоров
    if conversation_depth > 3:
        return random.choice([
            "Чем больше мы говорим, тем больше понимаю, что у нас много общего, брат. 👊",
            "Спасибо за этот разговор. Такие беседы очищают душу. 🕊️",
        ])

    # Если ничего не подошло
    return random.choice(GENERAL_RESPONSES)

# ========== КЛАВИАТУРЫ ==========

def get_main_keyboard():
    """Главное меню"""
    keyboard = [
        [KeyboardButton("Мудрость 👳"), KeyboardButton("Поддержка 💪")],
        [KeyboardButton("Юмор 😄"), KeyboardButton("Рецепты 🍖")],
        [KeyboardButton("Поговорить по душам 💬"), KeyboardButton("Советы по отношениям 💑")],
        [KeyboardButton("Лезгинка 💃"), KeyboardButton("Помощь ❓")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def get_recipe_keyboard():
    """Клавиатура рецептов"""
    keyboard = [
        [KeyboardButton("Чай 🫖"), KeyboardButton("Шашлык 🍖")],
        [KeyboardButton("Хинкал 🥟"), KeyboardButton("Назад ↩️")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def get_relationship_advice_keyboard():
    """Клавиатура советов по отношениям"""
    keyboard = [
        [InlineKeyboardButton("💑 Знакомства", callback_data="advice_modern_dating")],
        [InlineKeyboardButton("💬 Общение", callback_data="advice_communication")],
        [InlineKeyboardButton("🕌 Традиции", callback_data="advice_respect_tradition")],
        [InlineKeyboardButton("💪 Саморазвитие", callback_data="advice_self_development")],
        [InlineKeyboardButton("❤️ Серьёзные отношения", callback_data="advice_serious_relationships")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_deep_talk_keyboard():
    """Клавиатура для глубокого общения"""
    keyboard = [
        [KeyboardButton("Как дела? ❓"), KeyboardButton("Что нового? 📰")],
        [KeyboardButton("Проблемы в жизни 🆘"), KeyboardButton("Философские вопросы 🤔")],
        [KeyboardButton("Мужские темы 👊"), KeyboardButton("Назад ↩️")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def get_admin_keyboard():
    """Клавиатура для администраторов"""
    keyboard = [
        [KeyboardButton("/on - Включить бота"), KeyboardButton("/off - Выключить бота")],
        [KeyboardButton("/silent - Тихий режим"), KeyboardButton("/active - Активный режим")],
        [KeyboardButton("/status - Статус"), KeyboardButton("Назад ↩️")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

# ========== КОМАНДЫ УПРАВЛЕНИЯ БОТОМ ==========

async def bot_on(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Включить бота в группе"""
    chat_id = update.effective_chat.id

    # Проверка прав администратора
    if not is_admin(update):
        await update.message.reply_text(
            "❌ Только администраторы могут управлять ботом!",
            reply_markup=get_main_keyboard()
        )
        return

    set_bot_active(True, chat_id)

    await update.message.reply_text(
        "✅ *Бот включён в этой группе!*\n\n"
        "Теперь я буду отвечать на команды и сообщения. Используйте:\n"
        "• /off - чтобы выключить меня\n"
        "• /silent - тихий режим\n"
        "• /active - активный режим\n\n"
        "Ассаламу алейкум, братья! 🏔️",
        parse_mode='Markdown',
        reply_markup=get_main_keyboard()
    )

async def bot_off(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Выключить бота в группе"""
    chat_id = update.effective_chat.id

    # Проверка прав администратора
    if not is_admin(update):
        await update.message.reply_text(
            "❌ Только администраторы могут управлять ботом!",
            reply_markup=get_main_keyboard()
        )
        return

    set_bot_active(False, chat_id)

    await update.message.reply_text(
        "🔇 *Бот выключен в этой группе!*\n\n"
        "Я больше не буду отвечать на сообщения. Чтобы включить меня обратно, используйте /on\n\n"
        "До встречи, братья! ИншаАллах 🤲",
        parse_mode='Markdown'
    )

async def silent_mode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Включить тихий режим"""
    chat_id = update.effective_chat.id

    # Проверка прав администратора
    if not is_admin(update):
        await update.message.reply_text(
            "❌ Только администраторы могут управлять ботом!",
            reply_markup=get_main_keyboard()
        )
        return

    toggle_silent_mode(True)

    await update.message.reply_text(
        "🔕 *Тихий режим включён!*\n\n"
        "Я буду отвечать только на команды, начинающиеся с /\n"
        "Чтобы вернуть обычный режим, используйте /active\n\n"
        "Слушаю ваши команды! 👂",
        parse_mode='Markdown',
        reply_markup=get_main_keyboard()
    )

async def active_mode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Включить активный режим"""
    chat_id = update.effective_chat.id

    # Проверка прав администратора
    if not is_admin(update):
        await update.message.reply_text(
            "❌ Только администраторы могут управлять ботом!",
            reply_markup=get_main_keyboard()
        )
        return

    toggle_silent_mode(False)

    await update.message.reply_text(
        "🔊 *Активный режим включён!*\n\n"
        "Теперь я буду реагировать на сообщения и команды.\n"
        "Чтобы включить тихий режим, используйте /silent\n\n"
        "Готов к общению, братья! 💬",
        parse_mode='Markdown',
        reply_markup=get_main_keyboard()
    )

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать статус бота"""
    chat_id = update.effective_chat.id

    # Получаем статус для текущей группы
    group_active = is_bot_active(chat_id)
    global_active = BOT_SETTINGS["active"]
    silent = BOT_SETTINGS["silent_mode"]

    status_text = f"""
📊 *Статус бота:*

{'🟢' if global_active else '🔴'} **Глобальный статус:** {'Включён' if global_active else 'Выключен'}
{'🟢' if group_active else '🔴'} **Статус в этой группе:** {'Включён' if group_active else 'Выключен'}
{'🔕' if silent else '🔊'} **Режим:** {'Тихий (только команды)' if silent else 'Активный (все сообщения)'}

*Управление (только для админов):*
/on - Включить в этой группе
/off - Выключить в этой группе
/silent - Тихий режим
/active - Активный режим
"""

    await update.message.reply_text(
        status_text,
        parse_mode='Markdown',
        reply_markup=get_admin_keyboard() if is_admin(update) else get_main_keyboard()
    )

# ========== ОСНОВНЫЕ КОМАНДЫ ==========

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start - приветствие"""
    # Проверяем, активен ли бот
    chat_id = update.effective_chat.id
    if not is_bot_active(chat_id):
        # Даже если бот выключен, показываем сообщение о том, как включить
        if is_admin(update):
            await update.message.reply_text(
                "❌ *Бот выключен в этой группе!*\n\n"
                "Используйте /on чтобы включить меня.\n"
                "Используйте /status чтобы увидеть текущий статус.",
                parse_mode='Markdown',
                reply_markup=get_admin_keyboard()
            )
        else:
            await update.message.reply_text(
                "❌ Бот временно выключен в этой группе. "
                "Обратитесь к администраторам для включения.",
                reply_markup=get_admin_keyboard() if is_admin(update) else None
            )
        return

    user = update.effective_user
    user_id = user.id
    greeting = random.choice(GREETINGS)

    welcome_text = f"""
{greeting}

Я - кавказский бот для мужской компании! 🏔️

*Новые возможности:*
• Глубокое общение по душам
• Советы по отношениям с девушками
• Понимание контекста и эмоций
• Память о наших разговорах
• Управление активностью (/status)

*Управление ботом (для админов):*
/on - Включить бота
/off - Выключить бота
/silent - Тихий режим
/active - Активный режим

Можешь общаться со мной как с настоящим братом!
"""

    if update.effective_chat.type in ["group", "supergroup"]:
        welcome_text = f"{greeting}\n\nРад видеть вас в группе! 🏔️\n\n" + welcome_text

    # Сброс контекста для нового разговора
    user_contexts[user_id] = {
        "state": "greeting",
        "mood": "neutral",
        "last_topic": "start",
        "message_count": 0,
        "trust_level": 1,
        "last_active": datetime.now(),
        "emotional_state": {
            "happiness": 5,
            "stress": 5,
            "confidence": 5,
            "loneliness": 5
        },
        "conversation_depth": 0
    }

    await update.message.reply_text(
        welcome_text,
        reply_markup=get_main_keyboard(),
        parse_mode='Markdown'
    )

    add_to_history(user_id, "bot", welcome_text)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /help"""
    # Проверяем, активен ли бот
    chat_id = update.effective_chat.id
    if not is_bot_active(chat_id):
        return

    await update.message.reply_text(
        GROUP_COMMANDS_INFO,
        parse_mode='Markdown',
        reply_markup=get_main_keyboard()
    )

async def wisdom(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /wisdom - мудрость"""
    # Проверяем, активен ли бот
    chat_id = update.effective_chat.id
    if not is_bot_active(chat_id):
        return

    wisdom_text = random.choice(WISDOM)
    await update.message.reply_text(
        f"🧠 *Мудрость предков:*\n\n{wisdom_text}",
        parse_mode='Markdown',
        reply_markup=get_main_keyboard()
    )

async def support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /support - поддержка"""
    # Проверяем, активен ли бот
    chat_id = update.effective_chat.id
    if not is_bot_active(chat_id):
        return

    support_text = random.choice(SUPPORT)
    await update.message.reply_text(
        f"💪 *Поддержка брату:*\n\n{support_text}",
        parse_mode='Markdown',
        reply_markup=get_main_keyboard()
    )

async def joke(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /joke - шутка"""
    # Проверяем, активен ли бот
    chat_id = update.effective_chat.id
    if not is_bot_active(chat_id):
        return

    joke_text = random.choice(JOKES)
    await update.message.reply_text(
        f"😄 *Кавказский юмор:*\n\n{joke_text}",
        parse_mode='Markdown',
        reply_markup=get_main_keyboard()
    )

async def dance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /dance - лезгинка"""
    # Проверяем, активен ли бот
    chat_id = update.effective_chat.id
    if not is_bot_active(chat_id):
        return

    dance_text = """
💃 *ДАВАЙ ЛЕЗГИНКУ!*

Порядок действий:
1. Включи кавказскую музыку 🎶
2. Встань как джигит - плечи расправлены
3. Руки плавно, ноги резко
4. Голова гордо поднята
5. В глазах - огонь! 🔥

*Танцующий мужчина - счастливый мужчина!*
"""
    await update.message.reply_text(
        dance_text,
        parse_mode='Markdown',
        reply_markup=get_main_keyboard()
    )

async def roll(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /roll - бросить кубик"""
    # Проверяем, активен ли бот
    chat_id = update.effective_chat.id
    if not is_bot_active(chat_id):
        return

    roll = random.randint(1, 6)
    await update.message.reply_text(
        f"🎲 *Бросаю кубик...*\n\nВыпало: *{roll}*",
        parse_mode='Markdown'
    )

async def toast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /toast - тост"""
    # Проверяем, активен ли бот
    chat_id = update.effective_chat.id
    if not is_bot_active(chat_id):
        return

    toast_text = random.choice(TOASTS)
    await update.message.reply_text(
        f"🥂 *Тост для компании:*\n\n{toast_text}",
        parse_mode='Markdown'
    )

async def time_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /time - время"""
    # Проверяем, активен ли бот
    chat_id = update.effective_chat.id
    if not is_bot_active(chat_id):
        return

    current_time = datetime.now().strftime("%H:%M:%S %d.%m.%Y")
    await update.message.reply_text(
        f"🕐 *Текущее время:*\n\n{current_time}",
        parse_mode='Markdown'
    )

# ========== НОВЫЕ КОМАНДЫ ДЛЯ ГЛУБОКОГО ОБЩЕНИЯ ==========

async def deeptalk_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /deeptalk - начать глубокий разговор"""
    # Проверяем, активен ли бот
    chat_id = update.effective_chat.id
    if not is_bot_active(chat_id):
        return

    question = random.choice(DEEP_CONVERSATION_STARTERS)
    await update.message.reply_text(
        question,
        reply_markup=get_deep_talk_keyboard()
    )

    user_id = update.effective_user.id
    update_user_context(user_id, {
        "state": "deep_talk",
        "last_topic": "deep_conversation",
        "conversation_depth": get_user_context(user_id).get("conversation_depth", 0) + 1
    })

    add_to_history(user_id, "bot", question)

async def advice_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /advice - советы по отношениям"""
    # Проверяем, активен ли бот
    chat_id = update.effective_chat.id
    if not is_bot_active(chat_id):
        return

    advice_intro = """
💑 **Советы по отношениям с девушками**

В современных реалиях важно сохранять наши традиции, но быть гибкими. 
Выбери тему, о которой хочешь поговорить:

*Помни: каждая девушка уникальна, но есть универсальные принципы, которые работают всегда.*
"""

    await update.message.reply_text(
        advice_intro,
        reply_markup=get_relationship_advice_keyboard(),
        parse_mode='Markdown'
    )

    user_id = update.effective_user.id
    update_user_context(user_id, {"last_topic": "relationship_advice"})

async def mood_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /mood - проверить настроение"""
    # Проверяем, активен ли бот
    chat_id = update.effective_chat.id
    if not is_bot_active(chat_id):
        return

    user_id = update.effective_user.id
    user_context = get_user_context(user_id)

    mood_text = f"""
🧠 *Твоё эмоциональное состояние:*

😊 Счастье: {user_context['emotional_state']['happiness']}/10
😰 Стресс: {user_context['emotional_state']['stress']}/10
💪 Уверенность: {user_context['emotional_state']['confidence']}/10
🏔️ Одиночество: {user_context['emotional_state']['loneliness']}/10

Уровень доверия: {user_context['trust_level']:.1f}/10
Глубина разговора: {user_context['conversation_depth']}

Хочешь поговорить о чём-то конкретном? 💬
"""

    await update.message.reply_text(
        mood_text,
        parse_mode='Markdown',
        reply_markup=get_main_keyboard()
    )

async def reset_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /reset - сбросить разговор"""
    # Проверяем, активен ли бот
    chat_id = update.effective_chat.id
    if not is_bot_active(chat_id):
        return

    user_id = update.effective_user.id
    if user_id in user_contexts:
        del user_contexts[user_id]
    if user_id in conversation_history:
        del conversation_history[user_id]

    await update.message.reply_text(
        "Контекст сброшен, братан! Начинаем общение заново! 🔄\n"
        "Как дела? Как жизнь?",
        reply_markup=get_main_keyboard()
    )

# ========== ОБРАБОТЧИК ИНЛАЙН КНОПОК ==========

async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик инлайн-кнопок"""
    # Проверяем, активен ли бот
    chat_id = update.effective_chat.id
    if not is_bot_active(chat_id):
        return

    query = update.callback_query
    await query.answer()

    data = query.data

    if data.startswith("advice_"):
        topic_key = data.replace("advice_", "")
        if topic_key in RELATIONSHIP_ADVICE:
            advice = RELATIONSHIP_ADVICE[topic_key]
            response = f"**{advice['title']}**\n\n"

            # Выбираем 2-3 совета
            selected_advice = random.sample(advice["advice"], min(3, len(advice["advice"])))
            for i, item in enumerate(selected_advice, 1):
                response += f"{i}. {item}\n"

            response += f"\n_Помни: самое главное - быть искренним и уважительным._ 🤝"

            await query.edit_message_text(
                text=response,
                parse_mode='Markdown'
            )

# ========== ОБРАБОТЧИКИ КНОПОК И СООБЩЕНИЙ ==========

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик нажатий кнопок"""
    # Проверяем, активен ли бот
    chat_id = update.effective_chat.id
    if not is_bot_active(chat_id):
        return

    query = update.message.text
    user_id = update.effective_user.id

    # Маппинг кнопок на функции
    button_actions = {
        "Мудрость 👳": wisdom,
        "Поддержка 💪": support,
        "Юмор 😄": joke,
        "Лезгинка 💃": dance,
        "Помощь ❓": help_command,
        "Поговорить по душам 💬": deeptalk_command,
        "Советы по отношениям 💑": advice_command,
    }

    recipe_mapping = {
        "Чай 🫖": "чай",
        "Шашлык 🍖": "шашлык",
        "Хинкал 🥟": "хинкал"
    }

    # Кнопки рецептов
    if query == "Рецепты 🍖":
        await update.message.reply_text(
            "Выбери рецепт, братан:",
            reply_markup=get_recipe_keyboard()
        )
        return

    elif query in recipe_mapping:
        recipe_key = recipe_mapping[query]
        await update.message.reply_text(
            RECIPES.get(recipe_key, "Рецепт готовится, братан! 🍳"),
            parse_mode='Markdown',
            reply_markup=get_main_keyboard()
        )
        return

    # Кнопки для глубокого общения
    elif query == "Как дела? ❓":
        await update.message.reply_text(
            "Как твои дела, братан? Расскажи, как настроение? 😊\n"
            "Можешь описать подробнее, что чувствуешь?",
            reply_markup=get_deep_talk_keyboard()
        )
        return

    elif query == "Что нового? 📰":
        await update.message.reply_text(
            "Да всё потихоньку, братан! А у тебя что нового в жизни? 📰\n"
            "Есть ли что-то, что тебя особенно радует или беспокоит?",
            reply_markup=get_deep_talk_keyboard()
        )
        return

    elif query == "Проблемы в жизни 🆘":
        await update.message.reply_text(
            "Я слушаю тебя, брат. Расскажи подробнее, что случилось? 🆘\n"
            "Иногда просто проговорить проблему - уже половина решения. 👂",
            reply_markup=get_deep_talk_keyboard()
        )
        return

    elif query == "Философские вопросы 🤔":
        await update.message.reply_text(
            "Жизнь полна вопросов, братан. Что тебя особенно волнует? 🤔\n"
            "Смысл жизни, отношения, вера, предназначение?",
            reply_markup=get_deep_talk_keyboard()
        )
        return

    elif query == "Мужские темы 👊":
        await update.message.reply_text(
            "Настоящий мужчина - не тот, кто никогда не падает, а тот, кто всегда поднимается. 💪\n\n"
            "Что для тебя значит быть мужчиной в наше время? Какие вызовы стоят перед нами? 👊",
            reply_markup=get_deep_talk_keyboard()
        )
        return

    elif query == "Назад ↩️":
        await update.message.reply_text(
            "Возвращаю в главное меню, братан:",
            reply_markup=get_main_keyboard()
        )
        return

    # Обычные кнопки
    elif query in button_actions:
        await button_actions[query](update, context)
        update_user_context(user_id, {"last_topic": query})
        return

    # Если кнопка не распознана, передаём в обработчик сообщений
    await handle_intelligent_message(update, context)

async def handle_intelligent_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Интеллектуальный обработчик сообщений"""

    # Проверяем, активен ли бот
    chat_id = update.effective_chat.id
    if not is_bot_active(chat_id):
        return

    # Проверяем тихий режим
    if BOT_SETTINGS["silent_mode"]:
        # В тихом режиме реагируем только на команды
        return

    # Пропускаем сообщения от самого бота
    if update.effective_user.id == context.bot.id:
        return

    user_id = update.effective_user.id
    text = update.message.text

    # Получаем и обновляем контекст
    user_context = get_user_context(user_id)
    add_to_history(user_id, "user", text)

    # Анализируем сообщение
    message_type, analysis = analyze_message_with_context(text, user_context)

    # Обновляем контекст
    updates = {
        "conversation_depth": user_context.get("conversation_depth", 0) + 1,
        "last_topic": analysis.get("topics", [])[0] if analysis.get("topics") else None
    }

    # Обновляем эмоциональное состояние
    emotion = analysis.get("emotion")
    if emotion in user_context["emotional_state"]:
        if emotion in ["happy", "love"]:
            user_context["emotional_state"]["happiness"] = min(10, user_context["emotional_state"]["happiness"] + 1)
        elif emotion in ["sad", "lonely"]:
            user_context["emotional_state"]["happiness"] = max(0, user_context["emotional_state"]["happiness"] - 1)
            user_context["emotional_state"]["loneliness"] = min(10, user_context["emotional_state"]["loneliness"] + 1)
        elif emotion in ["anxious", "angry"]:
            user_context["emotional_state"]["stress"] = min(10, user_context["emotional_state"]["stress"] + 1)

    update_user_context(user_id, updates)

    # Генерируем интеллектуальный ответ
    response = generate_intelligent_response(message_type, analysis, user_context, text)

    # Отправляем ответ
    await update.message.reply_text(
        response,
        reply_markup=get_main_keyboard(),
        parse_mode='Markdown' if '**' in response else None
    )

    # Сохраняем ответ в историю
    add_to_history(user_id, "bot", response)

    # Логируем для отладки
    logger.info(f"Глубокий диалог с {update.effective_user.username}: "
                f"Тип: {message_type}, Эмоция: {analysis.get('emotion')}")

# ========== ОСНОВНАЯ ФУНКЦИЯ ==========

def main():
    """Запуск бота"""
    print("=" * 60)
    print("КАВКАЗСКИЙ БОТ ДЛЯ МУЖСКОЙ ГРУППЫ")
    print("=" * 60)
    print("🌟 ВОЗМОЖНОСТИ:")
    print("• Управление активностью (/on, /off)")
    print("• Тихий и активный режимы (/silent, /active)")
    print("• Проверка статуса (/status)")
    print("• Глубокое общение по душам")
    print("• Советы по отношениям с девушками")
    print("=" * 60)

    try:
        # Создаем приложение
        application = Application.builder().token(TOKEN).build()

        # Команды управления ботом
        management_commands = [
            ("on", bot_on),
            ("off", bot_off),
            ("silent", silent_mode),
            ("active", active_mode),
            ("status", status_command),
        ]

        # Основные команды (старые)
        old_commands = [
            ("start", start),
            ("help", help_command),
            ("wisdom", wisdom),
            ("support", support),
            ("joke", joke),
            ("dance", dance),
            ("roll", roll),
            ("toast", toast),
            ("time", time_command),
        ]

        # Новые команды для глубокого общения
        new_commands = [
            ("deeptalk", deeptalk_command),
            ("advice", advice_command),
            ("mood", mood_command),
            ("reset", reset_command),
        ]

        # Добавляем все команды
        all_commands = management_commands + old_commands + new_commands
        for cmd, handler in all_commands:
            application.add_handler(CommandHandler(cmd, handler))

        # Обработчик инлайн-кнопок
        application.add_handler(CallbackQueryHandler(callback_handler))

        # Обработчик кнопок (сначала проверяем кнопки)
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, button_handler))

        # Запускаем бота
        print("✅ Бот запущен со всеми функциями управления!")
        print("🔧 Управление активностью:")
        print("   /on - Включить бота в группе")
        print("   /off - Выключить бота в группе")
        print("   /silent - Тихий режим (только команды)")
        print("   /active - Активный режим (все сообщения)")
        print("   /status - Проверить статус")
        print("=" * 60)
        print("💬 Для начала используйте /start")
        print("=" * 60)

        application.run_polling(allowed_updates=Update.ALL_TYPES)

    except Exception as e:
        logger.error(f"Ошибка при запуске: {e}")
        print(f"❌ Ошибка: {e}")

if __name__ == '__main__':
    main()