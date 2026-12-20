"""ساخت اکسل نمونه برای تست: python tools/make_sample.py"""
import random
import pandas as pd
random.seed(1)
items = ["پرده مخمل", "پرده کتان", "ولوم", "رومیزی", "پارچه ساتن", "تور سفید", "کوسن"]
rows, inv = [], 1000
for m in range(1, 10):
    for _ in range(random.randint(15, 30)):
        inv += 1
        for it in random.sample(items, random.randint(1, 3)):
            q = random.randint(1, 12)
            rows.append([f"1405/{m:02d}/{random.randint(1,28):02d}", inv, it, q, q * random.randint(200, 900) * 1000])
df = pd.DataFrame(rows, columns=["تاریخ", "شماره فاکتور", "نام کالا", "تعداد", "مبلغ"])
with pd.ExcelWriter("sample.xlsx") as w:
    pd.DataFrame([["گزارش فروش اقلام"]]).to_excel(w, header=False, index=False, startrow=0)
    df.to_excel(w, index=False, startrow=2)
print("sample.xlsx ساخته شد")
