"""Generate the fictional outdoor-gear shop in Persian (demo_site/) and English (demo_site_en/)."""

import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent.parent


def toman(number: int) -> str:
    persian = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    return f"{number:,}".replace(",", "٬").translate(persian) + " تومان"


# products: slug, name, category, price, in stock, description, specs
FA = {
    "out": "demo_site", "lang": "fa", "dir": "rtl", "shop": "کوه‌نما", "currency": "IRT",
    "title": "کوه‌نما، لوازم کوهنوردی", "assistant": "دستیار فروشگاه کوه‌نما", "money": toman,
    "intro": "فروشگاه نمایشی لوازم کوهنوردی. همه محصولات ساختگی هستند.",
    "price": "قیمت", "status": "وضعیت", "in": "موجود", "out_of_stock": "ناموجود",
    "suggestions": "هزینه ارسال چقدر است؟|کفش ضدآب دارید؟|شرایط مرجوعی چیست؟",
    "products": [
        ("alborz-boot", "کفش کوهنوردی البرز", "کفش", 4850000, True,
         "کفش ساق‌دار ضدآب برای مسیرهای سنگی و برفی. زیره ضدلغزش و محافظ پنجه دارد.",
         {"وزن": "۱۲۰۰ گرم (جفت)", "ضدآب": "بله", "سایزها": "۳۹ تا ۴۶", "مناسب برای": "کوهنوردی سه‌فصل و زمستان سبک"}),
        ("dasht-shoe", "کفش پیاده‌روی دشت", "کفش", 2650000, True,
         "کفش سبک و تنفس‌پذیر برای طبیعت‌گردی یک‌روزه و استفاده شهری.",
         {"وزن": "۶۸۰ گرم (جفت)", "ضدآب": "خیر", "سایزها": "۳۷ تا ۴۵", "مناسب برای": "مسیرهای هموار و هوای خشک"}),
        ("sabalan-tent", "چادر دونفره سبلان", "چادر", 7900000, True,
         "چادر دوپوش سه‌فصل با ستون آلومینیومی که یک نفر در پنج دقیقه برپا می‌کند.",
         {"وزن": "۲٫۴ کیلوگرم", "ظرفیت": "۲ نفر", "مقاومت در برابر باران": "۳۰۰۰ میلی‌متر", "فصل": "بهار، تابستان، پاییز"}),
        ("dena-tent", "چادر چهارنفره دنا", "چادر", 12400000, False,
         "چادر خانوادگی با دو ورودی و فضای جلویی برای وسایل.",
         {"وزن": "۵٫۱ کیلوگرم", "ظرفیت": "۴ نفر", "مقاومت در برابر باران": "۲۰۰۰ میلی‌متر", "فصل": "بهار، تابستان"}),
        ("zagros-pack", "کوله‌پشتی ۵۰ لیتری زاگرس", "کوله‌پشتی", 3980000, True,
         "کوله چندروزه با پشتی قابل تنظیم، کاور باران و جای کیسه آب.",
         {"حجم": "۵۰ لیتر", "وزن": "۱٫۶ کیلوگرم", "کاور باران": "دارد", "مناسب برای": "سفرهای دو تا چهار روزه"}),
        ("kavir-bag", "کیسه خواب کویر", "کیسه خواب", 3350000, True,
         "کیسه خواب الیافی برای شب‌های سرد کویر و پاییز کوهستان.",
         {"دمای آسایش": "۰ درجه", "دمای حدی": "منفی ۷ درجه", "وزن": "۱٫۵ کیلوگرم", "جنس پرکننده": "الیاف مصنوعی"}),
    ],
    "pages": {
        "shipping": ("شیوه و هزینه ارسال", [
            "سفارش‌های تهران یک تا دو روز کاری و شهرهای دیگر سه تا پنج روز کاری تحویل می‌شود.",
            "هزینه ارسال ۹۵ هزار تومان است و برای خرید بالای ۵ میلیون تومان ارسال رایگان است.",
            "بعد از تحویل به پست، کد رهگیری پیامک می‌شود.",
        ]),
        "returns": ("شرایط مرجوعی و تعویض", [
            "تا ۷ روز پس از تحویل، کالای استفاده‌نشده با برچسب و بسته‌بندی اصلی را پس می‌گیریم.",
            "تعویض سایز کفش یک بار رایگان است.",
            "کیسه خواب به دلایل بهداشتی، در صورت باز شدن پلمب، قابل مرجوع کردن نیست.",
            "مبلغ مرجوعی حداکثر ۵ روز کاری پس از بررسی کالا به حساب شما برمی‌گردد.",
        ]),
        "warranty": ("گارانتی محصولات", [
            "چادرها و کوله‌ها ۱۲ ماه گارانتی دوخت و زیپ دارند.",
            "کفش‌ها ۶ ماه گارانتی جداشدگی زیره دارند. سایش طبیعی شامل گارانتی نیست.",
        ]),
    },
}

