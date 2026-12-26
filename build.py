# -*- coding: utf-8 -*-
"""
ĐỀ TÀI 1 – PHÂN TÍCH DỮ LIỆU BÁN HÀNG VÀ ĐÁNH GIÁ HIỆU QUẢ KINH DOANH
build.py: đọc 3 file CSV -> merge (đúng logic Untitled14.ipynb) -> tính số liệu đối chiếu
          -> nhúng dữ liệu dạng cột vào template.html -> ghi ra index.html

Cách chạy:  python build.py
"""
import glob
import json
import os
import re
import sys

import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(BASE, "template.html")
OUTPUT = os.path.join(BASE, "index.html")

# Cho phép in tiếng Việt ra console Windows
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


# ---------------------------------------------------------------------------
# 1. Tìm và đọc file
# ---------------------------------------------------------------------------
def doc_csv(path, **kw):
    """Đọc CSV, nếu lỗi encoding thì thử lại với latin-1."""
    try:
        return pd.read_csv(path, **kw)
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="latin-1", **kw)


def tim_file():
    """Nhận diện 3 file theo cột: order_id + order_date -> orders;
    customer_name -> customers; product_name -> products.
    Ưu tiên thư mục data/, sau đó thư mục chứa build.py."""
    for folder in (os.path.join(BASE, "data"), BASE):
        found = {}
        for f in sorted(glob.glob(os.path.join(folder, "*.csv"))):
            cols = set(doc_csv(f, nrows=0).columns)
            if {"order_id", "order_date"} <= cols:
                found.setdefault("orders", f)
            elif "customer_name" in cols:
                found.setdefault("customers", f)
            elif "product_name" in cols:
                found.setdefault("products", f)
        if len(found) == 3:
            return found
    sys.exit("LỖI: không tìm thấy đủ 3 file CSV (orders / customers / products) "
             "trong data/ hoặc thư mục dự án.")


files = tim_file()
orders = doc_csv(files["orders"])
customers = doc_csv(files["customers"])
products = doc_csv(files["products"])

print("=" * 70)
print("B1. CẤU TRÚC DỮ LIỆU")
for ten, bang in (("orders", orders), ("customers", customers), ("products", products)):
    print(f"\n[{ten}] {os.path.relpath(files[ten], BASE)} – {len(bang):,} dòng, {bang.shape[1]} cột")
    for c, t in bang.dtypes.items():
        print(f"   {c:<15} {t}")

# Kiểm tra cột bắt buộc
BAT_BUOC = {
    "orders": ["order_id", "order_date", "customer_id", "product_id", "sales", "profit"],
    "customers": ["customer_id", "customer_name"],
    "products": ["product_id", "product_name", "category", "sub_category"],
}
thieu = {k: [c for c in v if c not in {"orders": orders, "customers": customers,
                                          "products": products}[k].columns]
         for k, v in BAT_BUOC.items()}
thieu = {k: v for k, v in thieu.items() if v}
if not any("region" in b.columns for b in (orders, customers, products)):
    thieu.setdefault("(bất kỳ bảng nào)", []).append("region")
if thieu:
    sys.exit(f"LỖI: thiếu cột bắt buộc: {thieu}")
print("\n=> Đủ các cột bắt buộc.")

# ---------------------------------------------------------------------------
# 2. Tiền xử lý & làm sạch dữ liệu (đúng logic Untitled14.ipynb)
# ---------------------------------------------------------------------------
def chuan_hoa_cot_chu(df_bang, cols_strip, cols_title=(), giu_nbsp=()):
    """Xóa khoảng trắng đầu/cuối (giữ \\xa0 bên trong nếu giu_nbsp) và chuẩn hóa Title Case."""
    for c in cols_strip:
        if c not in df_bang.columns:
            continue
        mask = df_bang[c].notna()
        goc = df_bang.loc[mask, c].astype(str)
        sach = goc.str.strip(" \t\r\n") if c in giu_nbsp else goc.str.strip()
        sach = sach.replace("", pd.NA)
        df_bang.loc[mask, c] = sach
    for c in cols_title:
        if c not in df_bang.columns:
            continue
        mask = df_bang[c].notna()
        df_bang.loc[mask, c] = df_bang.loc[mask, c].astype(str).str.title()


