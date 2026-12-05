# ## 1) Imports
# All libraries used in this notebook are collected here.


# In[2]:

import re
import sys
import json
import time

from datetime import datetime
from collections import deque, Counter
from urllib.parse import urljoin, urlparse, parse_qs, urldefrag

import requests
import pandas as pd
from bs4 import BeautifulSoup, NavigableString, Comment, Tag

# Make console output UTF-8 so symbols and Arabic text print correctly on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


# ## 2) Shared Settings & Helper Functions
# Everything that was defined identically in both the WE Home and WE Mobile scrapers, now written once:
# 
# - **Settings:** `BASE`, `HEADERS`, `AR_DIGITS` (Arabic-to-Western digit map)
# - **Schema:** `SCHEMA_COLUMNS` (the fixed 16 columns) and `REQUIRED` fields
# - **HTTP session:** `session` with the default headers
# - **Helpers:** `to_num`, `normalize_text`, `validate`


# In[4]:

BASE = "https://www.te.eg"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "ar,en;q=0.8",
}
AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
SCHEMA_COLUMNS = [
    "provider_name", "offer_title", "offer_type", "price_egp",
    "quota_amount", "quota_unit", "speed_limit", "speed_unit",
    "validity_days", "auto_renewal", "offer_description",
    "terms_conditions", "availability", "target_customer",
    "scraped_at", "source_url",
]
REQUIRED = ["provider_name", "offer_title", "offer_type", "price_egp", "scraped_at", "source_url"]

session = requests.Session()
session.headers.update(HEADERS)

def to_num(text):
    if not text:
        return None
    text = str(text).translate(AR_DIGITS).replace(",", "").replace("٬", "")
    m = re.search(r"\d+(?:\.\d+)?", text)
    return float(m.group()) if m else None

def normalize_text(text):
    return " ".join(str(text).translate(AR_DIGITS).split())

def validate(offers):
    problems = []
    for i, o in enumerate(offers):
        if list(o.keys()) != SCHEMA_COLUMNS:
            problems.append(f"Row {i}: columns or their order differ")
        for col in REQUIRED:
            if o.get(col) in (None, ""):
                problems.append(f"Row {i}: column {col} is empty ({o.get('offer_title')})")
    return problems


# ## 3) WE Home Scraper (Space / Sonic / Life)
# An automatic crawler that explores the `/personal/home` pages and discovers them on its own. For each page it:
# 
# 1. Extracts the plan cards with a generic parser
# 2. Removes duplicate offers
# 3. Prints a summary per plan family
# 4. Drops the extra columns (`terms_conditions`, `availability`, `auto_renewal`)
# 5. Saves the result to `we_home_all_offers.json`
# 
# **Output:** `df_final2`


# In[6]:

# ==========================================
# 1) Basic settings
# ==========================================


# ---- Starting point: everything under /personal/home ----
HOME_PREFIX = "/personal/home"
ROOT_SEEDS = [
    f"{BASE}/personal/home",
    f"{BASE}/ar/personal/home",
    f"{BASE}/personal/home/we-internet",
    f"{BASE}/personal/home/we-internet/we-space/super?filterBy=we-internet-space-super",
    f"{BASE}/ar/personal/home/we-internet/we-sonic",
    f"{BASE}/personal/home/we-internet/we-life",
]
# Any link you know of that doesn't show up on its own, add it here (e.g. the One Home page):
EXTRA_SEEDS = [
    # f"{BASE}/personal/home/one-home",
]
# Candidate links from the old code (they are tried; failing is fine)
CANDIDATES = (
    [f"{BASE}/personal/home/we-internet/we-space/{s}?filterBy=we-internet-space-{s}"
     for s in ["super", "mega", "ultra", "max", "elite"]]
    + [f"{BASE}/personal/home/we-internet/we-life?filterBy=we-life-{s}"
       for s in ["375", "570", "800", "1100", "1450", "1850", "2850"]]
)

MAX_PAGES = 80        # safety limit for crawling
CRAWL_DEPTH = 3
SKIP_WORDS = ("subscribe", "login", "register", "cart", "payment", "/qr/", "terms", "faq", "store")
SKIP_EXT = (".pdf", ".jpg", ".jpeg", ".png", ".svg", ".webp", ".css", ".js", ".zip", ".mp4")

# Known category names (ones not listed here get a name generated from the slug)
FAMILY_NAMES = {
    "we-space": "WE Space", "we-sonic": "WE Sonic", "we-life": "WE Life",
    "one-home": "ONE Home", "we-one-home": "ONE Home",
}


# ==========================================
# 2) Helper functions
# ==========================================
def get_html(url, retries=2):
    print(f"Scraping: {url}")
    last = None
    for i in range(retries + 1):
        try:
            r = session.get(url, timeout=30)
            r.raise_for_status()
            return r.text
        except Exception as e:
            last = e
            time.sleep(1.5 * (i + 1))
    raise last


def to_schema(raw):
    def f(x):
        return float(x) if x is not None else None
    rec = {
        "provider_name": raw.get("provider_name"),
        "offer_title": raw.get("offer_title"),
        "offer_type": raw.get("offer_type"),
        "price_egp": f(raw.get("price_egp")),
        "quota_amount": f(raw.get("quota_amount")),
        "quota_unit": raw.get("quota_unit"),
        "speed_limit": f(raw.get("speed_limit")),
        "speed_unit": raw.get("speed_unit"),
        "validity_days": int(raw["validity_days"]) if raw.get("validity_days") is not None else None,
        "auto_renewal": raw.get("auto_renewal"),
        "offer_description": raw.get("offer_description") or None,
        "terms_conditions": raw.get("terms_conditions"),
        "availability": raw.get("availability"),
        "target_customer": raw.get("target_customer"),
        "scraped_at": raw.get("scraped_at"),
        "source_url": raw.get("source_url"),
    }
    return {col: rec[col] for col in SCHEMA_COLUMNS}


# ==========================================
# 3) Auto-discover Home pages (Crawler)
# ==========================================
def norm_path(path):
    """Strip /ar and /en so the same page isn't scraped twice."""
    path = re.sub(r"^/(ar|en)(?=/)", "", path)
    return path.rstrip("/")

def url_key(url):
    p = urlparse(url)
    q = parse_qs(p.query)
    return (norm_path(p.path), q.get("filterBy", [""])[0])

