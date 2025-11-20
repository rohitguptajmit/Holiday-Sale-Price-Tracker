# 🎁 Holiday Sale Price Tracker (CSV + Python + Telegram)

A lightweight **Holiday Sale Tracker** that automatically checks for price drops during major sale events like **Thanksgiving**, **Black Friday**, **Cyber Monday**, **Christmas**, **New Year**, and **Diwali**.  
No more manually refreshing e-commerce sites — just add the items you want into a CSV file, set your target price, and receive **instant Telegram alerts** when the deal matches your expectations.

This repository includes a **safe demo version** using training/test websites (BooksToScrape, WebScraper test sites) so you can demonstrate the entire system without scraping real e-commerce sites that block automation.

---

# 🗂️ Project Structure

    price-tracker-demo/
    ├─ price_tracker_demo.py     # Main script
    ├─ products_demo.csv         # List of items to track (demo)
    ├─ .env                      # Config (Telegram + CSV path + buffer)
    └─ README.md                 # This file

---

# 🚀 Key Features

- Designed for **Holiday Sale Tracking**
- Add items via simple **CSV file**
- Sends **Telegram alerts** when prices drop
- Uses **demo-friendly test sites**
- Generic architecture ready for real APIs
- Can run **automatically every hour or 3 hours**
- Fully configurable: target price, keywords, threshold buffer

---

# 🛠️ Prerequisites

- Python 3.10+
- Telegram app
- Ability to install Python packages

Install dependencies:

    pip install requests beautifulsoup4 python-dotenv

---

# ⚙️ `.env` Setup

Create a `.env` file in the project folder:

    PRODUCTS_CSV=products_demo.csv
    ALERT_BUFFER_PERCENT=10
    TELEGRAM_BOT_TOKEN=1234567890:YOUR_BOT_TOKEN_HERE
    TELEGRAM_CHAT_ID=123456789

- `ALERT_BUFFER_PERCENT` lets you allow slight variations above target price  
- Keep `.env` private; **do not upload** it to GitHub  

---

# 📄 CSV File (`products_demo.csv`)

    id,name,search_query,target_price,currency,retailers,include_keywords,exclude_keywords,active,last_notified_price,last_notified_at
    1,Informatics Book,book,30,USD,bookstoscrape,,,TRUE,,
    2,Lenovo Laptop,lenovo laptop,900,USD,webscraper_laptops,,,TRUE,,
    3,Touch Phone,phone,400,USD,webscraper_phones,,,TRUE,,
    4,Organic Strawberry,strawberry,10,USD,scrapeme,strawb,,FALSE,,

### Column Explanation

- `name` — Used for display in Telegram  
- `search_query` — Keywords (demo only)  
- `target_price` — You decide your target deal price  
- `retailers` — Demo retailer(s)  
- `include_keywords` — Filters for relevant items  
- `exclude_keywords` — Filters out unwanted items  
- `active` — Enable/disable tracking  
- `last_notified_price` / `last_notified_at` — Auto-updated  

---

# 💬 Telegram Bot Setup

### 1. Create a bot  
Open Telegram → search **@BotFather** → `/newbot`  
You’ll receive a token like:

    1234567890:ABCDEF_bot_token_here

Add it to `.env` under `TELEGRAM_BOT_TOKEN`.

### 2. Start your bot  
Open its link → press **Start**.

### 3. Get your Chat ID  
Open:

    https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates

Look for:

    "chat": { "id": 123456789 }

Use this as `TELEGRAM_CHAT_ID`.

---

# ▶️ Running the Tracker

Run the script:

    python price_tracker_demo.py

Example output:

    [INFO] Checking: Informatics Book (target 30, threshold 33.0)
      - bookstoscrape: 13.99 USD
    [INFO] Telegram alert sent

Example Telegram message:

    📢 Holiday Sale Alert!
    Product: Informatics Book
    Offer: $13.99
    Link: http://...

---

# ⏱️ Running Automatically (Every Hour / Every 3 Hours)

To track Black Friday / Diwali deals continuously, schedule the script.

---

## ✔ Windows Task Scheduler

1. Create Basic Task → Name it `HolidaySaleTracker`
2. Action: Start a program
3. Program:

       python

4. Arguments:

       price_tracker_demo.py

5. Start In:

       C:\Path\To\price-tracker-demo

6. Edit Trigger → Repeat task every:

       1 hour
       or
       3 hours

---

## ✔ Linux / macOS Cron Jobs

Hourly:

    0 * * * * /usr/bin/python3 /path/to/price_tracker_demo.py >> /path/to/log.txt 2>&1

Every 3 hours:

    0 */3 * * * /usr/bin/python3 /path/to/price_tracker_demo.py >> /path/to/log.txt 2>&1

---

# ⚠️ Why We Cannot Scrape Amazon / BestBuy / Walmart / Apple

Real e-commerce sites aggressively block bots:

### 1. Bot Protection  
CAPTCHAs, 503 errors, Cloudflare blocks.

### 2. JavaScript-rendered product data  
HTML does not contain price information.

### 3. Frequently changing structure  
Selectors break often.

### 4. Terms of Service restrictions  
Most retailers forbid scraping.

Because of this, the **demo version uses safe training sites**.

---

# 🔑 Requirements for Real Retail Tracking (Future Upgrade)

To monitor Amazon / Walmart / BestBuy / Flipkart properly, you need:

### ✔ Official Product APIs  
- Amazon Product Advertising API  
- BestBuy Developer API  
- Walmart Affiliate API  
- Flipkart Product API  

### ✔ Third-Party Paid APIs  
They handle JS rendering + proxies:
- SerpAPI  
- ScraperAPI  
- ZenRows  
- BrightData  

### ✔ Headless Browsers  
For actual rendering:
- Playwright  
- Selenium  

---

# 🎯 Summary

This repository provides a complete, ready-to-use **Holiday Sale Tracker**:

- Add items into a CSV  
- Track prices automatically  
- Receive Telegram alerts  
- Run every hour or every 3 hours  
- Perfect for:
  - **Black Friday**
  - **Thanksgiving**
  - **Cyber Monday**
  - **Diwali**
  - **Christmas**
  - **New Year**

The demo version is safe and fully functional, and the architecture is ready for API-based real retailer integration.

🎉 Happy Deal Hunting!  
🛍️🔥📱💻🎧