def tien_xu_ly(orders_in, customers_in, products_in):
    o = orders_in.copy()
    c = customers_in.copy()
    p = products_in.copy()

    # Bước 1: Chuẩn hóa chuỗi văn bản
    chuan_hoa_cot_chu(c, ["customer_id", "customer_name", "segment"], cols_title=["segment"])
    chuan_hoa_cot_chu(
        p, ["product_id", "category", "sub_category", "product_name"],
        cols_title=["category", "sub_category"], giu_nbsp=["product_name"],
    )
    chuan_hoa_cot_chu(
        o, ["order_id", "customer_id", "product_id", "region", "ship_mode", "country", "state", "city"],
        cols_title=["region", "ship_mode"],
    )

    # Bước 2: Chuẩn hóa kiểu số (orders)
    for col_so in ("sales", "profit", "discount", "quantity", "line_id", "postal_code"):
        if col_so not in o.columns:
            continue
        if o[col_so].dtype == "object" or str(o[col_so].dtype) in ("str", "string"):
            cleaned = o[col_so].astype("string").str.replace(r"[$,\s]", "", regex=True)
            o[col_so] = pd.to_numeric(cleaned, errors="coerce")
        else:
            o[col_so] = pd.to_numeric(o[col_so], errors="coerce")

    # Bước 3: Chuẩn hóa ngày tháng (đa định dạng -> datetime64)
    for col_ngay in ("order_date", "ship_date"):
        if col_ngay in o.columns:
            o[col_ngay] = pd.to_datetime(o[col_ngay], format="mixed", errors="coerce")

    # Bước 4: Điền khuyết region / ship_mode theo order_id rồi xóa dòng thiếu trường bắt buộc
    for col_fill in ("region", "ship_mode"):
        if col_fill in o.columns:
            o[col_fill] = o[col_fill].fillna(o.groupby("order_id")[col_fill].transform("first"))

    c = c.dropna(subset=[col for col in ("customer_id", "customer_name", "segment") if col in c.columns])
    p = p.dropna(subset=[col for col in ("product_id", "category", "sub_category", "product_name") if col in p.columns])
    cot_bb_orders = [col for col in (
        "line_id", "order_id", "order_date", "ship_date", "ship_mode",
        "customer_id", "product_id", "region", "sales", "quantity",
        "discount", "profit", "postal_code",
    ) if col in o.columns]
    o = o.dropna(subset=cot_bb_orders)

    # Bước 5: Xử lý trùng lặp & khóa chính
    c = c.drop_duplicates(subset=["customer_id"], keep="first")
    p = p.drop_duplicates(subset=["product_id"], keep="first")
    o = o.drop_duplicates(keep="first")
    cot_khong_line = [col for col in o.columns if col != "line_id"]
    o = o.drop_duplicates(subset=cot_khong_line, keep="first")

    # Bước 6: Lọc lỗi nghiệp vụ & toàn vẹn khóa ngoại
    o = o[o["sales"] > 0]
    if "quantity" in o.columns:
        o = o[o["quantity"] > 0]
    if "discount" in o.columns:
        o = o[(o["discount"] >= 0) & (o["discount"] <= 1)]
    if "ship_date" in o.columns:
        o = o[o["ship_date"] >= o["order_date"]]
    o = o[o["customer_id"].isin(c["customer_id"])]
    o = o[o["product_id"].isin(p["product_id"])]

    for col_int in ("line_id", "quantity", "postal_code"):
        if col_int in o.columns:
            o[col_int] = o[col_int].astype("int64")
    for col_flt in ("sales", "profit", "discount"):
        if col_flt in o.columns:
            o[col_flt] = o[col_flt].astype("float64")

    return o.reset_index(drop=True), c.reset_index(drop=True), p.reset_index(drop=True)