def is_home_page(url):
    p = urlparse(url)
    if p.netloc and "te.eg" not in p.netloc:
        return False
    path = norm_path(p.path).lower()
    if not path.startswith(HOME_PREFIX):
        return False
    if path.endswith(SKIP_EXT) or any(w in path for w in SKIP_WORDS):
        return False
    return True

def discover_links(html):
    """Extracts links from href attributes and from any raw text (JSON/JS) inside the page."""
    html = html.replace("&amp;", "&").replace("\\/", "/")
    found = set(re.findall(r"/(?:ar/|en/)?personal/home[^\"'\s<>\\)]*", html))
    clean = set()
    for p in found:
        p = p.split("#")[0].rstrip(",;")
        u = urljoin(BASE, p)
        if is_home_page(u):
            clean.add(u)
    return clean

def crawl_home_pages():
    """Crawls from the main home page and returns all pages with their HTML."""
    queue = deque((u, 0) for u in ROOT_SEEDS + EXTRA_SEEDS)
    seen, pages = set(), {}
    for c in CANDIDATES:
        queue.append((c, CRAWL_DEPTH))   # candidates are tried but not expanded from

    while queue and len(pages) < MAX_PAGES:
        url, depth = queue.popleft()
        key = url_key(url)
        if key in seen:
            continue
        seen.add(key)
        try:
            html = get_html(url)
        except Exception as e:
            print(f"✗ Failed: {url} ({e})")
            continue
        pages[url] = html
        if depth < CRAWL_DEPTH:
            for link in discover_links(html):
                if url_key(link) not in seen:
                    queue.append((link, depth + 1))
        time.sleep(1)
    return pages

# ==========================================
# 4) Extract offers (generic card parser)
# ==========================================
def family_of(url):
    """Category name (WE Space / WE Sonic / ONE Home ...) from the URL."""
    segs = [s for s in norm_path(urlparse(url).path).split("/") if s]
    if "home" in segs:
        segs = segs[segs.index("home") + 1:]
    for s in reversed(segs):
        if s in FAMILY_NAMES:
            return FAMILY_NAMES[s]
    for s in segs:
        if s in FAMILY_NAMES:
            return FAMILY_NAMES[s]
    # fallback: last useful slug
    slugs = [s for s in segs if s != "we-internet"]
    s = slugs[0] if slugs else (segs[0] if segs else "home")
    return s.replace("-", " ").title()

def infer_offer_type(url, text=""):
    path = norm_path(urlparse(url).path).lower()
    if "life" in path or "iptv" in text.lower():
        return "home_internet_and_iptv"
    if any(w in path for w in ("landline", "voice", "fixed", "one-home", "home-phone")):
        return "landline_bundle" if "internet" in path or "one-home" in path else "landline"
    if "internet" in path or "space" in path or "sonic" in path:
        return "home_internet"
    return "home_bundle"

def unit_of(text, default=None):
    t = text.lower()
    if "تيرا" in t or "tb" in t:
        return "TB"
    if "ميجابايت" in t or "ميجا بايت" in t or re.search(r"\bmb\b", t):
        return "MB"
    if "جيجا" in t or "gb" in t:
        return "GB"
    return default

CARD_SELECTORS = [
    "div.comparison_card",
    "div.choose_plan_card",
    "[class*='plan-card']", "[class*='package-card']", "[class*='offer-card']",
    "[class*='plan_card']", "[class*='package_card']",
]
PRICE_RE = r"\d[\d,٬.]*\s*(?:جنيه|EGP|ج\.م)"
QUOTA_RE = r"\d[\d,٬.]*\s*(?:جيجابايت|جيجا بايت|جيجا|GB|تيرابايت|تيرا|TB|ميجابايت|MB)"

def find_cards(soup):
    for sel in CARD_SELECTORS:
        cards = []
        for el in soup.select(sel):
            text = normalize_text(el.get_text(" ", strip=True))
            if re.search(PRICE_RE, text, re.I):
                cards.append(el)
        # Remove large cards that contain other cards
        ids = {id(c) for c in cards}
        cards = [c for c in cards if not any(id(d) in ids for d in c.descendants if d is not c)]
        if cards:
            return cards
    return []

