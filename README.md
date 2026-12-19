# Business Dashboard — داشبورد فروش

آپلود اکسل خروجی حسابداری ← تحلیل روی سرور ← داشبورد (فروش، پرفروش‌ها، تعداد سفارش، پیشرفت تا هدف).
فایل آپلودی روی دیسک ذخیره نمی‌شود. این ریپو را **Private** نگه دارید.

## اجرای محلی
```
python -m venv .venv && source .venv/bin/activate   # ویندوز: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
قبل از اجرا رمز ورود را تنظیم کنید (ویندوز: `set ACCESS_PASSWORD=1234`، مک/لینوکس: `export ACCESS_PASSWORD=1234`).
آدرس: http://127.0.0.1:8000

## انتشار آنلاین (Render)
1. ریپو را روی GitHub (Private) آپلود کنید.
2. در render.com وارد شوید ← New ← **Blueprint** ← ریپو را انتخاب کنید (فایل `render.yaml` همه‌چیز را تنظیم می‌کند).
3. در مرحله‌ی ساخت، مقدار **ACCESS_PASSWORD** (رمز ورود به سایت) را وارد کنید. رمز را هرگز داخل کد یا گیت‌هاب ننویسید.
4. بعد از چند دقیقه یک آدرس `.onrender.com` می‌گیرید.
5. بعداً: Settings ← Custom Domains ← دامنه‌ی خودتان.

## اجرا روی هر سرور (VPS)
```
docker build -t dashboard .
docker run -d -p 8000:8000 --restart always dashboard
```
پشتش Nginx/Caddy با SSL بگذارید.

## وضعیت
- [x] مرحله ۱: اسکلت، آپلود، شاخص‌های اصلی
- [x] مرحله ۱.۵: صفحه‌ی ورود با لوگو + محیط داشبورد (داده نمایشی)
- [ ] مرحله ۲: هدف‌گذاری
- [ ] مرحله ۳: شاخص‌های بیشتر با اکسل واقعی
- [ ] مرحله ۴: ورود کاربر و لایسنس
- [ ] مرحله ۵: چندمشتری‌ای، دیتابیس، دامنه

Design by Ali Nematian
