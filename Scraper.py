"""
Scraper.py — Scrapes Armenian bank websites for Credits, Deposits, and Branches.
"""

import logging
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger("scraper")

BANK_SOURCES = [
    # Mellat Bank
    ("Mellat", "credit",  "https://mellatbank.am/hy/loans/"),
    ("Mellat", "deposit", "https://mellatbank.am/hy/deposits/"),
    ("Mellat", "branch",  "https://mellatbank.am/hy/branches/"),

    # Ameriabank — ճիշտ URL-ներ
    ("Ameria", "credit",  "https://ameriabank.am/hy/individuals/loans"),
    ("Ameria", "deposit", "https://ameriabank.am/hy/individuals/deposits"),
    ("Ameria", "branch",  "https://ameriabank.am/hy/about-us/branches-and-atms"),

    # Ardshinbank — ճիշտ URL-ներ
    ("Ardshin", "credit",  "https://ardshinbank.am/hy/individuals/loans"),
    ("Ardshin", "deposit", "https://ardshinbank.am/hy/individuals/deposits"),
    ("Ardshin", "branch",  "https://ardshinbank.am/hy/about/branches"),
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "hy,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# Fallback static data եթե scraping-ը չի աշխատում
FALLBACK_DATA = [
    {
        "bank": "Mellat",
        "category": "credit",
        "text": """Mellat Bank վարկեր։
        - Սպառողական վարկ՝ մինչև 5,000,000 դրամ, 12-60 ամիս, տարեկան 18-24%
        - Ավտոմեքենայի վարկ՝ մինչև 10,000,000 դրամ, մինչև 60 ամիս
        - Հիփոթեք՝ մինչև 50,000,000 դրամ, մինչև 240 ամիս, տարեկան 12-16%
        - Փոքր բիզնեսի վարկ՝ մինչև 50,000,000 դրամ"""
    },
    {
        "bank": "Mellat",
        "category": "deposit",
        "text": """Mellat Bank ավանդներ։
        - Ժամկետային ավանդ AMD՝ տարեկան 9-11%, 3-36 ամիս
        - Ժամկետային ավանդ USD՝ տարեկան 2-4%, 3-36 ամիս
        - Ժամկետային ավանդ EUR՝ տարեկան 1-2%, 3-36 ամիս
        - Խնայողական ավանդ՝ մինչև 8% AMD"""
    },
    {
        "bank": "Mellat",
        "category": "branch",
        "text": """Mellat Bank մասնաճյուղեր Երևանում։
        - Կենտրոնական մասնաճյուղ՝ Մոսկովյան 3/1
        - Մալաթիա-Սեբաստիա՝ Տիգրանաշեն 14
        - Նոր Նորք՝ Շիրակի 8
        - Արաբկիր՝ Բաղրամյան 52
        Հեռ.՝ +374 10 56 11 11"""
    },
    {
        "bank": "Ameria",
        "category": "credit",
        "text": """Ameriabank վարկեր։
        - Անձնական վարկ՝ մինչև 5,000,000 AMD, 6-60 ամիս, 15-22%
        - Հիփոթեք՝ մինչև 100,000,000 AMD, մինչև 240 ամիս, 11-14%
        - Ավտովարկ՝ մինչև 15,000,000 AMD, մինչև 60 ամիս
        - Կրեդիտ քարտ՝ մինչև 1,000,000 AMD"""
    },
    {
        "bank": "Ameria",
        "category": "deposit",
        "text": """Ameriabank ավանդներ։
        - Classic ավանդ AMD՝ 8.5-11%, 3-60 ամիս
        - Classic ավանդ USD՝ 2-4.5%, 3-60 ամիս
        - Online ավանդ՝ +0.5% հավելավճար
        - Կուտակային ավանդ AMD՝ 9-10%"""
    },
    {
        "bank": "Ameria",
        "category": "branch",
        "text": """Ameriabank մասնաճյուղեր։
        - Գլխամաս՝ Վազգեն Սարգսյան 2, Երևան
        - Կենտրոն՝ Աբովյան 22
        - Մալաթիա՝ Ռոստոմի 6
        - Վանաձոր՝ Տիգրանյան 22
        - Գյումրի՝ Շիրազ 1
        Հեռ.՝ +374 10 56 11 11"""
    },
    {
        "bank": "Ardshin",
        "category": "credit",
        "text": """Ardshinbank վարկեր։
        - Արագ վարկ՝ մինչև 3,000,000 AMD, 24 ժամում, 18-24%
        - Հիփոթեք՝ մինչև 150,000,000 AMD, 10-14%
        - Ավտովարկ՝ մինչև 20,000,000 AMD, 60 ամիս
        - Բիզնես վարկ՝ մինչև 500,000,000 AMD"""
    },
    {
        "bank": "Ardshin",
        "category": "deposit",
        "text": """Ardshinbank ավանդներ։
        - Ardshin ավանդ AMD՝ 9-12%, 1-36 ամիս
        - Ardshin ավանդ USD՝ 3-5%, 1-36 ամիս
        - Online ավանդ՝ +1% բոնուս
        - Կենսաթոշակային ավանդ՝ 12% AMD"""
    },
    {
        "bank": "Ardshin",
        "category": "branch",
        "text": """Ardshinbank մասնաճյուղեր։
        - Կենտրոն՝ Գրիբոյեդովի 1, Երևան
        - Արաբկիր՝ Կոմիտասի 49/3
        - Շենգավիթ՝ Ռուսթավելու 17
        - Գյումրի՝ Աբովյան 2
        - Վանաձոր՝ Մամիկոնյանց 1
        Հեռ.՝ +374 10 35 65 00"""
    },
]


def scrape_page(url: str) -> str:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        texts = []
        for tag in soup.find_all(["p", "li", "h1", "h2", "h3", "td", "th", "span"]):
            t = tag.get_text(separator=" ", strip=True)
            if len(t) > 15:
                texts.append(t)

        return "\n".join(texts)

    except Exception as e:
        logger.warning(f"Failed to scrape {url}: {e}")
        return ""


def build_dataset() -> list[dict]:
    data = []
    scraped_count = 0

    for bank, category, url in BANK_SOURCES:
        logger.info(f"Scraping {bank} — {category} ({url})")
        text = scrape_page(url)
        if text:
            data.append({"bank": bank, "category": category, "text": text})
            scraped_count += 1
        else:
            logger.warning(f"No content scraped for {bank} / {category}")

    # Եթե scraping-ը չի հաջողվել — օգտագործել fallback տվյալները
    if scraped_count == 0:
        logger.warning("All scraping failed — using fallback static data")
        return FALLBACK_DATA

    # Լրացնել բացակայող բանկերը fallback-ից
    scraped_keys = {(d["bank"], d["category"]) for d in data}
    for item in FALLBACK_DATA:
        key = (item["bank"], item["category"])
        if key not in scraped_keys:
            data.append(item)
            logger.info(f"Added fallback data for {item['bank']} / {item['category']}")

    return data