def parse_card(card, page_url):
    family = family_of(page_url)
    text = normalize_text(card.get_text(" ", strip=True))

    # --- Name ---
    info = card.select_one("div.choose_plan_card")
    data_info = info.get("data-info", "") if info else ""
    parts = [p.strip() for p in data_info.split(",")]
    slug = parts[1] if len(parts) > 1 else ""
    short = (slug.replace("we-internet-", "").replace("we-life-", "Life ")
                 .replace("-", " ").title().strip()) if slug else ""

    heading = None
    for h in card.select("h1, h2, h3, h4, h5"):
        t = normalize_text(h.get_text(" ", strip=True))
        if t:
            heading = t
            break

    # --- Price ---
    monthly_el = card.select_one("div.card_price:not(.card_price_2) span.card_price")
    yearly_el = card.select_one("div.card_price_2 span.card_price_2")
    price = to_num(monthly_el.get_text()) if monthly_el else None
    if price is None:
        m = re.search(r"(\d[\d,٬.]*)\s*(?:جنيه|EGP|ج\.م)", text, re.I)
        price = to_num(m.group(1)) if m else None
    yearly = to_num(yearly_el.get_text()) if yearly_el else None

    # --- Quota ---
    quota_el = card.select_one("div.default_title span")
    quota_text = quota_el.get_text(strip=True) if quota_el else ""
    if not quota_text:
        m = re.search(QUOTA_RE, text, re.I)
        quota_text = m.group(0) if m else ""
    quota = to_num(quota_text)
    q_unit = unit_of(quota_text) if quota_text else None

    # --- Speed ---
    speed, s_unit, speed_desc = None, None, ""
    m = re.search(r"(?:سرعة|تصل إل[يى]|speed)[^\d]{0,25}(\d+(?:\.\d+)?)\s*(ميجا|ميغا|ميجابيت|جيجا|جيجابيت|Mbps|Gbps)", text, re.I)
    if not m:
        m = re.search(r"(\d+(?:\.\d+)?)\s*(ميجابت|ميجابيت|Mbps|Mb/s|جيجابيت|Gbps)", text, re.I)
    if m:
        speed = float(m.group(1))
        s_unit = "Gbps" if ("جيجا" in m.group(2) or "gbps" in m.group(2).lower()) else "Mbps"
        speed_desc = normalize_text(m.group(0))

    # --- Duration ---
    validity = None
    m = re.search(r"(\d+)\s*(?:يوم|days?)", text, re.I)
    if m:
        validity = int(m.group(1))
    elif price and re.search(r"شهر|month", text, re.I):
        validity = 30

    # --- Description (noise removed) ---
    all_texts = list(card.stripped_strings)
    start_idx = next((i for i, t in enumerate(all_texts) if "تصل" in t or "سرعة" in t), 0)
    noise = ["اشترك", "subscribe", "أضف للمقارنة", "add to compare", "remove", "حذف",
             "تفاصيل", "details", "egp", "جنيه / شهر", "شهر"]
    clean_desc = [t.strip() for t in all_texts[start_idx:]
                  if t.strip() and not any(n in t.lower() for n in noise)
                  and t.strip() != str(price) and t.strip() != quota_text]
    desc = " | ".join(dict.fromkeys(clean_desc))
    if not desc and speed_desc:
        desc = speed_desc
    if yearly:
        desc += (" | " if desc else "") + f"السعر السنوي: {int(yearly)} جنيه"

    # --- Final title ---
    if short:
        title = f"WE {short} - {quota_text}".strip(" -")
    elif heading:
        title = heading if heading.lower().startswith(("we", "one")) else f"{family} - {heading}"
    else:
        title = f"{family} - {quota_text}".strip(" -") if quota_text else family

    return to_schema({
        "provider_name": "WE",
        "offer_title": title,
        "offer_type": infer_offer_type(page_url, text),
        "price_egp": price,
        "quota_amount": quota,
        "quota_unit": q_unit,
        "speed_limit": speed,
        "speed_unit": s_unit,
        "validity_days": validity,
        "offer_description": desc,
        "target_customer": "home",
        "scraped_at": datetime.now().isoformat(timespec="seconds"),
        "source_url": page_url,
    })

# ==========================================
# 5) Run
# ==========================================
pages = crawl_home_pages()
print("\n" + "=" * 50)
print(f"Pages scraped: {len(pages)}")

all_offers, report = [], []
for url, html in pages.items():
    soup = BeautifulSoup(html, "html.parser")
    cards = find_cards(soup)
    rows = []
    for c in cards:
        try:
            rows.append(parse_card(c, url))
        except Exception as e:
            print(f"! Card skipped in {url}: {e}")
    all_offers.extend(rows)
    report.append({"url": url, "family": family_of(url), "cards_found": len(rows)})
    if rows:
        print(f"✓ {len(rows):>2} offers [{family_of(url)}] <- {url}")

# Remove duplicates (the same offer may appear under more than one link)
unique = {}
for o in all_offers:
    key = (o["offer_title"], o["price_egp"], o["speed_limit"], o["quota_amount"])
    unique.setdefault(key, o)
final_offers = [o for o in unique.values() if o["price_egp"]]

problems = validate(final_offers)
print("\n" + "=" * 50)
print(f"Done! Total offers: {len(final_offers)}")
if problems:
    print(f"Schema warnings ({len(problems)}):")
    for p in problems[:15]:
        print("  -", p)

# Page report (shows which pages have no offers = usually loaded via JavaScript or a different selector)
df_report = pd.DataFrame(report)
print("\n--- Summary by category ---")
print(df_report.groupby("family")["cards_found"].sum().to_string())
empty_pages = df_report[df_report.cards_found == 0]
if len(empty_pages):
    print("\n--- Pages scraped but with no offers (review them) ---")
    print(empty_pages.url.to_string(index=False))

# ----------------- DataFrame + drop columns + JSON -----------------
pd.set_option("display.max_colwidth", None)
pd.set_option("display.max_columns", None)
df_final2 = pd.DataFrame(final_offers, columns=SCHEMA_COLUMNS)

columns_to_drop = ["terms_conditions", "availability", "auto_renewal"]
df_final2.drop(columns=columns_to_drop, inplace=True, errors="ignore")

final_offers_cleaned = df_final2.to_dict(orient="records")
with open("we_home_all_offers.json", "w", encoding="utf-8") as f:
    json.dump(final_offers_cleaned, f, ensure_ascii=False, indent=2)

print(f"\nSaved successfully to file: we_home_all_offers.json")
print(f"Dropped columns: {', '.join(columns_to_drop)}\n")

df_final2


# ## 4) Preview: WE Home Results
# First 60 rows of `df_final2` for a quick review.


# In[8]:

df_final2.head(60)


# ## 5) WE Mobile Scraper
# Covers prepaid, Control, postpaid (WE Gold), Nitro and Mifi plans. The pipeline:
# 
# 1. Crawl the mobile pages
# 2. Convert each page into text/link tokens
# 3. Split the tokens into plan cards
# 4. Extract the fields (price, quota, speed, validity, auto-renewal, terms...)
# 5. Remove duplicates and drop the extra columns
# 
# **Output:** `df_final3`


# In[10]:

# ==========================================
# 1) Basic settings
# ==========================================


# ---- Starting points: manually collected links + main sections ----
ROOT_SEEDS = [
    f"{BASE}/web/guest/personal/mobile/prepaid",
    f"{BASE}/personal/mobile/prepaid/12pt",
    f"{BASE}/personal/mobile/prepaid/agda3-sha7na",
    f"{BASE}/web/guest/personal/mobile/control",
    f"{BASE}/personal/mobile/control-we-mix",
    f"{BASE}/personal/mobile/control/super-kix",
    f"{BASE}/personal/mobile/control-tazbeet",
    f"{BASE}/personal/mobile/control-we-club",
    f"{BASE}/web/guest/personal/mobile/we-gold",            # postpaid plans
    f"{BASE}/personal/mobile/we-mobile",                    # WE Gold Mobile
    f"{BASE}/web/guest/personal/mobile/nitro-mobile-internet/prime",
    f"{BASE}/personal/mobile/nitro-mobile-internet/nitro-x?filterBy=social",
    f"{BASE}/personal/mobile/nitro-mobile-internet/nitro-x?filterBy=VideoPlus",
    f"{BASE}/personal/mobile/nitro-mobile-internet/nitro-extra?filterBy=streaming",
    f"{BASE}/personal/mobile/nitro-mobile-internet/nitro-extra?filterBy=daily",
    f"{BASE}/personal/mobile/nitro-mobile-internet/nitro-extra?filterBy=monthly",
    f"{BASE}/personal/mobile/nitro-mobile-internet/nitro-exclusive?filterBy=learning",
    f"{BASE}/web/guest/nitro-mifi",
]
EXTRA_SEEDS = []   # any new link you add goes here

