"""Generate demo_site/: a small fictional Persian outdoor-gear shop."""

import json
from html import escape
from pathlib import Path

OUT = Path(__file__).parent.parent / "demo_site"
SHOP = "کوه‌نما"

# slug, name, category, price (toman), in stock, description, specs
PRODUCTS = [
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
]

PAGES = {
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
}

CSS = """body{margin:0;font-family:Vazirmatn,Tahoma,sans-serif;background:#f6f5f1;color:#22302b;line-height:1.9}
header{background:#1f5d4c;color:#fff}header div,main{max-width:960px;margin:auto;padding:16px 20px}
header div{display:flex;flex-wrap:wrap;gap:8px 22px;align-items:center}header a{color:#fff;text-decoration:none}
header strong{font-size:20px}h1{font-size:26px}ul.grid{list-style:none;padding:0;display:grid;gap:14px;
grid-template-columns:repeat(auto-fill,minmax(250px,1fr))}ul.grid li{background:#fff;border:1px solid #dcded6;border-radius:10px;padding:16px}
ul.grid a{color:#1f5d4c;font-weight:700}table{border-collapse:collapse;background:#fff}td{border:1px solid #dcded6;padding:8px 14px}"""


def digits(number: int) -> str:
    return f"{number:,}".replace(",", "٬").translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def render(title: str, body: str, head: str = "") -> str:
    nav = "".join(f'<a href="{slug}.html">{escape(t)}</a>' for slug, (t, _) in PAGES.items())
    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title><style>{CSS}</style>{head}</head>
<body><header><div><a href="index.html"><strong>{SHOP}</strong></a>{nav}</div></header>
<main><h1>{escape(title)}</h1>{body}</main>
<script src="/widget.js" data-lang="fa" data-title="دستیار فروشگاه {SHOP}"
 data-suggestions="هزینه ارسال چقدر است؟|کفش ضدآب دارید؟|شرایط مرجوعی چیست؟" defer></script>
</body></html>
"""


def main() -> None:
    OUT.mkdir(exist_ok=True)
    cards = ""
    for slug, name, category, price, stock, description, specs in PRODUCTS:
        label = f"{digits(price)} تومان" if stock else "ناموجود"
        cards += f'<li><a href="{slug}.html">{escape(name)}</a><p>{escape(description)}</p><p>{label}</p></li>'
        ld = {
            "@context": "https://schema.org", "@type": "Product", "name": name, "sku": slug,
            "category": category, "brand": {"@type": "Brand", "name": SHOP},
            "offers": {"@type": "Offer", "price": price, "priceCurrency": "IRT",
                       "availability": f"https://schema.org/{'InStock' if stock else 'OutOfStock'}"},
        }
        rows = "".join(f"<tr><td>{escape(k)}</td><td>{escape(v)}</td></tr>" for k, v in specs.items())
        body = (f"<p>{escape(description)}</p><p>قیمت: {digits(price)} تومان</p>"
                f"<p>وضعیت: {'موجود' if stock else 'ناموجود'}</p><table>{rows}</table>")
        head = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
        (OUT / f"{slug}.html").write_text(render(name, body, head), encoding="utf-8")
    for slug, (title, lines) in PAGES.items():
        body = "".join(f"<p>{escape(line)}</p>" for line in lines)
        (OUT / f"{slug}.html").write_text(render(title, body), encoding="utf-8")
    index = f'<p>فروشگاه نمایشی لوازم کوهنوردی. همه محصولات ساختگی هستند.</p><ul class="grid">{cards}</ul>'
    (OUT / "index.html").write_text(render(f"{SHOP}، لوازم کوهنوردی", index), encoding="utf-8")


if __name__ == "__main__":
    main()
