from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import subprocess
import shutil
import webbrowser
import time
from bs4 import BeautifulSoup
from curl_cffi import requests
from fake_useragent import UserAgent
from ddgs import DDGS
import os
import random
import csv
import re
import argparse
from datetime import datetime
from collections import Counter

G = '\033[92m'; Y = '\033[93m'; R = '\033[91m'; C = '\033[96m'; B = '\033[94m'; E = '\033[0m'

ua = UserAgent()
visited = set()
visited_persisted = {}
USE_PROXIES = False
PROXIES = []

GATEWAY_DIR = "gateways"
os.makedirs(GATEWAY_DIR, exist_ok=True)

OPEN_CHROME_ON_COMPLETE = False
MAX_CHROME_TABS = 2
_open_lock = threading.Lock()
_opened_count = 0
_visited_lock = threading.Lock()

log_file = "inline_server_log.txt"
candidates_csv = "candidates.csv"
visited_file = "visited_urls.txt"

MAX_HTML_BYTES = 600_000

KEYWORDS = [
    'card number', 'credit card', 'cc', 'cvc', 'cvv', 'security code', 'exp',
    'expiry', 'expiration', 'exp date', 'expdate', 'billing', 'cardholder',
    'name on card', 'card_name', 'payment info', 'payment method', 'card details',
    'debit card', 'creditcard', 'cc-number', 'cc-exp', 'cc-cvv',
]

ADDRESS_KEYWORDS = [
    'street', 'address', 'city', 'zip', 'zipcode', 'postal', 'state',
    'billing address', 'billing zip', 'province', 'country', 'apt', 'apartment',
    'line1', 'line2', 'billing_city', 'billing_zip', 'postal code',
    'billing_state', 'billing_country', 'dir',
]

DOMAINS = [
    ".org", ".com", ".edu", ".net", ".gov", ".us", ".info",
    ".ngo", ".foundation", ".charity", ".church", ".health", ".clinic", ".school",
    ".store", ".shop", ".online", ".site", ".biz", ".co",
    ".io", ".app", ".dev", ".tech", ".ai",
    ".co.uk", ".ca", ".au", ".de", ".fr", ".es", ".mx", ".br",
]

PATH_HINTS = [
    "/donate", "/payment", "/checkout", "/order", "/secure", "/contribute",
    "/support", "/give", "/donation", "/subscribe", "/sponsor", "/fund",
    "/pledge", "/gift", "/cart", "/pay",
]