MOBILE_PREFIXES = ("/personal/mobile", "/nitro-mifi", "/personal/nitro-mifi")
SKIP_WORDS = ("login", "register", "cart", "payment", "/qr/", "terms", "faq",
              "store-locator", "sitemap", "promotions", "devices", "services")
SKIP_EXT = (".pdf", ".jpg", ".jpeg", ".png", ".svg", ".webp", ".css", ".js", ".zip", ".mp4")
MAX_PAGES = 60
CRAWL_DEPTH = 3


# ==========================================
# 2) Helper functions
# ==========================================
def get_html(url, retries=2):
    print(f"Scraping: {url}")
    last = None
    for i in range(retries + 1):
        try:
            r = session.get(url, timeout=30)
            r.raise_for_status()
            r.encoding = "utf-8"
            return r.text
        except Exception as e:
            last = e
            time.sleep(1.5 * (i + 1))
    raise last


def to_schema(raw):
    def f(x):
        return float(x) if x is not None else None
    v = raw.get("validity_days")
    if v is not None:
        v = round(float(v), 4)
        v = int(v) if v == int(v) else v          # 0.125 day = 3 hours stays as is
    rec = {
        "provider_name": raw.get("provider_name"),
        "offer_title": raw.get("offer_title"),
        "offer_type": raw.get("offer_type"),
        "price_egp": f(raw.get("price_egp")),
        "quota_amount": f(raw.get("quota_amount")),
        "quota_unit": raw.get("quota_unit"),
        "speed_limit": f(raw.get("speed_limit")),
        "speed_unit": raw.get("speed_unit"),
        "validity_days": v,
        "auto_renewal": raw.get("auto_renewal"),
        "offer_description": raw.get("offer_description") or None,
        "terms_conditions": raw.get("terms_conditions") or None,
        "availability": raw.get("availability"),
        "target_customer": raw.get("target_customer"),
        "scraped_at": raw.get("scraped_at"),
        "source_url": raw.get("source_url"),
    }
    return {col: rec[col] for col in SCHEMA_COLUMNS}


# ==========================================
# 3) Crawler
# ==========================================
def norm_path(path):
    path = re.sub(r"^/web/guest(?=/)", "", path)
    path = re.sub(r"^/(ar|en)(?=/)", "", path)
    return path.rstrip("/")

def url_key(url):
    p = urlparse(url)
    q = parse_qs(p.query)
    return (norm_path(p.path).lower(), q.get("filterBy", [""])[0].lower())

def is_mobile_page(url):
    p = urlparse(url)
    if p.netloc not in ("www.te.eg", "te.eg"):
        return False
    path = norm_path(p.path).lower()
    if not any(path == pre or path.startswith(pre + "/") for pre in MOBILE_PREFIXES):
        return False
    if path.endswith(SKIP_EXT) or any(w in path for w in SKIP_WORDS):
        return False
    return True

def discover_links(html, page_url):
    found = set()
    soup = BeautifulSoup(html, "html.parser")
    for a in soup.find_all("a", href=True):
        h = a["href"].strip()
        if h.startswith(("javascript", "mailto", "tel", "#")):
            continue
        found.add(urldefrag(urljoin(page_url, h))[0])
    raw = html.replace("&amp;", "&").replace("\\/", "/")
    for p in re.findall(r"/(?:web/guest/)?(?:ar/|en/)?(?:personal/mobile|nitro-mifi|personal/nitro-mifi)[^\"'\s<>\\)]*", raw):
        found.add(urldefrag(urljoin(BASE, p.rstrip(",;")))[0])
    return {u for u in found if is_mobile_page(u)}

def crawl_mobile_pages():
    queue = deque((u, 0) for u in ROOT_SEEDS + EXTRA_SEEDS)
    seen, pages = set(), {}
    while queue and len(pages) < MAX_PAGES:
        url, depth = queue.popleft()
        key = url_key(url)
        if key in seen:
            continue
        seen.add(key)
        try:
            html = get_html(url)
        except Exception as e:
            print(f"✗ Failed: {url} ({e})")
            continue
        pages[url] = html
        if depth < CRAWL_DEPTH:
            for link in discover_links(html, url):
                if url_key(link) not in seen:
                    queue.append((link, depth + 1))
        time.sleep(1)
    return pages

# ==========================================
# 4) Convert the page to tokens (independent of class names)
# ==========================================
SKIP_PARENTS = {"script", "style", "noscript", "template", "head", "title"}
SUB_RE = re.compile(r"^\s*[إا]شترك")
BUY_RE = re.compile(r"^\s*شراء\s*$")          # "Buy" button on WE Gold pages
DET_RE = re.compile(r"تفاصيل")
NOISE = {"remove", "حذف", "add to compare", "أضف للمقارنة", "compare", "المقارنة", "المزيد"}
END_MARKERS = ("Latest Devices", "أحدث الأجهزة", "الباقات الاخري", "الباقات الأخرى", "باقات أخرى", "باقات اخرى", "Return To Top",
               "الرجوع الي الأعلي", "الرجوع الى الأعلى", "للتحويل لشبكة WE",
               "تواصل معنا", "المصريه للاتصالات", "هدفنا و رؤيتنا")

def tokenize(soup):
    root = soup.body or soup
    tokens, skip = [], set()
    for node in root.descendants:
        if isinstance(node, Tag):
            if node.name == "a":
                txt = normalize_text(node.get_text(" ", strip=True))
                href = (node.get("href") or "").strip()
                kind = None
                if href and not href.startswith(("javascript", "#")):
                    if SUB_RE.match(txt):
                        kind = "sub"
                    elif BUY_RE.match(txt):
                        kind = "buy"
                    elif DET_RE.search(txt):
                        kind = "det"
                if kind:
                    tokens.append((kind, href))
                    for s in node.descendants:
                        if isinstance(s, NavigableString):
                            skip.add(id(s))
        elif isinstance(node, NavigableString) and not isinstance(node, Comment):
            if id(node) in skip:
                continue
            if node.parent is not None and node.parent.name in SKIP_PARENTS:
                continue
            t = normalize_text(node)
            if t:
                tokens.append(("t", t))
    return tokens