print("\n" + "=" * 70)
print("B2. TIỀN XỬ LÝ & LÀM SẠCH DỮ LIỆU")
truoc_so = (len(orders), len(customers), len(products))
orders, customers, products = tien_xu_ly(orders, customers, products)
print(f"  orders    : {truoc_so[0]:,} -> {len(orders):,} dòng (xóa {truoc_so[0] - len(orders)} dòng lỗi/trùng)")
print(f"  customers : {truoc_so[1]:,} -> {len(customers):,} dòng (xóa {truoc_so[1] - len(customers)} dòng lỗi/trùng)")
print(f"  products  : {truoc_so[2]:,} -> {len(products):,} dòng (xóa {truoc_so[2] - len(products)} dòng lỗi/trùng)")

# ---------------------------------------------------------------------------
# 2b. Tái hiện logic notebook (Ý 4 merge phải chạy trước Ý 1–3)
# ---------------------------------------------------------------------------
df = orders.merge(customers, on="customer_id", how="left")
df = df.merge(products, on="product_id", how="left")
assert len(df) == len(orders), "Merge làm thay đổi số dòng!"
# Nếu region có ở nhiều bảng, pandas đặt hậu tố _x/_y: lấy bản của bảng đầu tiên
if "region" not in df.columns:
    df["region"] = df[[c for c in df.columns if c.startswith("region_")][0]]
has_segment = "segment" in df.columns

# Thêm cột năm, tháng như notebook
df["nam"] = df["order_date"].dt.year
df["thang"] = df["order_date"].dt.to_period("M")

# Ý 1: theo danh mục, danh mục con, khu vực, năm
dt_danh_muc = df.groupby("category")[["sales", "profit"]].sum()
dt_danh_muc_con = df.groupby("sub_category")[["sales", "profit"]].sum()
dt_khu_vuc = df.groupby("region")[["sales", "profit"]].sum()
dt_nam = df.groupby("nam")[["sales", "profit"]].sum()
dt_nam["tang_truong_%"] = dt_nam["sales"].pct_change() * 100
# Ý 2: theo sản phẩm (gộp theo product_name)
dt_san_pham = df.groupby("product_name")[["sales", "profit"]].sum()
# Ý 3: theo tháng
dt_thang = df.groupby("thang")["sales"].sum()
dt_thang_trong_nam = df.groupby(df["order_date"].dt.month)["sales"].sum() / df["nam"].nunique()

tong_dt = df["sales"].sum()
tong_ln = df["profit"].sum()
so_don = df["order_id"].nunique()

# ---------------------------------------------------------------------------
# 3. Bảng đối chiếu: giá trị Notebook (chép từ output Untitled14.ipynb) và Pandas
#    kind: int | money | pct | text ; q: truy vấn để JS tự tính lại
# ---------------------------------------------------------------------------
checks = []


def add(label, kind, nb, pdv, q):
    if kind != "text":
        pdv = float(pdv)
    checks.append({"label": label, "kind": kind, "nb": nb, "pd": pdv, "q": q})


add("Số dòng orders", "int", 9993, len(orders), {"t": "rows_orders"})
add("Số dòng sau merge", "int", 9993, len(df), {"t": "rows_merge"})
add("Số đơn hàng", "int", 5009, so_don, {"t": "n_orders"})
add("Tổng doanh thu", "money", 2296919.49, tong_dt, {"t": "total_sales"})
add("Tổng lợi nhuận", "money", 286409.08, tong_ln, {"t": "total_profit"})
add("Biên lợi nhuận (%)", "pct", 12.47, tong_ln / tong_dt * 100, {"t": "margin"})
add("Giá trị TB mỗi đơn", "money", 458.56, tong_dt / so_don, {"t": "aov"})