DORK_INDEXERS = [
    "google.com", "github.com", "exploit-db.com", "greasyfork.org", "0day.today",
    "reddit.com", "pastebin.com", "gist.github.com", "stackoverflow.com", "urlscan.io",
    "packetstormsecurity.com", "googleweblight.com", "html.duckduckgo.com",
    "yandex.com", "bing.com", "waybackmachine.org", "archive.org", "web.archive.org",
    "wikipedia.org", "wikidot.com", "wikia.com", "fandom.com",
    "readthedocs.io", "gitbook.io", "gitbook.com", "docs.github.com",
    "developer.mozilla.org", "w3schools.com", "w3.org", "mdn.io",
    "medium.com", "dev.to", "hashnode.com", "substack.com",
    "support.google.com", "docs.stripe.com", "developer.paypal.com",
    "developer.apple.com", "developers.google.com",
    "quora.com", "yahoo.com", "answers.yahoo.com",
    "amazon.com", "ebay.com", "etsy.com", "aliexpress.com",
    "wordpress.com", "blogspot.com", "tumblr.com", "blogger.com",
    "youtube.com", "twitter.com", "x.com", "facebook.com", "instagram.com",
    "linkedin.com", "pinterest.com", "tiktok.com", "twitch.tv",
    "npmjs.com", "pypi.org", "rubygems.org", "packagist.org",
    "virustotal.com", "shodan.io", "censys.io",
    "cloudflare.com", "godaddy.com", "namecheap.com",
    "php.net", "python.org", "ruby-lang.org",
    "superuser.com", "serverfault.com",
    "trustpilot.com", "tripadvisor.com", "yelp.com",
    "upwork.com", "fiverr.com", "freelancer.com",
    "notion.so", "confluence.atlassian.com", "atlassian.com",
    "stripe.com", "checkout.com", "adyen.com", "squareup.com",
    "braintreepayments.com", "authorize.net", "worldpay.com",
    "2checkout.com", "verifone.com", "klarna.com", "afterpay.com",
    "affirm.com", "mollie.com", "razorpay.com", "mercadopago.com",
    "payoneer.com", "skrill.com", "bluesnap.com", "flutterwave.com",
    "paystack.com", "ebanx.com", "dlocal.com",
    "tomsguide.com", "tomshardware.com", "makeuseof.com", "howtogeek.com",
    "techradar.com", "pcmag.com", "zdnet.com", "wired.com", "theverge.com",
    "arstechnica.com", "theregister.com", "techcrunch.com", "venturebeat.com",
    "forbes.com", "businessinsider.com", "cnet.com", "engadget.com",
    "today.com", "nbcnews.com", "cnn.com", "bbc.com", "reuters.com",
    "odoo.com", "uxplanet.org", "stationx.net", "robloxdatabase.com",
    "eathealthy365.com", "statlogic.io", "hows.tech", "comfybox.floofey.dog",
    "browserstack.com", "askpython.com", "geeksforgeeks.org", "javatpoint.com",
    "vccgenerator.org", "cardguru.io", "getnewidentity.com", "testmuai.com",
    "fakenamegenerator.com", "fakecreditcard.net", "namefake.com",
    "creditcardgenerator.com", "getcreditcardnumbers.com",
    "top10vpn.com", "bestreviews.com", "finder.com", "nerdwallet.com",
    "creditkarma.com", "bankrate.com", "thebalancemoney.com",
    "charityspurse.ai", "txt2give.co",
]

BLACKLISTED_PATH_FRAGMENTS = [
    "/wiki/", "/docs/", "/documentation/", "/blog/", "/news/",
    "/api/", "/api-reference/", "/developer/", "/developers/",
    "/help/article", "/help/en", "/faq/", "/forum/", "/forums/", "/community/",
    "/tutorial/", "/tutorials/", "/guide/", "/guides/",
    "/article/", "/articles/", "/kb/", "/knowledge-base/",
    "/changelog/", "/release-notes/", "/readme",
    "/tag/", "/tags/", "/category/", "/categories/",
    "/about/", "/privacy/", "/terms/", "/legal/",
    "/sitemap", "/wp-admin/", "/wp-login",
    "/search?", "/search/", "?s=", "?q=",
    "/credit-card-generator", "/card-generator", "/card-number-generator",
    "/fake-credit-card", "/virtual-credit-card", "/test-card",
    "/free-tools/", "/online-tools/", "/tools/credit",
    "/resources/", "/resource/", "/features/", "/pricing/",
    "/payment-methods/", "/case-studies/", "/press/", "/investors/",
    "/script/", "/dork", "/bug-bounty", "/responsible-disclosure",
    "/digital-wallet/", "/send-receive-money", "/send-money",
]

DORK_TEMPLATES = [
    ('intext:{phrases} inurl:{path} site:{domain}', 4),
    ('"{phrases}" inurl:{path} site:{domain}', 2),
    ('intext:{phrases} "{path}" site:{domain}', 1),
    ('intext:{phrases} site:{domain} -site:github.com -site:reddit.com', 3),
    ('intext:{phrases} inurl:{path} filetype:php site:{domain}', 1),
    ('intext:{phrases} inurl:{path} site:{domain} intitle:payment', 1),
]

