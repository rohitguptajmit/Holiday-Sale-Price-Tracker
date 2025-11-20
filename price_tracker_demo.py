import os
import csv
import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# ============================================================
# CONFIG & ENV
# ============================================================

load_dotenv()

PRODUCTS_CSV = os.getenv("PRODUCTS_CSV", "products_demo.csv")
ALERT_BUFFER_PERCENT = float(os.getenv("ALERT_BUFFER_PERCENT", "10"))

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

# Demo retailers that are training sites and safe to scrape
RETAILERS_ALL = [
    "bookstoscrape",       # http://books.toscrape.com
    "webscraper_laptops",  # https://webscraper.io/test-sites/e-commerce/static/computers/laptops
    "webscraper_phones",   # https://webscraper.io/test-sites/e-commerce/static/phones/touch
    "scrapeme",            # https://scrapeme.live/shop/
]

# ============================================================
# CSV HELPERS
# ============================================================

def read_products_from_csv(csv_path: str):
    """
    Read active demo products from CSV.
    Expected headers:
    id,name,search_query,target_price,currency,retailers,
    include_keywords,exclude_keywords,active,last_notified_price,last_notified_at
    """
    products = []
    with open(csv_path, newline="", encoding="utf-8-sig", errors="replace") as f:
        reader = csv.DictReader(f)
        for row in reader:
            active_val = str(row.get("active", "")).strip().upper()
            if active_val not in ("TRUE", "1", "YES", "Y"):
                continue

            try:
                target_price = Decimal(str(row["target_price"]))
            except (InvalidOperation, KeyError):
                print(f"[WARN] Skipping row with invalid target_price: {row}")
                continue

            search_query = (row.get("search_query") or row.get("name") or "").strip()

            retailers_raw = row.get("retailers", "")
            retailers = [r.strip().lower() for r in retailers_raw.split(",") if r.strip()]
            if not retailers:
                retailers = RETAILERS_ALL[:]  # use all if not specified

            include_keywords = [
                k.strip().lower()
                for k in (row.get("include_keywords") or "").split(",")
                if k.strip()
            ]
            exclude_keywords = [
                k.strip().lower()
                for k in (row.get("exclude_keywords") or "").split(",")
                if k.strip()
            ]

            products.append({
                "id": row.get("id"),
                "name": row.get("name"),
                "search_query": search_query,
                "target_price": target_price,
                "currency": row.get("currency", "USD"),
                "retailers": retailers,
                "include_keywords": include_keywords,
                "exclude_keywords": exclude_keywords,
                "last_notified_price": row.get("last_notified_price"),
                "last_notified_at": row.get("last_notified_at"),
            })
    return products


def update_notification_info(csv_path: str, product_id: str, price: Decimal):
    """
    Update last_notified_price and last_notified_at in CSV for given product id.
    Uses stripped string comparison so minor formatting differences don't break it.
    """
    with open(csv_path, newline="", encoding="utf-8-sig", errors="replace") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = reader.fieldnames

    if not fieldnames:
        print("[WARN] No fieldnames found in CSV; cannot update.")
        return

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    pid_str = str(product_id).strip()
    updated = False

    for row in rows:
        row_id = str(row.get("id", "")).strip()
        if row_id == pid_str:
            row["last_notified_price"] = str(price)
            row["last_notified_at"] = now
            updated = True

    if not updated:
        print(f"[WARN] Did not find matching id={product_id} to update in {csv_path}")

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)



# ============================================================
# SCRAPING HELPERS (for demo sites)
# ============================================================

def fetch_html(url: str) -> str:
    resp = requests.get(url, headers=HEADERS, timeout=25)
    resp.raise_for_status()
    return resp.text


def parse_price_text_to_decimal(text: str) -> Decimal:
    """
    Convert things like "$1,299.99" or "£51.77" to Decimal.
    """
    cleaned = (
        text.replace("$", "")
            .replace("£", "")
            .replace("€", "")
            .replace(",", "")
            .strip()
    )
    cleaned = "".join(ch for ch in cleaned if ch.isdigit() or ch == ".")
    if not cleaned:
        raise InvalidOperation("Empty price string after cleaning")
    return Decimal(cleaned)


