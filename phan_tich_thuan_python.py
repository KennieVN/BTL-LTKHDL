# =============================================================================
# ĐỀ TÀI 1: PHÂN TÍCH DỮ LIỆU BÁN HÀNG VÀ ĐÁNH GIÁ HIỆU QUẢ KINH DOANH
# Phiên bản THUẦN PYTHON (0 import - không dùng pandas, numpy, csv, re, datetime)
# Thực hiện đầy đủ: Đọc CSV -> Tiền xử lý -> Merge -> Ý 1 -> Ý 2 -> Ý 3 -> Ý 4
# =============================================================================

# === PHẦN A1: ĐỌC CSV & CHUẨN HÓA KIỂU DỮ LIỆU ===


def tach_dong_csv(dong):
    """Tách 1 dòng CSV theo chuẩn RFC-4180 (hỗ trợ dấu ngoặc kép và '')."""
    cot = []
    hien_tai = []
    trong_ngoac = False
    i = 0
    n = len(dong)
    while i < n:
        ch = dong[i]
        if trong_ngoac:
            if ch == '"':
                if i + 1 < n and dong[i + 1] == '"':
                    hien_tai.append('"')
                    i += 1
                else:
                    trong_ngoac = False
            else:
                hien_tai.append(ch)
        else:
            if ch == '"':
                trong_ngoac = True
            elif ch == ",":
                cot.append("".join(hien_tai))
                hien_tai = []
            elif ch in ("\r", "\n"):
                break
            else:
                hien_tai.append(ch)
        i += 1
    cot.append("".join(hien_tai))
    return cot


def doc_csv(duong_dan):
    """Đọc file CSV (ưu tiên UTF-8, dự phòng latin-1) thành list[dict]."""
    try:
        with open(duong_dan, "r", encoding="utf-8") as f:
            noi_dung = f.read()
    except UnicodeDecodeError:
        with open(duong_dan, "r", encoding="latin-1") as f:
            noi_dung = f.read()

    cac_dong = [d for d in noi_dung.splitlines() if d != ""]
    if not cac_dong:
        return []

    tieu_de = tach_dong_csv(cac_dong[0])
    # Bỏ ký tự BOM nếu có ở đầu tên cột đầu tiên
    if tieu_de and tieu_de[0].startswith("\ufeff"):
        tieu_de[0] = tieu_de[0][1:]

    bang = []
    for d in cac_dong[1:]:
        gia_tri = tach_dong_csv(d)
        dong_dict = {}
        for idx, ten_cot in enumerate(tieu_de):
            val = gia_tri[idx] if idx < len(gia_tri) else ""
            # Chuỗi rỗng được xem là thiếu (None, tương đương NaN)
            dong_dict[ten_cot] = None if val == "" else val
        bang.append(dong_dict)
    return bang


def ep_so_thuc(gia_tri):
    """Chuyển chuỗi số (có thể chứa $, dấu phẩy hàng nghìn, khoảng trắng) sang float."""
    if gia_tri is None:
        return None
    if isinstance(gia_tri, (int, float)):
        return float(gia_tri)
    s = str(gia_tri)
    sach = []
    for ch in s:
        if ch not in ("$", ",", " ", "\t", "\r", "\n"):
            sach.append(ch)
    chuoi_so = "".join(sach)
    if chuoi_so == "":
        return None
    try:
        return float(chuoi_so)
    except ValueError:
        return None


def ep_so_nguyen(gia_tri):
    """Chuyển giá trị sang int nếu là số nguyên hợp lệ, ngược lại trả None."""
    so = ep_so_thuc(gia_tri)
    if so is None:
        return None
    so_int = int(so)
    if so != so_int:
        return None
    return so_int


def la_nam_nhuan(nam):
    """Kiểm tra năm nhuận theo lịch Gregory."""
    return (nam % 4 == 0 and nam % 100 != 0) or (nam % 400 == 0)


def so_ngay_trong_thang(nam, thang):
    """Trả về số ngày hợp lệ của tháng trong năm."""
    if thang in (1, 3, 5, 7, 8, 10, 12):
        return 31
    if thang in (4, 6, 9, 11):
        return 30
    if thang == 2:
        return 29 if la_nam_nhuan(nam) else 28
    return 0


BANG_THANG = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4,
    "may": 5, "jun": 6, "jul": 7, "aug": 8,
    "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