def merge_labels(lines):
    out, i = [], 0
    while i < len(lines):
        cur = lines[i]
        if cur.endswith(":") and i + 1 < len(lines):
            cur = f"{cur} {lines[i + 1]}"
            i += 1
        out.append(cur)
        i += 1
    return out

def is_end_marker(text):
    return any(m in text for m in END_MARKERS)

def split_cards(tokens):
    """Each card = [header: remove/name/price/..] + subscribe/buy button + [offer body] up to the next card."""
    kinds = {k for k, _ in tokens}
    kind = "sub" if "sub" in kinds else ("buy" if "buy" in kinds else "det")
    anchors = [i for i, (k, _) in enumerate(tokens) if k == kind]
    starts = []
    for n, a in enumerate(anchors):
        prev = anchors[n - 1] if n else -1
        start = None
        for j in range(a - 1, max(a - 12, prev), -1):
            k, t = tokens[j]
            if k == "t" and t.lower().startswith("remove"):
                start = j
                break
        starts.append(start if start is not None else max(prev + 1, a - 5))
    cards = []
    for n, a in enumerate(anchors):
        nxt = starts[n + 1] if n + 1 < len(anchors) else len(tokens)
        end = nxt
        for j in range(a + 1, nxt):
            if tokens[j][0] == "t" and is_end_marker(tokens[j][1]):
                end = j
                break
        hdr = [t for k, t in tokens[starts[n]:a] if k == "t"]
        body = merge_labels([t for k, t in tokens[a + 1:end] if k == "t"][:40])
        if kind == "det" and not tokens[starts[n]][1].lower().startswith("remove"):
            continue                      # fallback for detail links: a real header is required
        det = next((h for k, h in tokens[a + 1:a + 4] if k == "det"), "")
        cards.append((hdr, body, det))
    return cards

# ==========================================
# 5) Extract fields
# ==========================================
PERIOD_DAYS = {
    "ساعات": 1 / 24, "ساعة": 1 / 24, "ساعه": 1 / 24,
    "يومين": 2, "يوم": 1, "أيام": 1, "ايام": 1,
    "أسبوعين": 14, "اسبوعين": 14, "أسبوع": 7, "اسبوع": 7,
    "شهرين": 60, "شهور": 30, "شهر": 30, "أشهر": 30,
    "سنة": 365, "سنه": 365, "عام": 365,
}
UNIT_ALT = "|".join(sorted(PERIOD_DAYS, key=len, reverse=True))
PERIOD_RE = re.compile(rf"(\d+(?:\.\d+)?)?\s*({UNIT_ALT})")
VAL_NUM_RE = re.compile(rf"(?:صلاحي[ةه]|مدة)[^\d\n|]{{0,25}}?(\d+(?:\.\d+)?)\s*({UNIT_ALT})")
VAL_WORD_RE = re.compile(rf"(?:صلاحي[ةه]|مدة|لمدة)[^\d\n|]{{0,25}}?({UNIT_ALT})")

PRICE_RE = re.compile(r"(\d[\d,٬.]*)\s*(جنيه|ج\.م|EGP|قرش|قروش)", re.I)
PRICE_ONLY_RE = re.compile(r"\s*\d[\d,.]*\s*(?:جنيه|ج\.م|EGP)\s*(?:/.*)?$", re.I)
TAX_EXCL_RE = re.compile(r"غير شامل|بدون ضرايب|بدون ضرائب|بدون ضريبة")
UNL_RE = re.compile(r"بلا حدود|بدون حدود|غير محدود|unlimited", re.I)

QUOTA_CORE = (r"(\d[\d,٬.]*)\s*(تيرابايت|تيرا بايت|TB|جيجابايت|جيجا بايت|GB|جيجا(?!بيت|بت)|"
              r"ميجابايت|ميجا بايت|ميغابايت|MB|ميجا(?!بيت|بت|بايت)|ميغا(?!بيت|بت|بايت)|كيكس|Kix|وحدات|وحدة|دقيقة|دقيقه|دقائق|رسالة|رسائل|SMS)")
QUOTA_FULL = re.compile(QUOTA_CORE)
QUOTA_SEARCH = re.compile(QUOTA_CORE, re.I)
QUOTA_SKIP = ("=", "لو باقة", "اكسترا", "زياده", "زيادة", "افراد", "أفراد")

def unit_name(u):
    u = u.lower()
    if "تيرا" in u or u == "tb": return "TB"
    if "جيجا" in u or u == "gb": return "GB"
    if "ميجا" in u or "ميغا" in u or u == "mb": return "MB"
    if "كيكس" in u or u == "kix": return "KIX"
    if "وحد" in u: return "unit"
    if "دقيق" in u or "دقائق" in u: return "minute"
    if "رسال" in u or "رسائل" in u or u == "sms": return "SMS"
    return u

def price_from(text):
    m = PRICE_RE.search(text or "")
    if not m:
        return None
    val = to_num(m.group(1))
    if val is not None and m.group(2) in ("قرش", "قروش"):
        val = val / 100          # if the price is in piasters, convert to EGP
    return val

def days_from(num, unit):
    return (float(num) if num else 1.0) * PERIOD_DAYS[unit]

def pick_quota(lines):
    for ln in lines:                                   # 1) Quota on its own line (750 KIX / 781 MB)
        m = QUOTA_FULL.fullmatch(ln.strip())
        if m:
            return to_num(m.group(1)), unit_name(m.group(2))
    for ln in lines:                                   # 2) First quota in the text (ignoring equations and add-ons)
        if any(s in ln for s in QUOTA_SKIP):
            continue
        m = QUOTA_SEARCH.search(ln)
        if m:
            return to_num(m.group(1)), unit_name(m.group(2))
    return None, None