PAYMENT_PROVIDERS = {
    "Stripe": ["js.stripe.com", "stripe.com", "checkout.stripe"],
    "PayPal": ["paypal.com", "www.paypal.com", "paypalobjects.com"],
    "Braintree": ["braintreepayments.com", "braintree"],
    "Authorize.Net": ["authorize.net", "x_card_num"],
    "Square": ["squareup.com", "sqpaymentform"],
    "Adyen": ["adyen.com", "checkoutshopper"],
    "PayU": ["payu.com"],
    "Worldpay": ["worldpay.com"],
    "CyberSource": ["cybersource.com"],
    "2Checkout": ["2checkout.com", "verifone.com"],
    "Checkout.com": ["checkout.com"],
    "Amazon Pay": ["amazonpay.com"],
    "Apple Pay": ["apple-pay", "apple.com/pay"],
    "Google Pay": ["googlepay", "pay.google.com"],
    "Klarna": ["klarna.com"],
    "Afterpay": ["afterpay.com"],
    "Affirm": ["affirm.com"],
    "Mollie": ["mollie.com"],
    "Razorpay": ["razorpay.com"],
    "MercadoPago": ["mercadopago.com"],
    "PagSeguro": ["pagseguro.uol.com.br"],
    "Cielo": ["cielo.com.br"],
    "RedSys": ["redsys.es"],
    "Payoneer": ["payoneer.com"],
    "Skrill": ["skrill.com"],
    "Neteller": ["neteller.com"],
    "WePay": ["wepay.com"],
    "BlueSnap": ["bluesnap.com"],
    "Alipay": ["alipay.com"],
    "UnionPay": ["unionpay"],
    "Bancontact": ["bancontact"],
    "iDEAL": ["ideal.nl"],
    "SEPA": ["sepa"],
    "Giropay": ["giropay"],
    "EPS": ["eps-ueberweisung"],
    "PayFast": ["payfast.co.za"],
    "Flutterwave": ["flutterwave.com"],
    "Paystack": ["paystack.com"],
    "OpenPay": ["openpay.mx"],
    "Ebanx": ["ebanx.com"],
    "DLocal": ["dlocal.com"],
    "CloudPayments": ["cloudpayments.ru"],
    "Fondy": ["fondy.eu"],
}

MIN_DELAY = 0.2
MAX_DELAY = 1.0

PAYMENT_SIGNALS_RE = re.compile(
    r'card.?number|credit.?card|cvv|cvc\b|expir|cardholder|'
    r'checkout|donate|stripe\.js|paypal\.js|payment.?method',
    re.I,
)

DOC_TITLE_RE = re.compile(
    r'<title[^>]*>[^<]*(documentation|api\s+docs?|developer\s+guide|'
    r'reference\s+guide|tutorial|wiki|readme|changelog|release\s+notes|'
    r'knowledge\s+base|user\s+manual)[^<]*</title>',
    re.I,
)

CARD_INPUT_RE = re.compile(r'(card|cc|credit|pan).*', re.I)


def safe_gateway_name(name: str) -> str:
    return re.sub(r'[^a-zA-Z0-9_-]', '_', name.strip()) or "Unknown"