def parse_ngay(chuoi):
    """Chuyển chuỗi ngày đa định dạng -> tuple (nam, thang, ngay) hoặc None.

    Hỗ trợ:
      - YYYY-MM-DD (vd: 2016-11-08)
      - YYYY/MM/DD (vd: 2015/10/04)
      - Mon DD, YYYY (vd: Sep 29, 2017)
    """
    if chuoi is None:
        return None
    if isinstance(chuoi, tuple) and len(chuoi) == 3:
        return chuoi
    s = str(chuoi).strip()
    if s == "":
        return None

    nam = thang = ngay = None
    try:
        if "-" in s:
            phan = s.split("-")
            if len(phan) == 3 and len(phan[0]) == 4:
                nam, thang, ngay = int(phan[0]), int(phan[1]), int(phan[2])
        elif "/" in s:
            phan = s.split("/")
            if len(phan) == 3 and len(phan[0]) == 4:
                nam, thang, ngay = int(phan[0]), int(phan[1]), int(phan[2])
        elif "," in s:
            # Dạng "Sep 29, 2017"
            trai, phai = s.split(",", 1)
            phan_trai = trai.strip().split()
            if len(phan_trai) == 2:
                ten_thang = phan_trai[0].lower()[:3]
                if ten_thang in BANG_THANG:
                    thang = BANG_THANG[ten_thang]
                    ngay = int(phan_trai[1])
                    nam = int(phai.strip())
    except ValueError:
        return None

    if nam is None or thang is None or ngay is None:
        return None
    if thang < 1 or thang > 12:
        return None
    if ngay < 1 or ngay > so_ngay_trong_thang(nam, thang):
        return None
    return (nam, thang, ngay)


# === PHẦN A2: TIỀN XỬ LÝ & LÀM SẠCH DỮ LIỆU ===


def sao_chep_bang(bang):
    """Tạo bản sao nông của từng dòng để không làm biến đổi dữ liệu thô."""
    return [dict(dong) for dong in bang]


def chuan_hoa_cot_chu(bang, cols_strip, cols_title=(), giu_nbsp=()):
    """Xóa khoảng trắng thừa đầu/cuối và chuẩn hóa Title Case cho cột phân loại."""
    so_sua_cach = 0
    so_sua_hoa = 0
    for dong in bang:
        for c in cols_strip:
            val = dong.get(c)
            if val is None:
                continue
            goc = str(val)
            # Với product_name chỉ xóa khoảng trắng ASCII để giữ nguyên ký tự \xa0
            sach = goc.strip(" \t\r\n") if c in giu_nbsp else goc.strip()
            if sach != goc:
                so_sua_cach += 1
            dong[c] = None if sach == "" else sach
        for c in cols_title:
            val = dong.get(c)
            if val is None:
                continue
            goc = str(val)
            sach = goc.title()
            if sach != goc:
                so_sua_hoa += 1
            dong[c] = sach
    return so_sua_cach, so_sua_hoa


def chuan_hoa_kieu_so(orders, ds_cot_so):
    """Chuyển các cột số sang float (giá trị lỗi trở thành None)."""
    so_sales_fmt = 0
    for dong in orders:
        for col in ds_cot_so:
            goc = dong.get(col)
            if col == "sales" and goc is not None:
                try:
                    float(goc)
                except (ValueError, TypeError):
                    so_sales_fmt += 1
            dong[col] = ep_so_thuc(goc)
    return so_sales_fmt


def chuan_hoa_ngay_thang(orders, ds_cot_ngay):
    """Chuyển các cột ngày sang tuple (nam, thang, ngay), lỗi -> None."""
    thong_ke_loi = {}
    for col in ds_cot_ngay:
        loi_moi = 0
        for dong in orders:
            goc = dong.get(col)
            kq = parse_ngay(goc)
            if goc is not None and kq is None:
                loi_moi += 1
            dong[col] = kq
        thong_ke_loi[col] = loi_moi
    return thong_ke_loi