def offer_type_of(url):
    p = norm_path(urlparse(url).path).lower()
    if "mifi" in p:
        return "mobile_internet_mifi"
    if "nitro" in p:
        return "mobile_internet"
    if "control" in p:
        return "control_mobile"
    if "we-gold" in p or "we-mobile" in p or "postpaid" in p or "bill" in p:
        return "postpaid_mobile"
    if "prepaid" in p:
        return "prepaid_mobile"
    return "mobile"

def parse_card(hdr, body, page_url, h1=""):
    hdr = [h for h in hdr if h.lower() not in NOISE and not h.lower().startswith("remove")]
    body = [b for b in body if b.lower() not in NOISE]
    cut = next((i for i, h in enumerate(hdr) if i > 0 and ("جنيه" in h or "/" in h or PRICE_RE.search(h))), len(hdr))
    title = hdr[0] if hdr else h1
    if hdr and PRICE_ONLY_RE.fullmatch(hdr[0]):
        # Card without a name (WE Gold): header is only a price -> name = h1 + price
        n = price_from(hdr[0])
        title = f"{h1 or 'WE Gold'} {int(n) if n == int(n) else n}"
    elif hdr and re.fullmatch(r"\d+(?:\.\d+)?", title) and h1:
        title = f"{h1} {title}"                       # e.g. a top-up card where the title is just a number
    elif hdr and not re.search(r"\d", title) and cut > 1 and re.fullmatch(r"\d+(?:\.\d+)?", hdr[1]):
        title = f"{title} {hdr[1]}"                   # e.g. Nitro X Social + 29
    price_line = next((h for h in hdr[1:] if PRICE_RE.search(h)), "")
    if not price_line and cut < len(hdr):
        price_line = " ".join(hdr[max(cut - 1, 1):cut + 1])
    body_text = " ".join(body)
    full_text = " | ".join(hdr + body)

    # --- Price (from the header, then from the price line in the body) ---
    price = price_from(price_line)
    if price is None:
        price = next((price_from(b) for b in body if "السعر" in b and PRICE_RE.search(b)), None)
    if price is None:
        price = price_from(" ".join(hdr))

    # --- Period the price is charged for (/ month, / 3 hours, / 3 months) ---
    period_text = next((h.split("/", 1)[1].strip() for h in hdr if "/" in h), "")

    # --- Validity: explicit value first, then from the price period ---
    validity = None
    m = VAL_NUM_RE.search(body_text)
    if m:
        validity = days_from(m.group(1), m.group(2))
    else:
        m = VAL_WORD_RE.search(body_text)
        if m:
            validity = days_from(None, m.group(1))
    if validity is None and period_text:
        m = PERIOD_RE.search(period_text)
        if m:
            validity = days_from(m.group(1), m.group(2))

    # --- Quota ---
    quota, q_unit = pick_quota(body)
    if quota is None and UNL_RE.search(full_text):
        q_unit = "unlimited"

    # --- Speed (if present, important for Mifi) ---
    speed, s_unit = None, None
    m = re.search(r"(\d+(?:\.\d+)?)\s*(ميجابت|ميجابيت|ميغابت|Mbps|Mb/s|جيجابيت|Gbps)", full_text, re.I)
    if m:
        speed = float(m.group(1))
        s_unit = "Gbps" if ("جيجا" in m.group(2) or "gbps" in m.group(2).lower()) else "Mbps"

    # --- Auto-renewal ---
    if re.search(r"بدون تجديد|لا يتجدد|غير قابل للتجديد", full_text):
        auto = False
    elif re.search(r"تجديد تلقائ", full_text):
        auto = True
    else:
        auto = None

    # --- Tax + terms ---
    terms = []
    if any(TAX_EXCL_RE.search(b) for b in body):
        terms.append("السعر غير شامل الضريبة")
    elif any("شامل الضريب" in b for b in body):
        terms.append("السعر شامل الضريبة")
    terms += [b for b in body if b.startswith("لو باقة")]

    # --- Description (excluding what became columns) ---
    desc_lines = []
    for b in body:
        if b.startswith("السعر") and PRICE_RE.search(b):
            continue
        if re.match(r"^صلاحي[ةه]", b) and (VAL_NUM_RE.search(b) or VAL_WORD_RE.search(b)):
            continue
        if b.startswith("لو باقة"):
            continue
        desc_lines.append(b)
    desc = " | ".join(dict.fromkeys(desc_lines))

    # --- Customer type ---
    otype = offer_type_of(page_url)
    if "الدفع المسبق" in full_text and "الفاتور" in full_text:
        target = "prepaid_and_postpaid"
    else:
        target = {"prepaid_mobile": "prepaid", "control_mobile": "control",
                  "postpaid_mobile": "postpaid", "mobile_internet_mifi": "mifi_data_line"}.get(otype, "mobile")

    rec = to_schema({
        "provider_name": "WE",
        "offer_title": title,
        "offer_type": otype,
        "price_egp": price,
        "quota_amount": quota,
        "quota_unit": q_unit,
        "speed_limit": speed,
        "speed_unit": s_unit,
        "validity_days": validity,
        "auto_renewal": auto,
        "offer_description": desc,
        "terms_conditions": " | ".join(terms),
        "target_customer": "mobile",
        "scraped_at": datetime.now().isoformat(timespec="seconds"),
        "source_url": page_url,
    })
    return rec, period_text

