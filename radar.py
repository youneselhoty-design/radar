import os
import time
import sqlite3
import requests
from bs4 import BeautifulSoup

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
CHAT_ID = os.environ.get("CHAT_ID", "")

TARGET_URL = "https://books.toscrape.com/"
MAX_PRICE = 25.0


def init_db():
    conn = sqlite3.connect("radar.db")
    conn.execute("""CREATE TABLE IF NOT EXISTS sent_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT UNIQUE,
        price REAL)""")
    conn.commit()
    conn.close()


def is_already_sent(title):
    conn = sqlite3.connect("radar.db")
    row = conn.execute("SELECT 1 FROM sent_items WHERE title = ?", (title,)).fetchone()
    conn.close()
    return row is not None


def mark_as_sent(title, price):
    conn = sqlite3.connect("radar.db")
    conn.execute("INSERT OR IGNORE INTO sent_items (title, price) VALUES (?, ?)", (title, price))
    conn.commit()
    conn.close()


def send_telegram_message(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    r = requests.post(url, data={"chat_id": CHAT_ID, "text": text}, timeout=10)
    if r.status_code != 200:
        print("❌ تليجرام:", r.text)


def check_website():
    print("🔍 جاري فحص الموقع...")
    response = requests.get(TARGET_URL, timeout=15)
    response.encoding = "utf-8"
    soup = BeautifulSoup(response.text, "html.parser")

    new_count = 0
    for item in soup.find_all("article", class_="product_pod"):
        title = item.h3.a["title"]
        link = TARGET_URL + item.h3.a["href"]
        price = float(item.find("p", class_="price_color").text.replace("£", "").strip())

        if price <= MAX_PRICE and not is_already_sent(title):
            send_telegram_message(f"🔥 فرصة جديدة!\n\n📖 {title}\n💰 £{price}\n🔗 {link}")
            mark_as_sent(title, price)
            new_count += 1
            time.sleep(1)

    print(f"✅ اتبعت {new_count} فرصة جديدة." if new_count else "💤 مفيش جديد.")


if __name__ == "__main__":
    if not BOT_TOKEN or not CHAT_ID:
        raise SystemExit("❌ BOT_TOKEN أو CHAT_ID مش موجودين")
    init_db()
    check_website()