for ten, s, p in (("Technology", 836154.03, 145454.95),
                  ("Furniture", 741718.42, 18463.33),
                  ("Office Supplies", 719047.03, 122490.80)):
    add(f"Danh mục {ten} – DT", "money", s, dt_danh_muc.loc[ten, "sales"], {"t": "cat_s", "k": ten})
    add(f"Danh mục {ten} – LN", "money", p, dt_danh_muc.loc[ten, "profit"], {"t": "cat_p", "k": ten})

for ten, s, p, sh in (("West", 725457.82, 108418.45, 31.58),
                      ("East", 678499.87, 91534.84, 29.54),
                      ("Central", 501239.89, 39706.36, 21.82),
                      ("South", 391721.91, 46749.43, 17.05)):
    add(f"Khu vực {ten} – DT", "money", s, dt_khu_vuc.loc[ten, "sales"], {"t": "reg_s", "k": ten})
    add(f"Khu vực {ten} – LN", "money", p, dt_khu_vuc.loc[ten, "profit"], {"t": "reg_p", "k": ten})
    add(f"Khu vực {ten} – tỷ trọng DT (%)", "pct", sh,
        dt_khu_vuc.loc[ten, "sales"] / tong_dt * 100, {"t": "reg_share", "k": ten})

for nam, s, g in ((2014, 483966.13, None), (2015, 470532.51, -2.78),
                  (2016, 609205.60, 29.47), (2017, 733215.26, 20.36)):
    add(f"Doanh thu năm {nam}", "money", s, dt_nam.loc[nam, "sales"], {"t": "year_s", "k": nam})
    if g is not None:
        add(f"Tăng trưởng năm {nam} (%)", "pct", g, dt_nam.loc[nam, "tang_truong_%"],
            {"t": "year_g", "k": nam})

add("Danh mục con DT cao nhất", "text", "Phones", dt_danh_muc_con["sales"].idxmax(), {"t": "sub_top_name"})
add("Danh mục con DT cao nhất – DT", "money", 330007.05, dt_danh_muc_con["sales"].max(), {"t": "sub_top_val"})
lo = dt_danh_muc_con[dt_danh_muc_con["profit"] < 0]
add("Số danh mục con bị lỗ", "int", 3, len(lo), {"t": "sub_loss_n"})
for ten, p in (("Tables", -17725.48), ("Bookcases", -3472.56), ("Supplies", -1189.10)):
    add(f"LN danh mục con {ten}", "money", p, dt_danh_muc_con.loc[ten, "profit"], {"t": "sub_p", "k": ten})

add("Tháng DT cao nhất", "text", "2017-11", str(dt_thang.idxmax()), {"t": "month_max_name"})
add("Tháng DT cao nhất – DT", "money", 118447.82, dt_thang.max(), {"t": "month_max_val"})
add("Tháng DT thấp nhất", "text", "2014-02", str(dt_thang.idxmin()), {"t": "month_min_name"})
add("Tháng DT thấp nhất – DT", "money", 4519.89, dt_thang.min(), {"t": "month_min_val"})

add("DT TB tháng trong năm – cao nhất", "text", "T11", f"T{dt_thang_trong_nam.idxmax()}", {"t": "moy_max_name"})
add("DT TB tháng trong năm – giá trị cao nhất", "money", 88115.27, dt_thang_trong_nam.max(), {"t": "moy_max_val"})
add("DT TB tháng trong năm – thấp nhất", "text", "T2", f"T{dt_thang_trong_nam.idxmin()}", {"t": "moy_min_name"})
add("DT TB tháng trong năm – giá trị thấp nhất", "money", 14937.81, dt_thang_trong_nam.min(), {"t": "moy_min_val"})

