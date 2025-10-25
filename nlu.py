
import re


BRANDS = ["apple", "samsung", "xiaomi", "realme", "oneplus", "google", "huawei", "honor", "nothing"]

BRAND_SYNONYMS = {
    
    "айфон": "apple", "iphone": "apple", "ипхон": "apple",
    
    "самсунг": "samsung", "самс": "samsung", "galaxy": "samsung",
   
    "сяоми": "xiaomi", "ксиаоми": "xiaomi", "шиоми": "xiaomi",
    "mi": "xiaomi", "редми": "xiaomi", "redmi": "xiaomi",
    "poco": "xiaomi", "поко": "xiaomi",
    
    "реалми": "realme",
    "хонор": "honor",
    "хуавей": "huawei",
    "пиксель": "google", "pixel": "google",
    "ванплас": "oneplus", "ван плюс": "oneplus", "one plus": "oneplus",
    "насинг": "nothing", "ноусинг": "nothing", "phone (1)": "nothing"
}

PREFS = {
    "nfc": ["nfc", "оплата телефоном", "оплата с телефона", "pay", "эйрпэй", "apple pay", "google pay"],
    "camera": ["камера", "фото", "снимать", "ночной режим", "оптика"],
    "battery": ["батарея", "аккум", "долго держит", "емкость", "мах", "mah"],
    "gaming": ["игры", "игровой", "pubg", "genshin", "cod mobile"]
}

def parse_price(text: str):
    t = text.lower()
    t_nospace = t.replace(" ", "")
    # 1) 40к / 50k
    m = re.search(r"(\d{2,3})\s*[kк]\b", t)
    if m:
        return int(m.group(1)) * 1000
    # 2) 40 тыс / 40 т.р.
    m = re.search(r"(\d{2,3})\s*(тыс|т\.р\.?|тр)\b", t)
    if m:
        return int(m.group(1)) * 1000
    # 3) до/за/< 40000 (без пробелов)
    m = re.search(r"(?:до|за|<|<=)?\s*(\d{4,6})\b", t)
    if m:
        return int(m.group(1))
    # 4) 40 000 (с пробелом)
    m = re.search(r"\b(\d{1,3}\s?\d{3})\b", t)
    if m:
        return int(m.group(1).replace(" ", ""))
    return None

def parse_memory(text: str):
    t = text.lower()

    # 1) Формат 8/256
    m = re.search(r"\b(\d{1,2})\s*/\s*(\d{2,3})\b", t)
    if m:
        return int(m.group(1)), int(m.group(2))

    ram, storage = None, None

    # 2) RAM с указанием 'озу/ram'
    m = re.search(r"\b(\d{1,2})\s*(гб|gb)\s*(озу|ram)\b", t)
    if m:
        ram = int(m.group(1))

    # 3) Storage — '128 гб/gb' без 'озу/ram' рядом
    m = re.search(r"\b(\d{2,3})\s*(гб|gb)\b(?!\s*(озу|ram))", t)
    if m:
        storage = int(m.group(1))

    # 4) Если RAM ещё нет — возьмём просто '8 гб' (но не ошибёмся с 128)
    if ram is None:
        m = re.search(r"\b(\d{1,2})\s*(гб|gb)\b(?!\s*(озу|ram))", t)
        if m:
            ram = int(m.group(1))

    return ram, storage

def parse_brand(text: str):
    t = text.lower()

    # по синонимам
    for key, canon in BRAND_SYNONYMS.items():
        if key in t:
            return canon.capitalize()

    # по англ. названию
    for b in BRANDS:
        if b in t:
            return b.capitalize()

    return None

def parse_prefs(text: str):
    t = text.lower()
    flags = {}
    for key, words in PREFS.items():
        flags[key] = any(w in t for w in words)
    return flags

def extract_entities(text: str):
    ram, storage = parse_memory(text)
    return {
        "budget": parse_price(text),
        "brand": parse_brand(text),
        "ram_gb": ram,
        "storage_gb": storage,
        "prefs": parse_prefs(text)
    }