def build_search_url(retailer: str, query: str) -> str | None:
    """
    For demo retailers we just return the category/listing URL.
    search_query is not used here; filtering is done by include_keywords.
    """
    if retailer == "bookstoscrape":
        return "http://books.toscrape.com/catalogue/category/books_1/index.html"
    elif retailer == "webscraper_laptops":
        return "https://webscraper.io/test-sites/e-commerce/static/computers/laptops"
    elif retailer == "webscraper_phones":
        return "https://webscraper.io/test-sites/e-commerce/static/phones/touch"
    elif retailer == "scrapeme":
        return "https://scrapeme.live/shop/"
    else:
        return None


def pick_best_offer(offers, include_keywords, exclude_keywords):
    """
    offers: list of dicts {title, price, url}
    Filter by include/exclude keywords, then return the lowest-price offer.
    """
    include_keywords = [k.lower() for k in include_keywords]
    exclude_keywords = [k.lower() for k in exclude_keywords]

    filtered = []
    for offer in offers:
        title = (offer.get("title") or "").lower()
        if not title:
            continue

        if include_keywords and not all(k in title for k in include_keywords):
            continue
        if any(k in title for k in exclude_keywords):
            continue

        filtered.append(offer)

    if not filtered:
        return None

    return min(filtered, key=lambda o: o["price"])

# ---------- Site-specific scrapers for demo ----------

def scrape_bookstoscrape_search(html: str, base_url: str = "http://books.toscrape.com") -> list:
    soup = BeautifulSoup(html, "html.parser")
    offers = []
    for item in soup.select("article.product_pod"):
        title_el = item.select_one("h3 a")
        price_el = item.select_one("p.price_color")
        if not title_el or not price_el:
            continue
        title = title_el.get("title") or title_el.get_text(strip=True)
        price_text = price_el.get_text(strip=True)
        href = title_el.get("href") or ""
        url = urljoin(base_url, href)
        try:
            price = parse_price_text_to_decimal(price_text)
        except InvalidOperation:
            continue
        offers.append({"title": title, "price": price, "url": url})
    return offers


def scrape_webscraper_laptops(html: str, base_url: str = "https://webscraper.io") -> list:
    soup = BeautifulSoup(html, "html.parser")
    offers = []
    for item in soup.select("div.thumbnail"):
        title_el = item.select_one("a.title")
        price_el = item.select_one("h4.pull-right.price")
        if not title_el or not price_el:
            continue
        title = title_el.get_text(strip=True)
        price_text = price_el.get_text(strip=True)
        href = title_el.get("href") or ""
        url = urljoin(base_url, href)
        try:
            price = parse_price_text_to_decimal(price_text)
        except InvalidOperation:
            continue
        offers.append({"title": title, "price": price, "url": url})
    return offers


def scrape_webscraper_phones(html: str, base_url: str = "https://webscraper.io") -> list:
    soup = BeautifulSoup(html, "html.parser")
    offers = []
    for item in soup.select("div.thumbnail"):
        title_el = item.select_one("a.title")
        price_el = item.select_one("h4.pull-right.price")
        if not title_el or not price_el:
            continue
        title = title_el.get_text(strip=True)
        price_text = price_el.get_text(strip=True)
        href = title_el.get("href") or ""
        url = urljoin(base_url, href)
        try:
            price = parse_price_text_to_decimal(price_text)
        except InvalidOperation:
            continue
        offers.append({"title": title, "price": price, "url": url})
    return offers


def scrape_scrapeme(html: str, base_url: str = "https://scrapeme.live") -> list:
    soup = BeautifulSoup(html, "html.parser")
    offers = []
    for item in soup.select("ul.products li.product"):
        title_el = item.select_one("h2.woocommerce-loop-product__title")
        price_el = item.select_one("span.woocommerce-Price-amount, span.woocommerce-Price-amount bdi")
        if not title_el or not price_el:
            continue
        title = title_el.get_text(strip=True)
        price_text = price_el.get_text(strip=True)
        link_el = item.select_one("a.woocommerce-LoopProduct-link")
        href = link_el.get("href") if link_el else ""
        url = href or base_url
        try:
            price = parse_price_text_to_decimal(price_text)
        except InvalidOperation:
            continue
        offers.append({"title": title, "price": price, "url": url})
    return offers


