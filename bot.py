import os, json, pickle, re
from dotenv import load_dotenv
import telebot
from telebot.types import InlineKeyboardButton, InlineKeyboardMarkup
from nlu import extract_entities

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("TELEGRAM_BOT_TOKEN не задан в .env")

bot = telebot.TeleBot(TOKEN, parse_mode=None)

# Загрузка конфигурации и моделей
with open('data/intents.json', 'r', encoding='utf-8') as f:
    CONFIG = json.load(f)
with open('data/products.json', 'r', encoding='utf-8') as f:
    products = json.load(f)
with open('models/intent_model.pkl', 'rb') as f:
    model = pickle.load(f)
with open('models/vectorizer.pkl', 'rb') as f:
    vectorizer = pickle.load(f)

product_index = {}
filtered_products = {}
price_filter_min = {}  

def get_intent_tag(text: str):
    vec = vectorizer.transform([text.lower()])
    return model.predict(vec)[0]

def send_filtered_product(chat_id, user_id):
    lst = filtered_products.get(user_id, products)
    idx = product_index.get(user_id, 0)
    if idx >= len(lst):
        bot.send_message(chat_id, "Больше товаров нет.")
        return
    p = lst[idx]
    caption = f"{p['name']}\n{p['desc']}\nЦена: {p['price']} ₽"
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("Следующий", callback_data="next"))
    kb.add(InlineKeyboardButton("Купить", callback_data=f"buy_{p['id']}"))
    bot.send_photo(chat_id, p['image_url'], caption=caption, reply_markup=kb)
    product_index[user_id] = idx + 1

def filter_by_entities(all_products, ent):
    filtered = all_products

    if ent["budget"]:
        filtered = [p for p in filtered if int(p["price"]) <= ent["budget"]]

    if ent["brand"]:
        filtered = [p for p in filtered if p["brand"].lower() == ent["brand"].lower()]

    if ent["ram_gb"]:
        filtered = [p for p in filtered if int(p.get("ram_gb", 0)) >= ent["ram_gb"]]
    if ent["storage_gb"]:
        filtered = [p for p in filtered if int(p.get("storage_gb", 0)) >= ent["storage_gb"]]

    prefs = ent["prefs"] or {}
    if prefs.get("nfc"):     filtered = [p for p in filtered if p.get("nfc", False)]
    if prefs.get("camera"):  filtered = sorted(filtered, key=lambda x: int(x.get("camera_mp", 0)), reverse=True)
    if prefs.get("battery"): filtered = sorted(filtered, key=lambda x: int(x.get("battery_mah", 0)), reverse=True)
    if prefs.get("gaming"):  filtered = sorted(filtered, key=lambda x: int(x.get("ram_gb", 0)), reverse=True)

    filtered = sorted(filtered, key=lambda x: int(x["price"]))
    return filtered

@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(message.chat.id, "Привет! Я помогу подобрать смартфон. Напиши бюджет/бренд/память или просто «подбери смартфон».")

@bot.message_handler(func=lambda m: True)
def handle_message(message):
    text = message.text or ""
    t = text.lower()
    user_id = message.chat.id

    m = re.search(r'за\s*(\d+)|до\s*(\d+)', t)
    if m:
        limit = int(m.group(1) or m.group(2))
        flt = sorted([p for p in products if int(p['price']) <= limit], key=lambda x: int(x['price']))
        if not flt:
            bot.send_message(user_id, f"Нет моделей до {limit} ₽.")
            return
        product_index[user_id] = 0
        filtered_products[user_id] = flt
        price_filter_min[user_id] = int(flt[0]['price'])
        bot.send_message(user_id, f"Подобрал варианты до {limit} ₽:")
        send_filtered_product(user_id, user_id)
        return

    if "подешевле" in t:
        flt = sorted(products, key=lambda x: int(x['price']))[:3]
        product_index[user_id] = 0
        filtered_products[user_id] = flt
        price_filter_min[user_id] = 0
        bot.send_message(user_id, "Вот несколько недорогих вариантов:")
        send_filtered_product(user_id, user_id)
        return

    if "подороже" in t or "дороже" in t:
        min_price = price_filter_min.get(user_id, 0)
        flt = [p for p in sorted(products, key=lambda x: int(x['price'])) if int(p['price']) > min_price]
        if not flt:
            bot.send_message(user_id, "Это уже самые дорогие модели из списка.")
            return
        product_index[user_id] = 0
        filtered_products[user_id] = flt
        price_filter_min[user_id] = int(flt[0]['price'])
        bot.send_message(user_id, "Показываю более дорогие варианты:")
        send_filtered_product(user_id, user_id)
        return

    tag = get_intent_tag(text)
    if tag in ("recommendation", "budget_query", "greeting"):
        ent = extract_entities(text)
        flt = filter_by_entities(products, ent)
        if not flt:
            bot.send_message(user_id, "Не нашёл подходящих смартфонов. Уточни бюджет/бренд/память или предпочтения (камера/игры/NFC/батарея).")
            return
        filtered_products[user_id] = flt
        product_index[user_id] = 0
        price_filter_min[user_id] = int(flt[0]["price"])
        resp = next((i["responses"][0] for i in CONFIG["intents"] if i["tag"] == tag), "Подбираю варианты.")
        bot.send_message(user_id, resp)
        send_filtered_product(user_id, user_id)
        return

    resp = next((i["responses"][0] for i in CONFIG["intents"] if i["tag"] == "fallback"),
                "Пока не понял запрос. Можешь указать бюджет/бренд/память?")
    bot.send_message(user_id, resp)


@bot.callback_query_handler(func=lambda call: True)
def callback(call):
    if call.data == "next":
        send_filtered_product(call.message.chat.id, call.message.chat.id)

    elif call.data.startswith("buy_"):
        product_id = call.data.split("_")[1]
        
        product = next((p for p in products if p["id"] == product_id), None)
        
        if product:
            bot.send_message(call.message.chat.id, f"Заказ на товар {product['name']} принят!\nС вами скоро свяжутся для уточнения деталей.")
        else:
            bot.send_message(call.message.chat.id, "Ошибка: товар не найден.")

if __name__ == "__main__":
    bot.polling(none_stop=True, interval=0, timeout=20)