def dien_khuyet_theo_nhom(bang, cot_nhom, cot_can_dien):
    """Điền giá trị thiếu (None) bằng giá trị hợp lệ đầu tiên cùng nhóm (transform first)."""
    gia_tri_dau = {}
    for dong in bang:
        khoa = dong.get(cot_nhom)
        val = dong.get(cot_can_dien)
        if khoa is not None and khoa not in gia_tri_dau and val is not None:
            gia_tri_dau[khoa] = val

    tong_thieu = 0
    da_khoi_phuc = 0
    for dong in bang:
        if dong.get(cot_can_dien) is None:
            tong_thieu += 1
            khoa = dong.get(cot_nhom)
            if khoa in gia_tri_dau:
                dong[cot_can_dien] = gia_tri_dau[khoa]
                da_khoi_phuc += 1
    return da_khoi_phuc, tong_thieu


def xoa_dong_thieu(bang, cot_bat_buoc):
    """Loại bỏ các dòng có ít nhất 1 cột bắt buộc bị thiếu (None)."""
    kq = []
    for dong in bang:
        hop_le = True
        for c in cot_bat_buoc:
            if dong.get(c) is None:
                hop_le = False
                break
        if hop_le:
            kq.append(dong)
    return kq


def xoa_trung_lap(bang, cot_khoa=None):
    """Loại bỏ dòng trùng lặp, giữ dòng xuất hiện đầu tiên (keep='first')."""
    if not bang:
        return []
    if cot_khoa is None:
        cot_khoa = list(bang[0].keys())
    da_thay = set()
    kq = []
    for dong in bang:
        khoa = tuple(dong.get(c) for c in cot_khoa)
        if khoa not in da_thay:
            da_thay.add(khoa)
            kq.append(dong)
    return kq


def loc_nghiep_vu_va_khoa_ngoai(orders, customers, products):
    """Lọc các bản ghi sai miền nghiệp vụ và kiểm tra toàn vẹn khóa ngoại."""
    tap_cid = {d["customer_id"] for d in customers}
    tap_pid = {d["product_id"] for d in products}

    n0 = len(orders)
    orders = [d for d in orders if d["sales"] > 0]
    n1 = len(orders)
    orders = [d for d in orders if d["quantity"] > 0]
    n2 = len(orders)
    orders = [d for d in orders if 0 <= d["discount"] <= 1]
    n3 = len(orders)
    orders = [d for d in orders if d["ship_date"] >= d["order_date"]]
    n4 = len(orders)
    orders = [d for d in orders if d["customer_id"] in tap_cid]
    n5 = len(orders)
    orders = [d for d in orders if d["product_id"] in tap_pid]
    n6 = len(orders)

    # Ép lại kiểu số nguyên cho các cột nguyên
    for d in orders:
        d["line_id"] = int(d["line_id"])
        d["quantity"] = int(d["quantity"])
        d["postal_code"] = int(d["postal_code"])
        d["sales"] = float(d["sales"])
        d["profit"] = float(d["profit"])
        d["discount"] = float(d["discount"])

    thong_ke = {
        "sales<=0": n0 - n1,
        "quantity<=0": n1 - n2,
        "discount": n2 - n3,
        "ship<order": n3 - n4,
        "cus_mo_coi": n4 - n5,
        "prod_mo_coi": n5 - n6,
    }
    return orders, thong_ke


# === PHẦN A3: MERGE & CÁC HÀM PHÂN TÍCH (THAY THẾ PANDAS) ===


def merge_left(bang_trai, bang_phai, khoa):
    """Kết hợp 2 bảng kiểu LEFT JOIN bằng bảng băm (độ phức tạp O(N + M))."""
    chi_muc = {}
    cot_phai = []
    if bang_phai:
        cot_phai = [c for c in bang_phai[0].keys() if c != khoa]
    for dong in bang_phai:
        k = dong.get(khoa)
        if k not in chi_muc:
            chi_muc[k] = dong

    ket_qua = []
    for dong_trai in bang_trai:
        moi = dict(dong_trai)
        dong_khop = chi_muc.get(dong_trai.get(khoa))
        for c in cot_phai:
            moi[c] = dong_khop.get(c) if dong_khop is not None else None
        ket_qua.append(moi)
    return ket_qua