SP_TOP = "Canon imageCLASS 2200 Advanced Copier"
add("Sản phẩm DT cao nhất", "text", SP_TOP, dt_san_pham["sales"].idxmax(), {"t": "prod_s_name"})
add("Sản phẩm DT cao nhất – DT", "money", 61599.82, dt_san_pham["sales"].max(), {"t": "prod_s_val"})
add("Sản phẩm LN cao nhất", "text", SP_TOP, dt_san_pham["profit"].idxmax(), {"t": "prod_p_name"})
add("Sản phẩm LN cao nhất – LN", "money", 25199.93, dt_san_pham["profit"].max(), {"t": "prod_p_val"})

print("\n" + "=" * 70)
print("ĐỐI CHIẾU NOTEBOOK ↔ PANDAS")
sai = 0
for c in checks:
    if c["kind"] == "text":
        ok = c["nb"] == c["pd"]
    else:
        ok = abs(c["nb"] - c["pd"]) <= 0.01
    sai += not ok
    print(f"  {'OK ' if ok else 'SAI'} {c['label']:<42} NB={c['nb']!s:<40} PD={c['pd']}")
print(f"=> {len(checks) - sai}/{len(checks)} khớp")

# ---------------------------------------------------------------------------
# 3b. Code từng phần (nút "Code" bên cạnh mỗi thẻ): code + output lấy nguyên văn
#     từ Untitled14.ipynb
# ---------------------------------------------------------------------------
NOTEBOOK = os.path.join(BASE, "Untitled14.ipynb")
with open(NOTEBOOK, encoding="utf-8") as f:
    nb_cells = [c for c in json.load(f)["cells"] if c["cell_type"] == "code"]


def nb_output(cell):
    """Ghép toàn bộ output dạng chữ của một ô code."""
    parts = []
    for o in cell.get("outputs", []):
        if "text" in o:
            parts.append("".join(o["text"]))
        elif "text/plain" in o.get("data", {}):
            parts.append("".join(o["data"]["text/plain"]))
    return "".join(parts)


def tach_khoi(text):
    """Tách đoạn văn bản thành các khối, ngăn cách bởi dòng trống."""
    return [b.strip("\n") for b in re.split(r"\n[ \t]*\n", text.strip("\n")) if b.strip()]


Y_CUA_O = {}  # số thứ tự ô code -> "Ý n" (dựa vào tiêu đề markdown ngay trước ô)
with open(NOTEBOOK, encoding="utf-8") as f:
    _y, _k = None, 0
    for c in json.load(f)["cells"]:
        if c["cell_type"] == "markdown":
            m = re.search(r"Ý\s*(\d+)", "".join(c["source"]))
            _y = f"Ý {m.group(1)}" if m else _y
        else:
            _k += 1
            Y_CUA_O[_k] = _y


def nb(label, code_keys, out_keys=(), whole=False):
    """Lấy đoạn code (các khối chứa code_keys) và output (các khối chứa out_keys)
    từ ô code đầu tiên của notebook có chứa code_keys[0]."""
    for so, cell in enumerate(nb_cells, 1):
        src = "".join(cell["source"])
        if code_keys[0] not in src:
            continue
        code = src.strip("\n") if whole else "\n\n".join(
            b for b in tach_khoi(src) if any(k in b for k in code_keys))
        out_all = nb_output(cell)
        out = out_all.strip("\n") if whole else "\n\n".join(
            b for b in tach_khoi(out_all) if any(k in b for k in out_keys))
        y = Y_CUA_O.get(so)
        return {"src": "nb", "label": label, "code": code, "out": out,
                "meta": f"Untitled14.ipynb · ô code số {so}" + (f" ({y})" if y else ""),
                "outLabel": "Output trong notebook"}
    print(f"CẢNH BÁO: không tìm thấy đoạn code chứa {code_keys[0]!r} trong notebook")
    return None