EN = {
    "out": "demo_site_en", "lang": "en", "dir": "ltr", "shop": "Kuhnama", "currency": "EUR",
    "title": "Kuhnama outdoor gear", "assistant": "Kuhnama shop assistant", "money": "€{:,}".format,
    "intro": "A demo shop for hiking and camping gear. All products are fictional.",
    "price": "Price", "status": "Availability", "in": "In stock", "out_of_stock": "Out of stock",
    "suggestions": "How much is shipping?|Do you have waterproof boots?|What is your return policy?",
    "products": [
        ("alborz-boot", "Alborz hiking boots", "Shoes", 169, True,
         "Waterproof ankle boots for rocky and snowy trails, with a non-slip sole and a toe guard.",
         {"Weight": "1200 g (pair)", "Waterproof": "Yes", "Sizes": "39 to 46",
          "Best for": "Three-season hiking and light winter use"}),
        ("dasht-shoe", "Dasht walking shoes", "Shoes", 89, True,
         "Light, breathable shoes for day walks and everyday use in town.",
         {"Weight": "680 g (pair)", "Waterproof": "No", "Sizes": "37 to 45",
          "Best for": "Flat paths and dry weather"}),
        ("sabalan-tent", "Sabalan two-person tent", "Tents", 249, True,
         "A double-wall three-season tent with aluminium poles that one person can pitch in five minutes.",
         {"Weight": "2.4 kg", "Capacity": "2 people", "Rain protection": "3000 mm",
          "Season": "Spring, summer, autumn"}),
        ("dena-tent", "Dena four-person tent", "Tents", 379, False,
         "A family tent with two entrances and a porch for your gear.",
         {"Weight": "5.1 kg", "Capacity": "4 people", "Rain protection": "2000 mm",
          "Season": "Spring, summer"}),
        ("zagros-pack", "Zagros 50 L backpack", "Backpacks", 129, True,
         "A multi-day backpack with an adjustable back, a rain cover and a hydration sleeve.",
         {"Volume": "50 L", "Weight": "1.6 kg", "Rain cover": "Included",
          "Best for": "Trips of two to four days"}),
        ("kavir-bag", "Kavir sleeping bag", "Sleeping bags", 99, True,
         "A synthetic sleeping bag for cold desert nights and autumn in the mountains.",
         {"Comfort temperature": "0 °C", "Limit temperature": "-7 °C", "Weight": "1.5 kg",
          "Filling": "Synthetic fibre"}),
    ],
    "pages": {
        "shipping": ("Shipping", [
            "Orders arrive in 3 to 5 working days.",
            "Shipping costs €4.90 and is free for orders over €150.",
            "We send you a tracking code by text message once the parcel is on its way.",
        ]),
        "returns": ("Returns and exchanges", [
            "Our return policy: send back unused goods in the original packaging within 14 days.",
            "Exchanging shoes for another size is free once.",
            "For hygiene reasons, sleeping bags cannot be returned once the seal is broken.",
            "Refunds are paid within 5 working days after we have checked the goods.",
        ]),
        "warranty": ("Warranty", [
            "Tents and backpacks have a 12-month warranty on seams and zips.",
            "Shoes have a 6-month warranty against sole separation. Normal wear is not covered.",
        ]),
    },
}

CSS = """body{margin:0;font-family:Vazirmatn,Tahoma,sans-serif;background:#f6f5f1;color:#22302b;line-height:1.9}
header{background:#1f5d4c;color:#fff}header div,main{max-width:960px;margin:auto;padding:16px 20px}
header div{display:flex;flex-wrap:wrap;gap:8px 22px;align-items:center}header a{color:#fff;text-decoration:none}
header strong{font-size:20px}h1{font-size:26px}ul.grid{list-style:none;padding:0;display:grid;gap:14px;
grid-template-columns:repeat(auto-fill,minmax(250px,1fr))}ul.grid li{background:#fff;border:1px solid #dcded6;border-radius:10px;padding:16px}
ul.grid a{color:#1f5d4c;font-weight:700}table{border-collapse:collapse;background:#fff}td{border:1px solid #dcded6;padding:8px 14px}"""


def render(shop: dict, title: str, body: str, head: str = "") -> str:
    nav = "".join(f'<a href="{slug}.html">{escape(t)}</a>' for slug, (t, _) in shop["pages"].items())
    return f"""<!DOCTYPE html>
<html lang="{shop['lang']}" dir="{shop['dir']}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title><style>{CSS}</style>{head}</head>
<body><header><div><a href="index.html"><strong>{shop['shop']}</strong></a>{nav}</div></header>
<main><h1>{escape(title)}</h1>{body}</main>
<script src="/widget.js" data-lang="{shop['lang']}" data-title="{shop['assistant']}"
 data-suggestions="{shop['suggestions']}" defer></script>
</body></html>
"""


def build(shop: dict) -> None:
    out = ROOT / shop["out"]
    out.mkdir(exist_ok=True)

    def write(name: str, html: str) -> None:
        (out / f"{name}.html").write_text(html, encoding="utf-8", newline="\n")

    cards = ""
    for slug, name, category, price, stock, description, specs in shop["products"]:
        label = shop["money"](price) if stock else shop["out_of_stock"]
        cards += (f'<li><a href="{slug}.html">{escape(name)}</a>'
                  f"<p>{escape(description)}</p><p>{label}</p></li>")
        ld = {
            "@context": "https://schema.org", "@type": "Product", "name": name, "sku": slug,
            "category": category, "brand": {"@type": "Brand", "name": shop["shop"]},
            "offers": {"@type": "Offer", "price": price, "priceCurrency": shop["currency"],
                       "availability": f"https://schema.org/{'InStock' if stock else 'OutOfStock'}"},
        }
        rows = "".join(f"<tr><td>{escape(k)}</td><td>{escape(v)}</td></tr>" for k, v in specs.items())
        status = shop["in"] if stock else shop["out_of_stock"]
        body = (f"<p>{escape(description)}</p><p>{shop['price']}: {shop['money'](price)}</p>"
                f"<p>{shop['status']}: {status}</p><table>{rows}</table>")
        head = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
        write(slug, render(shop, name, body, head))
    for slug, (title, lines) in shop["pages"].items():
        write(slug, render(shop, title, "".join(f"<p>{escape(line)}</p>" for line in lines)))
    write("index", render(shop, shop["title"], f'<p>{shop["intro"]}</p><ul class="grid">{cards}</ul>'))


if __name__ == "__main__":
    for language in (FA, EN):
        build(language)