def groupby_sum(bang, cot_nhom, ds_cot_tinh):
    """Gom nhóm theo cot_nhom và tính tổng các cột trong ds_cot_tinh."""
    nhom = {}
    for dong in bang:
        k = dong.get(cot_nhom)
        if k not in nhom:
            nhom[k] = {c: 0.0 for c in ds_cot_tinh}
        for c in ds_cot_tinh:
            val = dong.get(c)
            if val is not None:
                nhom[k][c] += float(val)

    ket_qua = []
    for k, tong_dict in nhom.items():
        hang = {cot_nhom: k}
        for c in ds_cot_tinh:
            hang[c] = tong_dict[c]
        ket_qua.append(hang)
    return ket_qua


def sap_xep_bang(bang, cot_sap_xep, giam_dan=True):
    """Sắp xếp list[dict] theo một cột (tương đương DataFrame.sort_values)."""
    return sorted(
        bang,
        key=lambda d: (d.get(cot_sap_xep) is None, d.get(cot_sap_xep)),
        reverse=giam_dan,
    )


def tinh_ty_trong_phan_tram(bang, cot_gia_tri, tong, cot_moi):
    """Thêm cột tỷ trọng phần trăm (%) so với tổng."""
    kq = []
    for d in bang:
        moi = dict(d)
        moi[cot_moi] = (d[cot_gia_tri] / tong) * 100.0 if tong != 0 else 0.0
        kq.append(moi)
    return kq


def tinh_tang_truong_phan_tram(bang, cot_gia_tri, cot_moi):
    """Thêm cột tăng trưởng % so với dòng liền trước (tương đương pct_change()*100)."""
    kq = []
    truoc = None
    for d in bang:
        moi = dict(d)
        hien_tai = d[cot_gia_tri]
        if truoc is None or truoc == 0:
            moi[cot_moi] = None
        else:
            moi[cot_moi] = ((hien_tai - truoc) / truoc) * 100.0
        truoc = hien_tai
        kq.append(moi)
    return kq


def lay_top_n(bang, n=10):
    """Lấy n dòng đầu tiên (tương đương DataFrame.head(n))."""
    return bang[:n]


def tim_idxmax(bang, cot_khoa, cot_gia_tri):
    """Tìm khóa của dòng có giá trị lớn nhất ở cot_gia_tri."""
    if not bang:
        return None
    dong_max = bang[0]
    for d in bang[1:]:
        if d[cot_gia_tri] > dong_max[cot_gia_tri]:
            dong_max = d
    return dong_max[cot_khoa]


def tim_idxmin(bang, cot_khoa, cot_gia_tri):
    """Tìm khóa của dòng có giá trị nhỏ nhất ở cot_gia_tri."""
    if not bang:
        return None
    dong_min = bang[0]
    for d in bang[1:]:
        if d[cot_gia_tri] < dong_min[cot_gia_tri]:
            dong_min = d
    return dong_min[cot_khoa]


def dem_gia_tri_duy_nhat(bang, cot):
    """Đếm số giá trị phân biệt không rỗng của 1 cột (tương đương nunique())."""
    return len({d.get(cot) for d in bang if d.get(cot) is not None})


def tinh_tong_cot(bang, cot):
    """Tính tổng toàn bộ giá trị không rỗng của 1 cột (tương đương Series.sum())."""
    tong = 0.0
    for d in bang:
        val = d.get(cot)
        if val is not None:
            tong += float(val)
    return tong


def dinh_dang_gia_tri(val, la_so=False):
    """Định dạng số có dấu phẩy hàng nghìn và 2 chữ số thập phân."""
    if val is None:
        return "NaN"
    if la_so:
        return f"{val:,.2f}"
    return str(val)


def in_bang(tieu_de, bang, ds_cot, cot_so=()):
    """In bảng căn chỉnh gọn gàng ra màn hình console."""
    print(f"\n{tieu_de}")
    dong_hien_thi = []
    for d in bang:
        hang = [dinh_dang_gia_tri(d.get(c), c in cot_so) for c in ds_cot]
        dong_hien_thi.append(hang)

    do_rong = [len(c) for c in ds_cot]
    for hang in dong_hien_thi:
        for i, chuoi in enumerate(hang):
            if len(chuoi) > do_rong[i]:
                do_rong[i] = len(chuoi)

    def ghep_hang(hang):
        phan = []
        for i, chuoi in enumerate(hang):
            if ds_cot[i] in cot_so:
                phan.append(chuoi.rjust(do_rong[i]))
            else:
                phan.append(chuoi.ljust(do_rong[i]))
        return "  ".join(phan)

    print(ghep_hang(ds_cot))
    for hang in dong_hien_thi:
        print(ghep_hang(hang))