# id thẻ trên trang -> (tiêu đề, nhãn Ý, các đoạn code)
CODE_PANELS = {
    "xu-huong": ("Xu hướng doanh thu theo tháng", "Ý 3",
                 [nb("Doanh thu theo tháng, tháng cao nhất/thấp nhất",
                     ["dt_thang = ", "Tháng doanh thu cao nhất"], ["tang_truong_%", "=> Tháng"])]),
    "khu-vuc": ("Tỷ trọng doanh thu theo khu vực", "Ý 1",
                [nb("Doanh thu, lợi nhuận theo khu vực", ["dt_khu_vuc ="], ["Theo khu vực:"])]),
    "tong-quan": ("Chỉ số tổng quan", "Ý 4",
                  [nb("Tổng doanh thu, lợi nhuận, số đơn", ["Tổng doanh thu"], ["Tổng doanh thu:"])]),
    "cardCat": ("Doanh thu & lợi nhuận theo danh mục", "Ý 1",
                [nb("Theo danh mục sản phẩm", ["dt_danh_muc ="], ["Theo danh mục:"])]),
    "cardYear": ("Doanh thu theo năm", "Ý 1",
                 [nb("Theo năm + % tăng trưởng", ["dt_nam ="], ["Theo năm:"])]),
    "cardSub": ("Doanh thu & lợi nhuận theo danh mục con", "Ý 1",
                [nb("Theo danh mục con", ["dt_danh_muc_con ="], ["Theo danh mục con:"])]),
    "cardMoy": ("Doanh thu trung bình theo tháng trong năm", "Ý 3",
                [nb("Doanh thu TB theo tháng trong năm", ["dt_thang_trong_nam ="],
                    ["Doanh thu trung bình theo tháng trong năm"])]),
    "cardTopS": ("Top 10 sản phẩm theo doanh thu", "Ý 2",
                 [nb("Top 10 doanh thu", ["dt_san_pham =", "top_doanh_thu =", "idxmax()"],
                     ["Top 10 doanh thu:", "=> Doanh thu cao nhất"])]),
    "cardTopP": ("Top 10 sản phẩm theo lợi nhuận", "Ý 2",
                 [nb("Top 10 lợi nhuận", ["dt_san_pham =", "top_loi_nhuan =", "idxmax()"],
                     ["Top 10 lợi nhuận:", "=> Doanh thu cao nhất"])]),
    "du-lieu": ("Nguồn dữ liệu & kết hợp", "Ý 4",
                [nb("Đọc dữ liệu thô", ["read_csv"], whole=True),
                 nb("Khảo sát lỗi dữ liệu thô", ["KHẢO SÁT DỮ LIỆU THÔ"], whole=True),
                 nb("Tiền xử lý & làm sạch dữ liệu", ["TIỀN XỬ LÝ & LÀM SẠCH DỮ LIỆU"], whole=True),
                 nb("Kết hợp dữ liệu bằng merge", ["orders.merge"], whole=True),
                 nb("Kiểm tra & chứng minh dữ liệu sạch", ["KIỂM TRA CHẤT LƯỢNG DỮ LIỆU"], whole=True)]),
}
code_payload = {k: {"title": t, "y": y, "parts": [p for p in parts if p]}
                for k, (t, y, parts) in CODE_PANELS.items()}
code_payload = {k: v for k, v in code_payload.items() if v["parts"]}
print(f"\nĐã chuẩn bị code cho {len(code_payload)} phần "
      f"({sum(len(v['parts']) for v in code_payload.values())} đoạn code)")

# ---------------------------------------------------------------------------
# 4. Nhúng dữ liệu dạng cột + bảng tra chuỗi lặp lại
# ---------------------------------------------------------------------------
def ma_hoa(series):
    """Trả về (bảng tra đã sắp xếp, danh sách mã); giá trị thiếu -> -1."""
    cats = sorted(series.dropna().unique().tolist())
    codes = pd.Categorical(series, categories=cats).codes.tolist()
    return cats, codes


lk, cols = {}, {}
for key, col in (("region", "region"), ("category", "category"), ("sub", "sub_category"),
                 ("product", "product_name"), ("customer", "customer_name"),
                 ("order", "order_id"), ("pid", "product_id"), ("cid", "customer_id")):
    lk[key], cols[key] = ma_hoa(df[col])
