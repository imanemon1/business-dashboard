"""منطق تحلیل داده — کاملاً سمت سرور. فایل روی دیسک ذخیره نمی‌شود، فقط در حافظه پردازش می‌شود."""
import io
import re
import pandas as pd

# نام‌های محتمل ستون‌ها در خروجی نرم‌افزارهای حسابداری مختلف (بعداً بر اساس اکسل واقعی کامل می‌شود)
ALIASES = {
    "item": ["نام کالا", "کالا", "شرح کالا", "نام محصول", "محصول", "شرح", "item", "product"],
    "qty": ["تعداد", "مقدار", "تعداد فروش", "qty", "quantity"],
    "amount": ["مبلغ", "مبلغ کل", "جمع", "جمع کل", "مبلغ فروش", "قیمت کل", "amount", "total"],
    "invoice": ["شماره فاکتور", "شماره سفارش", "فاکتور", "شماره سند", "invoice", "order"],
    "date": ["تاریخ", "تاریخ فاکتور", "تاریخ فروش", "date"],
    "customer": ["مشتری", "نام مشتری", "customer"],
}
REQUIRED = ["item", "qty", "amount"]


class AnalyzeError(Exception):
    pass


def _norm(s) -> str:
    s = str(s).strip().replace("ي", "ی").replace("ك", "ک").replace("\u200c", " ")
    return re.sub(r"\s+", " ", s).lower()


def _match(col: str):
    n = _norm(col)
    for key, names in ALIASES.items():
        if n in [_norm(x) for x in names]:
            return key
    return None


def _find_header(raw: pd.DataFrame) -> int:
    best, best_hits = 0, 0
    for i in range(min(20, len(raw))):
        hits = len({_match(v) for v in raw.iloc[i].tolist() if _match(v)})
        if hits > best_hits:
            best, best_hits = i, hits
    if best_hits < 2:
        raise AnalyzeError("سطر عنوان ستون‌ها پیدا نشد. مطمئن شوید ستون‌هایی مثل «نام کالا»، «تعداد»، «مبلغ» در فایل هست.")
    return best


def load(file_bytes: bytes, filename: str) -> pd.DataFrame:
    try:
        if filename.lower().endswith(".csv"):
            raw = pd.read_csv(io.BytesIO(file_bytes), header=None, dtype=object)
        else:
            raw = pd.read_excel(io.BytesIO(file_bytes), header=None, dtype=object)
    except Exception:
        raise AnalyzeError("فایل خوانده نشد. فقط اکسل (xlsx) یا csv معتبر قبول است.")
    h = _find_header(raw)
    df = raw.iloc[h + 1:].copy()
    df.columns = [_match(c) or f"_x{i}" for i, c in enumerate(raw.iloc[h].tolist())]
    df = df.loc[:, ~df.columns.duplicated()]
    missing = [k for k in REQUIRED if k not in df.columns]
    if missing:
        names = {"item": "نام کالا", "qty": "تعداد", "amount": "مبلغ"}
        raise AnalyzeError("ستون‌های ضروری پیدا نشد: " + "، ".join(names[m] for m in missing))
    df["qty"] = pd.to_numeric(df["qty"].astype(str).str.replace(",", ""), errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"].astype(str).str.replace(",", ""), errors="coerce")
    df = df.dropna(subset=["item", "qty", "amount"])
    if df.empty:
        raise AnalyzeError("هیچ ردیف فروش معتبری در فایل نبود.")
    return df


def _month_key(v):
    if pd.isna(v):
        return None
    if hasattr(v, "strftime"):
        return v.strftime("%Y-%m")
    m = re.match(r"^\s*(\d{4})[/\-.](\d{1,2})", str(v).translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")))
    return f"{m.group(1)}/{int(m.group(2)):02d}" if m else None


def compute(df: pd.DataFrame, target: float | None = None) -> dict:
    total_amount = float(df["amount"].sum())
    total_qty = float(df["qty"].sum())
    has_inv = "invoice" in df.columns and df["invoice"].notna().any()
    orders = int(df["invoice"].nunique()) if has_inv else int(len(df))

    g = df.groupby("item").agg(amount=("amount", "sum"), qty=("qty", "sum"), lines=("amount", "size"))
    if has_inv:
        g["orders"] = df.groupby("item")["invoice"].nunique()
    else:
        g["orders"] = g["lines"]
    g = g.drop(columns="lines").sort_values("amount", ascending=False)
    g["share"] = g["amount"] / total_amount * 100 if total_amount else 0
    g["cum_share"] = g["share"].cumsum()
    items = [
        {"item": str(k), "amount": float(r.amount), "qty": float(r.qty), "orders": int(r.orders),
         "share": round(float(r.share), 1), "cum_share": round(float(r.cum_share), 1)}
        for k, r in g.iterrows()
    ]

    monthly = []
    if "date" in df.columns:
        mk = df["date"].map(_month_key)
        m = df.assign(_m=mk).dropna(subset=["_m"]).groupby("_m")["amount"].sum().sort_index()
        monthly = [{"month": k, "amount": float(v)} for k, v in m.items()]

    progress = None
    if target and target > 0:
        progress = {"target": target, "achieved": total_amount,
                    "percent": round(total_amount / target * 100, 1),
                    "remaining": max(target - total_amount, 0)}

    return {
        "kpi": {"total_amount": total_amount, "total_qty": total_qty, "orders": orders,
                "avg_order": total_amount / orders if orders else 0, "items_count": len(items)},
        "progress": progress,
        "items": items,
        "monthly": monthly,
    }


def demo_df() -> pd.DataFrame:
    """داده‌ی نمایشی برای طراحی/نمایش محصول بدون اکسل واقعی."""
    import random
    rnd = random.Random(7)
    items = {"پرده مخمل": 800, "پرده کتان": 600, "ولوم": 450, "رومیزی": 300,
             "پارچه ساتن": 700, "تور سفید": 250, "کوسن": 150, "ریل و آویز": 120}
    rows, inv = [], 1000
    for m in range(1, 10):
        for _ in range(rnd.randint(18, 32)):
            inv += 1
            for it in rnd.sample(list(items), rnd.randint(1, 3)):
                q = rnd.randint(1, 12)
                rows.append([f"1405/{m:02d}/{rnd.randint(1,28):02d}", inv, it, q,
                             q * int(items[it] * rnd.uniform(0.85, 1.2)) * 1000])
    return pd.DataFrame(rows, columns=["date", "invoice", "item", "qty", "amount"])