# === PHẦN B: ĐỌC DỮ LIỆU, TIỀN XỬ LÝ & MERGE ===


def chay_toan_bo_phan_tich(thu_muc="."):
    """Thực thi trọn vẹn pipeline thuần Python và trả về toàn bộ kết quả."""
    tien_to = "" if thu_muc in ("", ".") else thu_muc.rstrip("\\/") + "/"

    # 1. Đọc 3 file CSV thô
    orders_raw = doc_csv(tien_to + "orders.csv")
    customers_raw = doc_csv(tien_to + "customers.csv")
    products_raw = doc_csv(tien_to + "products.csv")

    orders = sao_chep_bang(orders_raw)
    customers = sao_chep_bang(customers_raw)
    products = sao_chep_bang(products_raw)

    print("===== KÍCH THƯỚC DỮ LIỆU THÔ =====")
    print(f"   - orders_raw    : {len(orders_raw):,} dòng")
    print(f"   - customers_raw : {len(customers_raw):,} dòng")
    print(f"   - products_raw  : {len(products_raw):,} dòng")

    # 2. Bước 1: Chuẩn hóa chuỗi văn bản
    c_ws, c_tt = chuan_hoa_cot_chu(
        customers, ["customer_id", "customer_name", "segment"], cols_title=["segment"]
    )
    p_ws, p_tt = chuan_hoa_cot_chu(
        products,
        ["product_id", "category", "sub_category", "product_name"],
        cols_title=["category", "sub_category"],
        giu_nbsp=["product_name"],
    )
    o_ws, o_tt = chuan_hoa_cot_chu(
        orders,
        ["order_id", "customer_id", "product_id", "region", "ship_mode", "country", "state", "city"],
        cols_title=["region", "ship_mode"],
    )

    # 3. Bước 2: Chuẩn hóa kiểu số
    so_sales_fmt = chuan_hoa_kieu_so(
        orders, ["sales", "profit", "discount", "quantity", "line_id", "postal_code"]
    )

    # 4. Bước 3: Chuẩn hóa ngày tháng
    loi_ngay = chuan_hoa_ngay_thang(orders, ["order_date", "ship_date"])

    # 5. Bước 4: Điền khuyết region / ship_mode và xóa dòng thiếu bắt buộc
    fill_region = dien_khuyet_theo_nhom(orders, "order_id", "region")
    fill_ship = dien_khuyet_theo_nhom(orders, "order_id", "ship_mode")

    truoc_c, truoc_p, truoc_o = len(customers), len(products), len(orders)
    customers = xoa_dong_thieu(customers, ["customer_id", "customer_name", "segment"])
    products = xoa_dong_thieu(products, ["product_id", "category", "sub_category", "product_name"])
    orders = xoa_dong_thieu(
        orders,
        [
            "line_id", "order_id", "order_date", "ship_date", "ship_mode",
            "customer_id", "product_id", "region", "sales", "quantity",
            "discount", "profit", "postal_code",
        ],
    )
    xoa_na_c = truoc_c - len(customers)
    xoa_na_p = truoc_p - len(products)
    xoa_na_o = truoc_o - len(orders)

    # 6. Bước 5: Xóa trùng lặp khóa chính & dòng đơn hàng
    truoc_c, truoc_p, truoc_o = len(customers), len(products), len(orders)
    customers = xoa_trung_lap(customers, ["customer_id"])
    products = xoa_trung_lap(products, ["product_id"])
    orders = xoa_trung_lap(orders)
    o_sau_dup_all = len(orders)
    cot_khong_line = [c for c in orders[0].keys() if c != "line_id"]
    orders = xoa_trung_lap(orders, cot_khong_line)
    dup_c = truoc_c - len(customers)
    dup_p = truoc_p - len(products)
    dup_o_all = truoc_o - o_sau_dup_all
    dup_o_noid = o_sau_dup_all - len(orders)

    # 7. Bước 6: Lọc lỗi nghiệp vụ & toàn vẹn khóa ngoại
    orders, tk_loi = loc_nghiep_vu_va_khoa_ngoai(orders, customers, products)

    # 8. Merge 3 bảng và thêm cột nam, thang, thang_so
    df = merge_left(orders, customers, "customer_id")
    df = merge_left(df, products, "product_id")
    for dong in df:
        y, m, _ = dong["order_date"]
        dong["nam"] = y
        dong["thang"] = f"{y:04d}-{m:02d}"
        dong["thang_so"] = m

    print("\n===== TỔNG KẾT TIỀN XỬ LÝ & MERGE =====")
    print(f"   - Strip khoảng trắng : customers={c_ws}, products={p_ws}, orders={o_ws}")
    print(f"   - Chuẩn hóa TitleCase: customers={c_tt}, products={p_tt}, orders={o_tt}")
    print(f"   - Chuẩn hóa sales($) : {so_sales_fmt} | Lỗi ngày: {loi_ngay}")
    print(f"   - Điền khuyết region : {fill_region[0]}/{fill_region[1]} | ship_mode: {fill_ship[0]}/{fill_ship[1]}")
    print(f"   - Xóa thiếu bắt buộc : customers={xoa_na_c}, products={xoa_na_p}, orders={xoa_na_o}")
    print(f"   - Xóa trùng lặp      : customers={dup_c}, products={dup_p}, orders_all={dup_o_all}, orders_noid={dup_o_noid}")
    print(f"   - Lọc lỗi nghiệp vụ  : {tk_loi}")
    print(f"   - orders    : {len(orders_raw):,} -> {len(orders):,} dòng")
    print(f"   - customers : {len(customers_raw):,} -> {len(customers):,} dòng")
    print(f"   - products  : {len(products_raw):,} -> {len(products):,} dòng")
    print(f"   - df (merge): {len(df):,} dòng")

    # === PHẦN Ý 1: PHÂN TÍCH DOANH THU THEO SẢN PHẨM, KHU VỰC, THỜI GIAN ===
    tong_doanh_thu = tinh_tong_cot(df, "sales")

    dt_danh_muc = sap_xep_bang(
        groupby_sum(df, "category", ["sales", "profit"]), "sales", giam_dan=True
    )
    dt_danh_muc_con = sap_xep_bang(
        groupby_sum(df, "sub_category", ["sales", "profit"]), "sales", giam_dan=True
    )
    dt_khu_vuc = tinh_ty_trong_phan_tram(
        sap_xep_bang(groupby_sum(df, "region", ["sales", "profit"]), "sales", giam_dan=True),
        "sales",
        tong_doanh_thu,
        "% doanh thu",
    )
    dt_nam = tinh_tang_truong_phan_tram(
        sap_xep_bang(groupby_sum(df, "nam", ["sales", "profit"]), "nam", giam_dan=False),
        "sales",
        "tang_truong_%",
    )

    print("\n===== Ý 1. DOANH THU THEO SẢN PHẨM, KHU VỰC, THỜI GIAN =====")
    in_bang("Theo danh mục:", dt_danh_muc, ["category", "sales", "profit"], ("sales", "profit"))
    in_bang("Theo danh mục con:", dt_danh_muc_con, ["sub_category", "sales", "profit"], ("sales", "profit"))
    in_bang("Theo khu vực:", dt_khu_vuc, ["region", "sales", "profit", "% doanh thu"], ("sales", "profit", "% doanh thu"))
    in_bang("Theo năm:", dt_nam, ["nam", "sales", "profit", "tang_truong_%"], ("sales", "profit", "tang_truong_%"))

    # === PHẦN Ý 2: SẢN PHẨM CÓ DOANH THU VÀ LỢI NHUẬN CAO NHẤT ===
    dt_san_pham = groupby_sum(df, "product_name", ["sales", "profit"])
    top_doanh_thu = lay_top_n(sap_xep_bang(dt_san_pham, "sales", giam_dan=True), 10)
    top_loi_nhuan = lay_top_n(sap_xep_bang(dt_san_pham, "profit", giam_dan=True), 10)
    sp_max_dt = tim_idxmax(dt_san_pham, "product_name", "sales")
    sp_max_ln = tim_idxmax(dt_san_pham, "product_name", "profit")

    print("\n===== Ý 2. SẢN PHẨM DOANH THU & LỢI NHUẬN CAO NHẤT =====")
    in_bang("Top 10 doanh thu:", top_doanh_thu, ["product_name", "sales", "profit"], ("sales", "profit"))
    in_bang("Top 10 lợi nhuận:", top_loi_nhuan, ["product_name", "sales", "profit"], ("sales", "profit"))
    print("\n=> Doanh thu cao nhất:", sp_max_dt)
    print("=> Lợi nhuận cao nhất:", sp_max_ln)

    # === PHẦN Ý 3: XU HƯỚNG DOANH THU THEO THÁNG ===
    dt_thang = tinh_tang_truong_phan_tram(
        sap_xep_bang(groupby_sum(df, "thang", ["sales"]), "thang", giam_dan=False),
        "sales",
        "tang_truong_%",
    )
    thang_cao_nhat = tim_idxmax(dt_thang, "thang", "sales")
    thang_thap_nhat = tim_idxmin(dt_thang, "thang", "sales")

    so_nam = dem_gia_tri_duy_nhat(df, "nam")
    tong_theo_thang = sap_xep_bang(
        groupby_sum(df, "thang_so", ["sales"]), "thang_so", giam_dan=False
    )
    dt_thang_trong_nam = [
        {"thang_so": d["thang_so"], "sales_tb": d["sales"] / so_nam}
        for d in tong_theo_thang
    ]

    print("\n===== Ý 3. XU HƯỚNG DOANH THU THEO THÁNG =====")
    in_bang("Doanh thu 48 tháng:", dt_thang, ["thang", "sales", "tang_truong_%"], ("sales", "tang_truong_%"))
    print("\n=> Tháng doanh thu cao nhất:", thang_cao_nhat)
    print("=> Tháng doanh thu thấp nhất:", thang_thap_nhat)
    in_bang("Doanh thu TB theo tháng trong năm:", dt_thang_trong_nam, ["thang_so", "sales_tb"], ("sales_tb",))

    # === PHẦN Ý 4: KẾT HỢP DỮ LIỆU BẰNG MERGE ===
    tong_loi_nhuan = tinh_tong_cot(df, "profit")
    so_don_hang = dem_gia_tri_duy_nhat(df, "order_id")
    mau_5_dong = lay_top_n(df, 5)

    print("\n===== Ý 4. KẾT HỢP DỮ LIỆU =====")
    print("Số dòng orders   :", len(orders))
    print("Số dòng sau merge:", len(df))
    in_bang(
        "5 dòng đầu sau merge:",
        mau_5_dong,
        ["order_id", "customer_name", "region", "category", "sales", "profit"],
        ("sales", "profit"),
    )
    print("\nTổng doanh thu:", round(tong_doanh_thu, 2))
    print("Tổng lợi nhuận:", round(tong_loi_nhuan, 2))
    print("Số đơn hàng   :", so_don_hang)

    return {
        "stats": {
            "orders_raw": len(orders_raw),
            "customers_raw": len(customers_raw),
            "products_raw": len(products_raw),
            "orders_clean": len(orders),
            "customers_clean": len(customers),
            "products_clean": len(products),
            "df_merged": len(df),
            "strip": (c_ws, p_ws, o_ws),
            "title": (c_tt, p_tt, o_tt),
            "sales_fmt": so_sales_fmt,
            "loi_ngay": loi_ngay,
            "fill_region": fill_region,
            "fill_ship": fill_ship,
            "xoa_na": (xoa_na_c, xoa_na_p, xoa_na_o),
            "dup": (dup_c, dup_p, dup_o_all, dup_o_noid),
            "tk_loi": tk_loi,
        },
        "y1": {
            "cat": dt_danh_muc,
            "sub": dt_danh_muc_con,
            "reg": dt_khu_vuc,
            "yr": dt_nam,
        },
        "y2": {
            "top_sales": top_doanh_thu,
            "top_profit": top_loi_nhuan,
            "max_sales": sp_max_dt,
            "max_profit": sp_max_ln,
        },
        "y3": {
            "monthly": dt_thang,
            "peak": thang_cao_nhat,
            "trough": thang_thap_nhat,
            "avg": dt_thang_trong_nam,
        },
        "y4": {
            "orders_n": len(orders),
            "merged_n": len(df),
            "head": mau_5_dong,
            "tot_sales": tong_doanh_thu,
            "tot_profit": tong_loi_nhuan,
            "num_orders": so_don_hang,
        },
    }


if __name__ == "__main__":
    chay_toan_bo_phan_tich(".")