def save_gateway_csv(gateway: str, row: dict):
    gateway_clean = safe_gateway_name(gateway)
    folder = os.path.join(GATEWAY_DIR, gateway_clean)
    os.makedirs(folder, exist_ok=True)
    csv_path = os.path.join(folder, f"{gateway_clean}.csv")
    fieldnames = ["timestamp", "url", "gateway", "server", "cloudflare", "waf", "captcha", "reason"]
    write_header = not os.path.exists(csv_path)
    with open(csv_path, "a", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        writer.writerow({**{"timestamp": datetime.utcnow().isoformat()}, **row})


def ask_for_proxy_usage():
    global USE_PROXIES
    ans = input("\n¿Deseas usar proxies? (s/n): ").strip().lower()
    if ans.startswith("s"):
        USE_PROXIES = True
        load_proxies()
    else:
        USE_PROXIES = False
        print(f"{Y}⚠️ No se usarán proxies.{E}")


def load_proxies():
    global PROXIES, USE_PROXIES
    try:
        with open("proxies.txt", "r") as f:
            PROXIES = [line.strip() for line in f if line.strip()]
        print(f"{C}🔌 {len(PROXIES)} proxies cargados.{E}")
        if not PROXIES:
            USE_PROXIES = False
    except FileNotFoundError:
        print(f"{Y}⚠️ proxies.txt no encontrado. Sin proxies.{E}")
        PROXIES = []
        USE_PROXIES = False


def get_random_proxy():
    if not PROXIES:
        return None
    p = random.choice(PROXIES)
    parts = p.split(":")
    if len(parts) == 2:
        host, port = parts
        return f"http://{host}:{port}"
    elif len(parts) >= 4:
        host, port, user, pwd = parts[0], parts[1], parts[2], parts[3]
        return f"http://{user}:{pwd}@{host}:{port}"
    return None


def find_chrome_executable():
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    local_appdata = os.environ.get("LOCALAPPDATA")
    if local_appdata:
        candidates.append(os.path.join(local_appdata, "Google", "Chrome", "Application", "chrome.exe"))
    for p in candidates:
        if os.path.isfile(p):
            return p
    return shutil.which("chrome") or shutil.which("chrome.exe")


def open_in_chrome(url: str):
    try:
        chrome_path = find_chrome_executable()
        if chrome_path:
            subprocess.Popen([chrome_path, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        try:
            controller = webbrowser.get("chrome")
            controller.open(url)
            return
        except Exception:
            pass
        subprocess.Popen(["cmd", "/c", "start", "", "chrome", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f"{R}❌ No se pudo abrir Chrome: {e}{E}")


def load_visited_urls():
    if os.path.exists(visited_file):
        try:
            with open(visited_file, "r", encoding="utf8") as vf:
                for line in vf:
                    url = line.strip()
                    if url:
                        visited.add(url)
                        visited_persisted[url] = datetime.utcnow().isoformat()
        except Exception as e:
            print(f"{Y}⚠️ Error leyendo {visited_file}: {e}{E}")


def persist_visited_url(url: str):
    try:
        with _visited_lock:
            if url not in visited:
                visited.add(url)
                visited_persisted[url] = datetime.utcnow().isoformat()
                with open(visited_file, "a", encoding="utf8") as vf:
                    vf.write(url + "\n")
    except Exception as e:
        print(f"{Y}⚠️ No se pudo escribir {visited_file}: {e}{E}")


def weighted_choice(choices):
    total = sum(w for _, w in choices)
    r = random.uniform(0, total)
    upto = 0
    for val, w in choices:
        if upto + w >= r:
            return val
        upto += w
    return choices[-1][0]


def load_seed_phrases(seed_file="seeds.txt"):
    if os.path.exists(seed_file):
        with open(seed_file, "r", encoding="utf8") as f:
            return [l.strip() for l in f if l.strip()]
    return []


def build_phrase_from_keywords(kcount=2):
    pool = [
        "Card Number", "Expiration Date", "Security Code", "Billing Zip",
        "Name on Card", "CVV", "Submit Payment", "Donate",
        "Enter your payment information", "Donation Amount",
        "Cardholder Name", "Payment Method", "Card Details",
    ]
    return " ".join(random.sample(pool, kcount))


def generate_random_dorks_improved(n=30, seed_file=None):
    seeds = load_seed_phrases(seed_file) if seed_file else []
    queries = []
    for _ in range(n):
        template = weighted_choice([(tplt, w) for tplt, w in DORK_TEMPLATES])
        domain = random.choice(DOMAINS)
        path = random.choice(PATH_HINTS)
        if seeds and random.random() < 0.25:
            phrases = random.choice(seeds)
        else:
            if random.random() < 0.25:
                parts = [build_phrase_from_keywords(kcount=1) for _ in range(random.randint(1, 3))]
                phrases = "(" + " OR ".join(f'"{p}"' for p in parts) + ")"
            else:
                phrases = build_phrase_from_keywords(kcount=random.choice([1, 2, 3]))
        q = template.format(phrases=phrases, path=path, domain=domain)
        if random.random() < 0.25:
            q += " -site:github.com -site:reddit.com -site:pastebin.com"
        queries.append(q)
    uniq = list(dict.fromkeys(queries))
    random.shuffle(uniq)
    return uniq


def is_blacklisted_url(url: str) -> bool:
    url_lower = url.lower()
    if any(token in url_lower for token in DORK_INDEXERS):
        return True
    if any(frag in url_lower for frag in BLACKLISTED_PATH_FRAGMENTS):
        return True
    return False


def safe_get(url, timeout=12, proxy=None, max_attempts=2):
    attempt = 0
    last_exc = None
    while attempt < max_attempts:
        try:
            headers = {"User-Agent": ua.random}
            res = requests.get(
                url, headers=headers, impersonate="chrome110",
                timeout=timeout, proxy=proxy, allow_redirects=True,
            )
            return res
        except Exception as e:
            last_exc = e
            attempt += 1
            time.sleep((2 ** attempt) + random.random())
    raise last_exc


def quick_has_payment_signals(html: str) -> bool:
    return bool(PAYMENT_SIGNALS_RE.search(html[:60000]))


def is_doc_page(html: str) -> bool:
    return bool(DOC_TITLE_RE.search(html[:3000]))


WORD_BOUNDARY_TOKENS = {"sepa", "giropay", "bancontact", "unionpay", "ideal", "eps"}


def detect_payment_gateway_from_html(html_text):
    text = html_text.lower()
    for name, tokens in PAYMENT_PROVIDERS.items():
        for tk in tokens:
            if tk in WORD_BOUNDARY_TOKENS:
                if re.search(r'\b' + re.escape(tk) + r'\b', text):
                    return name
            elif tk in text:
                return name
    return "Unknown"


def detect_security(html: str, headers: dict) -> dict:
    text = html.lower()
    server = (headers.get("server") or headers.get("Server") or "").lower()
    cloudflare = bool(
        "cloudflare" in server
        or headers.get("cf-ray")
        or headers.get("cf-cache-status")
    )
    waf = any(
        headers.get(h)
        for h in ["x-firewall", "x-waf", "x-sucuri-id", "x-akamai-transformed", "x-akamai-edgescape"]
    )
    captcha = any(x in text for x in ["recaptcha", "g-recaptcha", "hcaptcha", "turnstile", "cf-chl-bypass"])
    return {
        "server": server or "unknown",
        "cloudflare": "on" if cloudflare else "off",
        "waf": "yes" if waf else "no",
        "captcha": "yes" if captcha else "no",
    }


def analyze_forms_and_scripts(html: str):
    soup = BeautifulSoup(html, "html.parser")
    findings = {"forms": [], "iframes": [], "scripts": [], "input_summary": Counter()}
    for form in soup.find_all("form"):
        action = form.get("action", "").strip()
        method = (form.get("method") or "get").lower()
        inputs = []
        for inp in form.find_all(["input", "select", "textarea"]):
            name = (inp.get("name") or inp.get("id") or inp.get("placeholder") or "").strip()
            typ = (inp.get("type") or "text").lower()
            inputs.append({"name": name, "type": typ})
            if name:
                findings["input_summary"][name.lower()] += 1
        findings["forms"].append({"action": action, "method": method, "inputs_count": len(inputs), "inputs": inputs})
    for ifr in soup.find_all("iframe"):
        src = (ifr.get("src") or "").strip()
        findings["iframes"].append(src)
    for s in soup.find_all("script"):
        src = s.get("src")
        txt = s.get_text()
        if src:
            findings["scripts"].append(src)
        if txt and len(txt) < 4000:
            findings["scripts"].append(txt[:200])
    return findings


def looks_like_full_payment_form(html: str):
    formscripts = analyze_forms_and_scripts(html)
    for f in formscripts["forms"]:
        inputs_text = " ".join(i.get("name", "") + " " + i.get("type", "") for i in f["inputs"])
        score_payment = sum(1 for k in KEYWORDS if k in inputs_text.lower())
        score_address = sum(1 for a in ADDRESS_KEYWORDS if a in inputs_text.lower())
        card_names = sum(1 for i in f["inputs"] if CARD_INPUT_RE.match(i.get("name", "") or ""))
        if (
            (score_payment >= 2 and score_address >= 1)
            or (card_names >= 1 and score_address >= 1)
            or (f["inputs_count"] >= 5 and score_payment >= 2)
        ):
            return True

    script_iframe_text = " ".join(formscripts["scripts"] + formscripts["iframes"]).lower()
    if script_iframe_text:
        prov_loaded = detect_payment_gateway_from_html(script_iframe_text)
        if prov_loaded != "Unknown":
            for f in formscripts["forms"]:
                inputs_text = " ".join(i.get("name", "") + " " + i.get("type", "") for i in f["inputs"])
                if (
                    any(a in inputs_text.lower() for a in ADDRESS_KEYWORDS)
                    and f["inputs_count"] >= 3
                ):
                    return True
    return False


def is_almost_full_payment_form_without_cvv(html: str):
    formscripts = analyze_forms_and_scripts(html)
    for f in formscripts["forms"]:
        inputs_text = " ".join(i.get("name", "") + " " + i.get("type", "") for i in f["inputs"])
        score_payment = sum(1 for k in KEYWORDS if k in inputs_text.lower())
        score_address = sum(1 for a in ADDRESS_KEYWORDS if a in inputs_text.lower())
        has_cvv = any(
            "cvv" in (i.get("name", "") or "").lower() or "cvc" in (i.get("name", "") or "").lower()
            for i in f["inputs"]
        )
        if not has_cvv and score_payment >= 2 and score_address >= 1:
            return True
    return False


def log_to_file_structured(filename: str, url: str, sec: dict, gateway: str, status: str, details: dict = None):
    with open(filename, "a", encoding="utf8") as f:
        f.write(
            f"\n---\nURL: {url}\nTime: {datetime.utcnow().isoformat()}Z\n"
            f"Status: {status}\nServer: {sec.get('server')}\n"
            f"Cloudflare: {sec.get('cloudflare')}\nWAF: {sec.get('waf')}\n"
            f"Captcha: {sec.get('captcha')}\nGateway: {gateway}\n"
        )
        if details:
            for k, v in details.items():
                f.write(f"{k}: {v}\n")


def save_candidate_csv(row: dict):
    write_header = not os.path.exists(candidates_csv)
    with open(candidates_csv, "a", encoding="utf8", newline="") as csvfile:
        writer = csv.DictWriter(
            csvfile,
            fieldnames=["timestamp", "url", "gateway", "server", "cloudflare", "waf", "captcha", "reason"],
        )
        if write_header:
            writer.writeheader()
        writer.writerow({**{"timestamp": datetime.utcnow().isoformat()}, **row})


def analyze_url(url: str, open_on_match=True, max_attempts=2):
    clean_url = url.split("?")[0].split("#")[0].strip()
    if not clean_url:
        return
    if is_blacklisted_url(clean_url) or clean_url in visited:
        return
    persist_visited_url(clean_url)
    try:
        proxy = get_random_proxy() if USE_PROXIES else None
        res = safe_get(clean_url, timeout=12, proxy=proxy, max_attempts=max_attempts)
        if res is None:
            return
        if res.status_code != 200 or "text/html" not in res.headers.get("content-type", ""):
            return
        html = res.text
        if len(html) > MAX_HTML_BYTES:
            return
        if not quick_has_payment_signals(html) or is_doc_page(html):
            return
        gateway = detect_payment_gateway_from_html(html)
        sec_info = detect_security(html, res.headers or {})
        formscripts = analyze_forms_and_scripts(html)
        if looks_like_full_payment_form(html):
            save_gateway_csv(gateway, {
                "url": clean_url, "gateway": gateway,
                "server": sec_info.get("server"), "cloudflare": sec_info.get("cloudflare"),
                "waf": sec_info.get("waf"), "captcha": sec_info.get("captcha"), "reason": "COMPLETO",
            })
            print(f"{G}✅ {clean_url} [{gateway}] - candidato completo{E}")
            log_to_file_structured(log_file, clean_url, sec_info, gateway, "COMPLETO", {
                "forms": len(formscripts["forms"]), "iframes": len(formscripts["iframes"]),
            })
            save_candidate_csv({
                "url": clean_url, "gateway": gateway, "server": sec_info.get("server"),
                "cloudflare": sec_info.get("cloudflare"), "waf": sec_info.get("waf"),
                "captcha": sec_info.get("captcha"), "reason": "full_form",
            })
            if OPEN_CHROME_ON_COMPLETE and open_on_match:
                with _open_lock:
                    global _opened_count
                    if _opened_count < MAX_CHROME_TABS:
                        _opened_count += 1
                        open_in_chrome(clean_url)
        elif is_almost_full_payment_form_without_cvv(html):
            save_gateway_csv(gateway, {
                "url": clean_url, "gateway": gateway,
                "server": sec_info.get("server"), "cloudflare": sec_info.get("cloudflare"),
                "waf": sec_info.get("waf"), "captcha": sec_info.get("captcha"), "reason": "MISSING_CVV",
            })
            print(f"{B}🕦 {clean_url} [missing CVV]{E}")
            log_to_file_structured(log_file, clean_url, sec_info, gateway, "MISSING_CVV", {
                "forms": len(formscripts["forms"]),
            })
            save_candidate_csv({
                "url": clean_url, "gateway": gateway, "server": sec_info.get("server"),
                "cloudflare": sec_info.get("cloudflare"), "waf": sec_info.get("waf"),
                "captcha": sec_info.get("captcha"), "reason": "missing_cvv",
            })
        else:
            iframe_providers = []
            for src in formscripts["iframes"]:
                for name, tokens in PAYMENT_PROVIDERS.items():
                    if any(t in (src or "").lower() for t in tokens):
                        iframe_providers.append(name)
            if iframe_providers:
                print(f"{C}🔗 {clean_url} [iframe: {','.join(set(iframe_providers))}]{E}")
                log_to_file_structured(log_file, clean_url, sec_info, gateway, "IFRAME_CANDIDATE", {
                    "providers": iframe_providers,
                })
                save_candidate_csv({
                    "url": clean_url, "gateway": ",".join(set(iframe_providers)) or gateway,
                    "server": sec_info.get("server"), "cloudflare": sec_info.get("cloudflare"),
                    "waf": sec_info.get("waf"), "captcha": sec_info.get("captcha"), "reason": "iframe_provider",
                })
    except Exception:
        pass


def duckduckgo_crawl(max_urls_per_query=25, num_dorks=35, workers=20, sleep_between_queries=0.5, seeds=None):
    load_visited_urls()
    open(log_file, "w").close()
    queries = generate_random_dorks_improved(num_dorks, seed_file=seeds)
    print(f"{C}🧭 Generadas {len(queries)} queries. Empezando crawl...{E}")
    with ThreadPoolExecutor(max_workers=workers) as executor:
        try:
            with DDGS() as ddgs:
                for i, q in enumerate(queries, start=1):
                    print(f"{C}[{i}/{len(queries)}] 🔍 {q}{E}")
                    try:
                        results = ddgs.text(q, max_results=max_urls_per_query)
                    except Exception as e:
                        print(f"{R}❌ DDGS error: {e}{E}")
                        time.sleep(sleep_between_queries)
                        continue
                    futures = [
                        executor.submit(analyze_url, r["href"])
                        for r in results
                        if r.get("href") and not is_blacklisted_url(r["href"])
                    ]
                    for future in as_completed(futures):
                        try:
                            future.result()
                        except Exception:
                            pass
                    time.sleep(random.uniform(sleep_between_queries, sleep_between_queries + 0.6))
        except Exception as e:
            print(f"{R}❌ Error general: {e}{E}")
    print(f"\n{B}📅 Finalizado.\n✅ {log_file}\n📋 {candidates_csv}{E}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Crawler de dorks (DDGS).")
    parser.add_argument("--max-results", type=int, default=5000)
    parser.add_argument("--num-dorks", type=int, default=5000)
    parser.add_argument("--workers", type=int, default=20)
    parser.add_argument("--sleep", type=float, default=0.5)
    parser.add_argument("--use-proxies", choices=["yes", "no"])
    parser.add_argument("--no-open", action="store_true")
    parser.add_argument("--open-tabs", type=int, default=2)
    parser.add_argument("--seeds", type=str)
    args = parser.parse_args()

    OPEN_CHROME_ON_COMPLETE = False
    MAX_CHROME_TABS = args.open_tabs

    if args.use_proxies == "yes":
        USE_PROXIES = True
        load_proxies()
    elif args.use_proxies == "no":
        USE_PROXIES = False
    else:
        try:
            ask_for_proxy_usage()
        except Exception:
            USE_PROXIES = False

    duckduckgo_crawl(
        max_urls_per_query=args.max_results,
        num_dorks=args.num_dorks,
        workers=args.workers,
        sleep_between_queries=args.sleep,
        seeds=args.seeds,
    )