def get_offers_for_retailer(product: dict, retailer: str) -> list:
    """
    Returns a list of offers: [{title, price, url}, ...]
    Uses only search (category) URLs for demo retailers.
    """
    search_query = product["search_query"]
    offers = []

    search_url = build_search_url(retailer, search_query)
    if search_url:
        print(f"  [INFO] {retailer}: using URL: {search_url}")
        try:
            html = fetch_html(search_url)
        except Exception as e:
            print(f"[WARN] Failed to fetch {retailer} URL {search_url}: {e}")
            return []

        if retailer == "bookstoscrape":
            offers.extend(scrape_bookstoscrape_search(html))
        elif retailer == "webscraper_laptops":
            offers.extend(scrape_webscraper_laptops(html))
        elif retailer == "webscraper_phones":
            offers.extend(scrape_webscraper_phones(html))
        elif retailer == "scrapeme":
            offers.extend(scrape_scrapeme(html))

    return offers

# ============================================================
# TELEGRAM ALERTS
# ============================================================

def send_telegram_alert(message: str):
    token = TELEGRAM_BOT_TOKEN
    chat_id = TELEGRAM_CHAT_ID

    if not token or not chat_id:
        print("[ERROR] TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not set in .env")
        return

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML"
    }

    try:
        resp = requests.post(url, data=payload, timeout=10)
        if not resp.ok:
            print(f"[ERROR] Telegram API error: {resp.status_code} {resp.text}")
        else:
            print("[INFO] Telegram alert sent")
    except Exception as e:
        print(f"[ERROR] Failed to send Telegram alert: {e}")

# ============================================================
# MAIN LOGIC
# ============================================================

def main():
    print(f"[INFO] Loading products from: {PRODUCTS_CSV}")
    products = read_products_from_csv(PRODUCTS_CSV)
    print(f"[INFO] Loaded {len(products)} active products from CSV")

    for product in products:
        target = product["target_price"]
        threshold = target * (Decimal(100 + ALERT_BUFFER_PERCENT) / Decimal(100))

        print(f"\n[INFO] Checking: {product['name']} "
              f"(target {target}, threshold {threshold})")

        matched_offers = []

        for retailer in product["retailers"]:
            offers = get_offers_for_retailer(product, retailer)
            if not offers:
                print(f"  - {retailer}: no offers found")
                continue

            best_offer = pick_best_offer(
                offers,
                product["include_keywords"],
                product["exclude_keywords"],
            )
            if not best_offer:
                print(f"  - {retailer}: no offers matched keyword filters")
                continue

            price = best_offer["price"]
            print(f"  - {retailer}: {price} {product['currency']} ({best_offer['title']})")

            if price <= threshold:
                matched_offers.append({
                    "retailer": retailer,
                    "price": price,
                    "url": best_offer["url"],
                    "title": best_offer["title"],
                })

        if matched_offers:
            lines = [
                "📢 <b>Demo Price Alert Triggered!</b>",
                f"\n<b>Product:</b> {product['name']}",
                f"<b>Target Price:</b> {product['target_price']} {product['currency']}",
                "",
                "🔍 <b>Matching Offers:</b>"
            ]

            for offer in matched_offers:
                lines.append(
                    f"\n• <b>{offer['retailer']}</b>: "
                    f"{offer['price']} {product['currency']}"
                    f"\n{offer['title']}"
                    f"\n{offer['url']}"
                )

            message = "\n".join(lines)
            send_telegram_alert(message)

            best_price = min(o["price"] for o in matched_offers)
            try:
                update_notification_info(PRODUCTS_CSV, product["id"], best_price)
            except PermissionError:
                print("[WARN] Could not update CSV (file locked or read-only). Skipping update.")
        else:
            print("[INFO] No offers within threshold for this product.")

    print("\n[INFO] Demo run complete.")


if __name__ == "__main__":
    main()