def parse_page(html, url):
    soup = BeautifulSoup(html, "html.parser")
    h1_el = soup.find("h1")
    h1 = normalize_text(h1_el.get_text(" ", strip=True)) if h1_el else ""
    rows, periods = [], []
    cards = split_cards(tokenize(soup))
    if cards:
        _h, _b, _d = cards[0]
        try:
            _ok = parse_card(_h, _b, url, h1)[0]["price_egp"] is not None
        except Exception:
            _ok = False
        if not _ok:
            print(f"?? Found {len(cards)} cards in {url} but the price can't be parsed. First card:\n   HDR: {_h}\n   BODY: {_b}")
    for hdr, body, det in cards:
        try:
            rec, period = parse_card(hdr, body, url, h1)
        except Exception as e:
            print(f"! Card skipped in {url}: {e}")
            continue
        if rec["price_egp"] is None:        # not an offer (e.g. a details link on a list page)
            continue
        rows.append(rec)
        periods.append(period)
    # Same name with two different periods (e.g. 12 piasters: 3 hours / 24 hours); distinguish them in the title
    def qlabel(r):
        if r["quota_amount"] is None:
            return ""
        q = r["quota_amount"]
        q = int(q) if q == int(q) else q
        return f'{q} {r["quota_unit"]}'
    cnt = Counter(r["offer_title"] for r in rows)
    groups = {}
    for idx, r in enumerate(rows):
        if cnt[r["offer_title"]] > 1:
            groups.setdefault(r["offer_title"], []).append(idx)
    for title, idxs in groups.items():
        opts = [lambda i: periods[i], lambda i: qlabel(rows[i]),
                lambda i: " - ".join(x for x in (periods[i], qlabel(rows[i])) if x)]
        for opt in opts:
            labels = [opt(i) for i in idxs]
            if all(labels) and len(set(labels)) == len(labels):
                for i, lab in zip(idxs, labels):
                    rows[i]["offer_title"] = f"{title} ({lab})"
                break
    return rows

# ==========================================
# 6) Run
# ==========================================
if __name__ == "__main__":
    pages = crawl_mobile_pages()
    print("\n" + "=" * 50)
    print(f"Pages scraped: {len(pages)}")

    all_offers, report = [], []
    for url, html in pages.items():
        rows = parse_page(html, url)
        all_offers.extend(rows)
        report.append({"url": url, "offer_type": offer_type_of(url), "cards_found": len(rows)})
        if rows:
            print(f"✓ {len(rows):>2} offers [{offer_type_of(url)}] <- {url}")

    unique = {}
    for o in all_offers:
        key = (o["offer_type"], o["offer_title"], o["price_egp"], o["validity_days"],
               o["quota_amount"], o["quota_unit"])
        unique.setdefault(key, o)
    final_offers = list(unique.values())

    problems = validate(final_offers)
    print("\n" + "=" * 50)
    print(f"Done! Total offers: {len(final_offers)}")
    if problems:
        print(f"Schema warnings ({len(problems)}):")
        for p in problems[:15]:
            print("  -", p)

    df_report = pd.DataFrame(report)
    print("\n--- Summary by type ---")
    print(df_report.groupby("offer_type")["cards_found"].sum().to_string())
    empty_pages = df_report[df_report.cards_found == 0]
    if len(empty_pages):
        print("\n--- Pages scraped but with no offers (review them) ---")
        print(empty_pages.url.to_string(index=False))

    pd.set_option("display.max_colwidth", None)
    pd.set_option("display.max_columns", None)
    df_final3 = pd.DataFrame(final_offers, columns=SCHEMA_COLUMNS)

    columns_to_drop = ["terms_conditions", "availability", "auto_renewal"]
    df_final3.drop(columns=columns_to_drop, inplace=True, errors="ignore")

    
    df_final3


# ## 6) Preview: WE Mobile Results
# Display `df_final3` for a quick review.


# In[12]:

df_final3


# ## 7) Vodafone Scraper
# Scrapes two sources:
# 
# - **Mobile internet bundles:** Vodafone Plus and Plus Apps
# - **Home DSL:** paid bundles and the free DSL benefit for Red customers
# 
# Saves the raw rows to `vodafone_offers.json`.
# 
# **Output:** `df_vodafone`


# In[14]:

PROVIDER = "Vodafone"
URL_MOBILE = "https://web.vodafone.com.eg/en/mobile-internet-bundles"
URL_DSL    = "https://web.vodafone.com.eg/en/HomeDSLcatalog"

COLUMNS = ["provider_name","offer_title","offer_type","price_egp","quota_amount","quota_unit",
           "speed_limit","speed_unit","validity_days","auto_renewal","offer_description",
           "terms_conditions","availability","target_customer","scraped_at","source_url"]

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}

def get_soup(url):
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return BeautifulSoup(r.text, "html.parser")

def clean(t):
    return re.sub(r"[\s\u200b\xa0]+", " ", t or "").strip()

def find_card(node, pattern):
    """Walks up from the text to the largest container with exactly one match of the pattern = the card."""
    rx = re.compile(pattern, re.I)
    card = node.parent
    while card.parent is not None and card.parent.name not in ("body", "html"):
        parent = card.parent
        hits = [s for s in parent.find_all(string=rx)]
        if len(hits) != 1:
            break
        card = parent
    return card

def new_row(**kw):
    row = {c: None for c in COLUMNS}
    row.update(provider_name=PROVIDER, scraped_at=datetime.now().isoformat(timespec="seconds"))
    row.update(kw)
    return row