if has_segment:
    lk["segment"], cols["segment"] = ma_hoa(df["segment"])
cols["date"] = df["order_date"].dt.strftime("%Y-%m-%d").tolist()
cols["sales"] = df["sales"].tolist()
cols["profit"] = df["profit"].tolist()

payload = {
    "n": len(df),
    "cols": cols,
    "lk": lk,
    "meta": {
        "files": {k: os.path.basename(v) for k, v in files.items()},
        "rows": {"orders": len(orders), "customers": len(customers), "products": len(products)},
        "hasSegment": has_segment,
    },
    "checks": checks,
    "code": code_payload,
}

data_js = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

with open(TEMPLATE, encoding="utf-8") as f:
    html = f.read()
MARK = "/*__DATA__*/null"
if MARK not in html:
    sys.exit("LỖI: template.html không có chỗ đánh dấu /*__DATA__*/null")
html = html.replace(MARK, data_js, 1)

# ---------------------------------------------------------------------------
# 5. Nhúng Chart.js (vendor/chart.umd.min.js) vào index.html để chạy offline
# ---------------------------------------------------------------------------
CHART_TAG = '<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>'
CHART_FILE = os.path.join(BASE, "vendor", "chart.umd.min.js")
if CHART_TAG not in html:
    sys.exit("LỖI: template.html không có thẻ <script> Chart.js để thay thế")
if os.path.exists(CHART_FILE):
    with open(CHART_FILE, encoding="utf-8") as f:
        chart_js = f.read()
    # Tránh chuỗi "</script" trong mã làm đóng thẻ sớm
    chart_js = chart_js.replace("</script", "<\\/script")
    html = html.replace(CHART_TAG, "<script>/* Chart.js v4.4.1 (MIT) – nhúng sẵn */\n"
                        + chart_js + "\n</script>", 1)
    print(f"Đã nhúng Chart.js từ vendor/chart.umd.min.js ({len(chart_js) / 1024:,.0f} KB)")
else:
    print("CẢNH BÁO: không thấy vendor/chart.umd.min.js – index.html sẽ tải Chart.js qua CDN (cần Internet)")

# ---------------------------------------------------------------------------
# 6. Nhúng font Poppins (vendor/poppins.css + vendor/fonts/*.woff2, dạng base64)
# ---------------------------------------------------------------------------
FONT_TAGS = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
    '<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap" rel="stylesheet">'
)
FONT_CSS = os.path.join(BASE, "vendor", "poppins.css")
if FONT_TAGS not in html:
    sys.exit("LỖI: template.html không có các thẻ <link> Google Fonts để thay thế")
if os.path.exists(FONT_CSS):
    import base64

    with open(FONT_CSS, encoding="utf-8") as f:
        css = f.read()

    def data_uri(m):
        with open(os.path.join(BASE, "vendor", m.group(1)), "rb") as fb:
            return "url(data:font/woff2;base64," + base64.b64encode(fb.read()).decode("ascii") + ")"

    css, so_font = re.subn(r"url\(([^)]+\.woff2)\)", data_uri, css)
    html = html.replace(FONT_TAGS, "<style>\n" + css + "</style>", 1)
    print(f"Đã nhúng font Poppins ({so_font} file woff2, {len(css) / 1024:,.0f} KB)")
else:
    print("CẢNH BÁO: không thấy vendor/poppins.css – index.html sẽ tải font qua Google Fonts (cần Internet)")

with open(OUTPUT, "w", encoding="utf-8") as f:
    f.write(html)

print("\n" + "=" * 70)
print(f"Đã ghi {os.path.relpath(OUTPUT, BASE)} ({os.path.getsize(OUTPUT) / 1024:,.0f} KB, "
      f"{len(df):,} dòng dữ liệu nhúng)")