# ======================= 1) Mobile internet bundles =======================
def scrape_mobile():
    soup = get_soup(URL_MOBILE)
    rows = []

    # FAQ -> terms
    faq_text = clean(" ".join(
        h.get_text(" ") + " " + (h.find_next("p").get_text(" ") if h.find_next("p") else "")
        for h in soup.find_all(["h3"]) if re.match(r"\d+\.", clean(h.get_text()))
    ))

    # --- (a) Plus bundles: "1400 Mega" / "37 EGP"
    rx_quota = r"^\s*\d[\d,]*\s*(Mega|Megabytes|MB)\s*$"
    for q in soup.find_all(string=re.compile(rx_quota, re.I)):
        card = find_card(q, rx_quota)
        txt = clean(card.get_text(" "))
        m_q = re.search(r"(\d[\d,]*)\s*(Mega|Megabytes|MB)", txt, re.I)
        m_p = re.search(r"([\d.]+)\s*EGP", txt, re.I)
        if not (m_q and m_p) or "to be used on" in txt:   # app cards are handled below
            continue
        quota = int(m_q.group(1).replace(",", ""))
        price = float(m_p.group(1))
        rows.append(new_row(
            offer_title=f"Vodafone Plus {int(price)} EGP",
            offer_type="mobile_internet_plus",
            price_egp=price, quota_amount=quota, quota_unit="MB",
            validity_days=28, auto_renewal=True,
            offer_description=f"Vodafone Plus bundle: {quota} MB for {price:g} EGP. "
                              "Renews automatically every 28 days for prepaid (on-demand purchase for Flex); "
                              "unused quota rolls over if renewed on time.",
            terms_conditions=faq_text,
            availability="Subscribe via *00#, *2000# or Ana Vodafone app",
            target_customer="Prepaid and Flex customers (not Red)",
            source_url=URL_MOBILE))

    # --- (b) Plus Apps: "6.5 EGP 1000 Mega" + "The Megabytes to be used on YouTube"
    rx_app = r"^\s*[\d.]+\s*EGP\s+\d[\d,]*\s*Mega"
    for q in soup.find_all(string=re.compile(rx_app, re.I)):
        card = find_card(q, rx_app)
        txt = clean(card.get_text(" "))
        m = re.search(r"([\d.]+)\s*EGP\s+(\d[\d,]*)\s*Mega", txt, re.I)
        app = re.search(r"used on\s+([A-Za-z ]+?)(?:\s*Subscribe|$)", txt, re.I)
        cust = re.search(r"(Flex From \d+ EGP up to \d+ EGP|Prepaid lines)", txt, re.I)
        if not m:
            continue
        app_name = app.group(1).strip() if app else "App"
        cust_name = cust.group(1) if cust else None
        is_flex = bool(cust_name and cust_name.lower().startswith("flex"))
        rows.append(new_row(
            offer_title=f"Vodafone Plus {app_name} ({cust_name})",
            offer_type="mobile_internet_app_plus",
            price_egp=float(m.group(1)), quota_amount=int(m.group(2).replace(",", "")), quota_unit="MB",
            validity_days=None if is_flex else 28,
            auto_renewal=False if is_flex else True,
            offer_description=f"{m.group(2)} MB dedicated to {app_name} only. "
                              + ("Valid with the Flex cycle." if is_flex else "Valid 28 days, renews automatically."),
            terms_conditions=faq_text,
            availability="Subscribe via *00# or Ana Vodafone app",
            target_customer=cust_name,
            source_url=URL_MOBILE))
    return rows

# ======================= 2) Home DSL =======================
def scrape_dsl():
    soup = get_soup(URL_DSL)
    rows = []

    # Terms
    terms = ""
    h = soup.find(string=re.compile(r"Terms and Conditions", re.I))
    if h:
        ul = h.find_next("ul")
        if ul:
            terms = " | ".join(clean(li.get_text(" ")) for li in ul.find_all("li"))

    # --- (a) Paid bundles: "50 GB/Month" / "150 EGP" / "30 Mbps speed"
    rx = r"^\s*\d[\d,]*\s*GB\s*/\s*Month\s*$"
    for q in soup.find_all(string=re.compile(rx, re.I)):
        card = find_card(q, rx)
        txt = clean(card.get_text(" "))
        gb = int(re.search(r"(\d[\d,]*)\s*GB", txt).group(1).replace(",", ""))
        price = float(re.search(r"([\d.]+)\s*EGP", txt).group(1))
        speed = int(re.search(r"(\d+)\s*Mbps", txt).group(1))
        extra = re.search(r"(\d+)%\s*Extra Quota", txt, re.I)

        # Platforms from logo file names
        platforms = []
        for img in card.find_all("img"):
            src = (img.get("src") or "").lower()
            for key, name in [("watch-it","Watch iT"),("osn","OSN"),("tod","TOD"),("amazone","Amazon Prime")]:
                if key in src and name not in platforms:
                    platforms.append(name)
        has_ent = "Entertainment Benefits" in txt

        desc = f"Home DSL {gb} GB/month at up to {speed} Mbps."
        if has_ent:
            desc += f" Entertainment benefits: {', '.join(platforms) if platforms else 'included'}."
        if extra:
            desc += f" {extra.group(1)}% extra quota."
        desc += " Speed drops to 256 Kbps after 100% of the quota is consumed."

        rows.append(new_row(
            offer_title=f"Vodafone Home DSL {gb} GB - {speed} Mbps",
            offer_type="home_dsl",
            price_egp=price, quota_amount=gb, quota_unit="GB",
            speed_limit=speed, speed_unit="Mbps",
            validity_days=30, auto_renewal=True,
            offer_description=desc, terms_conditions=terms,
            availability="Subject to technical availability; agent contacts within 24 hours",
            target_customer="Home DSL customers (landline)",
            source_url=URL_DSL))

    # --- (b) Free DSL for Red customers
    for h in soup.find_all(["h4", "h3"]):
        t = clean(h.get_text())
        if re.match(r"RED\b", t):
            li = h.find_next("li")
            m = re.search(r"Home DSL\s*(\d+)\s*GB", li.get_text(" ") if li else "", re.I)
            if m:
                gb = int(m.group(1))
                rows.append(new_row(
                    offer_title=f"Free Home DSL {gb} GB ({t})",
                    offer_type="home_dsl_red_benefit",
                    price_egp=0.0, quota_amount=gb, quota_unit="GB",
                    validity_days=30, auto_renewal=True,
                    offer_description=f"Free Home DSL {gb} GB bundle included with {t}.",
                    terms_conditions=terms,
                    availability="Red customers only",
                    target_customer=t.title(),
                    source_url=URL_DSL))
    return rows

# ======================= Run + save =======================
rows = scrape_mobile() + scrape_dsl()
df_vodafone = pd.DataFrame(rows, columns=COLUMNS)

columns_to_drop = ["terms_conditions", "availability", "auto_renewal"]
df_vodafone.drop(columns=columns_to_drop, inplace=True, errors="ignore")


with open("vodafone_offers.json", "w", encoding="utf-8") as f:
    json.dump(rows, f, ensure_ascii=False, indent=2)

print(df_vodafone.groupby("offer_type").size())
df_vodafone.head(30)


# ## 8) Merge All Results
# Combine `df_final2` (WE Home), `df_final3` (WE Mobile) and `df_vodafone` into a single DataFrame, `df`.


# In[16]:

df = pd.concat([df_final2, df_final3,df_vodafone], ignore_index=True)


# ## 9) Preview: Merged DataFrame
# Display the combined `df`.


# In[18]:

df


# ## 10) Save Final Output
# Save the merged `df` (WE + Vodafone offers) to a JSON file.


# In[20]:

with open("we & vodafone_offers_all_offers.json", "w", encoding="utf-8") as f:
    json.dump(
        df.where(df.notna(), None).to_dict(orient="records"),
        f,
        ensure_ascii=False,
        indent=2
    )

print("\nSaved to: we_offers_all_offers.json")
