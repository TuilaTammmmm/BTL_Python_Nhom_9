"""
Giao diện hiển thị trên Console (người phụ trách: Hồ Thế Tân).

Lớp ConsoleView chỉ lo việc HIỂN THỊ (bảng căn cột, màu sắc, phân trang);
không chứa nghiệp vụ và không đọc input. Việc điều hướng menu nằm ở ui/menu_handler.py.
"""

import math
import os
import re
import sys
import unicodedata

from models.medicine import NEAR_EXPIRY_DAYS
from services.statistic_service import (
    DEFAULT_LOW_STOCK,
    RISK_EXPIRED,
    RISK_LOW_STOCK,
    RISK_NEAR_EXPIRY,
    RISK_NORMAL,
    RISK_OUT_OF_STOCK,
    StatisticService,
)

ANSI_PATTERN = re.compile(r"\x1b\[[0-9;]*m")


class Color:
    enabled = False
    RESET = "\x1b[0m"
    BOLD = "\x1b[1m"
    RED = "\x1b[91m"
    GREEN = "\x1b[92m"
    YELLOW = "\x1b[93m"
    BLUE = "\x1b[94m"
    MAGENTA = "\x1b[95m"
    CYAN = "\x1b[96m"
    GRAY = "\x1b[90m"

    @classmethod
    def init(cls):
        if os.environ.get("NO_COLOR") or not hasattr(sys.stdout, "isatty") or not sys.stdout.isatty():
            cls.enabled = False
            return
        if os.name == "nt":
            os.system("")
        cls.enabled = True

    @classmethod
    def paint(cls, text, *codes) -> str:
        if not cls.enabled or not codes:
            return str(text)
        return "".join(codes) + str(text) + cls.RESET


RISK_COLORS = {
    RISK_EXPIRED: (Color.RED, Color.BOLD),
    RISK_NEAR_EXPIRY: (Color.YELLOW,),
    RISK_OUT_OF_STOCK: (Color.MAGENTA,),
    RISK_LOW_STOCK: (Color.CYAN,),
    RISK_NORMAL: (Color.GREEN,),
}


# Nhãn rút gọn dùng trong bảng để bảng vừa màn hình 120 cột
RISK_SHORT = {
    RISK_EXPIRED: "HẾT HẠN",
    RISK_NEAR_EXPIRY: "CẬN DATE",
    RISK_OUT_OF_STOCK: "HẾT HÀNG",
    RISK_LOW_STOCK: "TỒN THẤP",
    RISK_NORMAL: "ỔN ĐỊNH",
}


def display_width(text: str) -> int:
    width = 0
    for ch in ANSI_PATTERN.sub("", str(text)):
        if unicodedata.combining(ch):
            continue
        width += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
    return width


def truncate(text: str, width: int) -> str:
    text = str(text)
    if display_width(text) <= width:
        return text
    result = ""
    for ch in text:
        if display_width(result + ch) > width - 1:
            break
        result += ch
    return result + "…"


def pad(text: str, width: int, align: str = "<") -> str:
    gap = max(0, width - display_width(text))
    if align == ">":
        return " " * gap + text
    if align == "^":
        return " " * (gap // 2) + text + " " * (gap - gap // 2)
    return text + " " * gap


class ConsoleView:


    PAGE_SIZE = 10
    MENU_ITEMS = (
        ("1", "Thêm mới dược phẩm"),
        ("2", "Cập nhật thông tin dược phẩm"),
        ("3", "Xóa dược phẩm (có xác nhận Y/N)"),
        ("4", "Hiển thị danh sách dược phẩm"),
        ("5", "Sắp xếp dược phẩm (Hạn dùng / Tồn kho / Giá...)"),
        ("6", "Tìm kiếm & lọc dược phẩm (Mã / Tên / Số lô / Trạng thái)"),
        ("7", "Nhập kho theo lô"),
        ("8", "Xuất kho an toàn (Chặn xuất thuốc hết hạn)"),
        ("9", "Thống kê, cảnh báo hạn dùng & Giá trị kho"),
        ("10", "Xuất báo cáo kiểm kê ra file (.txt / .csv)"),
        ("11", "Quản lý nhà cung cấp"),
        ("12", "Lịch sử giao dịch nhập / xuất"),
        ("0", "Lưu dữ liệu & Thoát chương trình"),
    )

    # ---------------- Thông báo ----------------

    @staticmethod
    def title(text: str):
        line = "=" * 64
        print("\n" + Color.paint(line, Color.BLUE))
        print(Color.paint(pad(text, 64, "^"), Color.BOLD, Color.BLUE))
        print(Color.paint(line, Color.BLUE))

    @staticmethod
    def success(message: str):
        print(Color.paint(f"[OK] {message}", Color.GREEN))

    @staticmethod
    def error(message: str):
        print(Color.paint(f"[LỖI] {message}", Color.RED))

    @staticmethod
    def warning(message: str):
        print(Color.paint(f"[!] {message}", Color.YELLOW))

    @staticmethod
    def info(message: str):
        print(Color.paint(message, Color.GRAY))

    @staticmethod
    def show_menu():
        ConsoleView.title("HỆ THỐNG QUẢN LÝ KHO DƯỢC PHẨM - NHÓM 09")
        for key, label in ConsoleView.MENU_ITEMS:
            print(f"  {Color.paint(key.rjust(2), Color.CYAN, Color.BOLD)}. {label}")
        print(Color.paint("=" * 64, Color.BLUE))

    # ---------------- Bảng ----------------

    @staticmethod
    def render_table(headers: list, rows: list, aligns: list = None, max_widths: list = None) -> str:
        aligns = aligns or ["<"] * len(headers)
        max_widths = max_widths or [None] * len(headers)
        cells = [[str(c) for c in row] for row in rows]
        for row in cells:
            for i, limit in enumerate(max_widths):
                if limit and ANSI_PATTERN.search(row[i]) is None:
                    row[i] = truncate(row[i], limit)
        widths = [display_width(h) for h in headers]
        for row in cells:
            widths = [max(w, display_width(c)) for w, c in zip(widths, row)]

        border = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
        head = "|" + "|".join(" " + pad(Color.paint(h, Color.BOLD), w, "^") + " "
                              for h, w in zip(headers, widths)) + "|"
        lines = [border, head, border.replace("-", "=")]
        for row in cells:
            lines.append("|" + "|".join(" " + pad(c, w, a) + " " for c, w, a in zip(row, widths, aligns)) + "|")
        lines.append(border)
        return "\n".join(lines)

    @staticmethod
    def risk_text(medicine, short: bool = False, days: int = NEAR_EXPIRY_DAYS,
                  threshold: int = DEFAULT_LOW_STOCK) -> str:
        level = StatisticService.classify_risk(medicine, days, threshold)
        text = RISK_SHORT.get(level, level) if short else level
        return Color.paint(text, *RISK_COLORS.get(level, ()))

    @staticmethod
    def total_pages(count: int, page_size: int = None) -> int:
        return max(1, math.ceil(count / (page_size or ConsoleView.PAGE_SIZE)))

    @staticmethod
    def display_medicines(medicines: list, page: int = 1, page_size: int = None, title: str = "",
                          days: int = NEAR_EXPIRY_DAYS, threshold: int = DEFAULT_LOW_STOCK):
        if title:
            print("\n" + Color.paint(title, Color.BOLD))
        if not medicines:
            ConsoleView.warning("Danh sách rỗng! Không có dược phẩm nào để hiển thị.")
            return
        page_size = page_size or ConsoleView.PAGE_SIZE
        pages = ConsoleView.total_pages(len(medicines), page_size)
        page = min(max(1, page), pages)
        start = (page - 1) * page_size
        rows = []
        for index, m in enumerate(medicines[start:start + page_size], start=start + 1):
            rows.append([index, m.medicine_id, m.medicine_name, m.get_type_label(), m.batch_number,
                         m.expiry_date, m.days_until_expiry(), f"{m.quantity:,}", f"{m.unit_price:,.0f}",
                         f"{m.calculate_stock_value():,.0f}", ConsoleView.risk_text(m, True, days, threshold)])
        print(ConsoleView.render_table(
            ["STT", "Mã", "Tên thuốc", "Loại", "Số lô", "HSD", "Ngày", "Tồn", "Đơn giá", "Giá trị", "Trạng thái"],
            rows, [">", "<", "<", "<", "<", "<", ">", ">", ">", ">", "<"],
            [None, 10, 24, None, 12, None, None, None, None, None, None]))
        ConsoleView.info("Cột 'Ngày' = số ngày còn lại đến hạn sử dụng (âm = đã quá hạn).")
        print(Color.paint(f"Trang {page}/{pages} - Tổng cộng {len(medicines)} dược phẩm", Color.GRAY))

    @staticmethod
    def display_medicine_detail(medicine):
        print("\n" + Color.paint("Thông tin dược phẩm:", Color.BOLD))
        print("  " + medicine.display_info())      
        print(f"  Giá trị tồn kho: {medicine.calculate_stock_value():,.0f} VNĐ | "
              f"Nhà cung cấp: {medicine.supplier_id or 'N/A'} | Mức rủi ro: {ConsoleView.risk_text(medicine)}")

    @staticmethod
    def display_suppliers(suppliers: list):
        if not suppliers:
            ConsoleView.warning("Chưa có nhà cung cấp nào.")
            return
        rows = [[s.supplier_id, s.supplier_name, s.phone or "-", s.address or "-"] for s in suppliers]
        print(ConsoleView.render_table(["Mã NCC", "Tên nhà cung cấp", "Điện thoại", "Địa chỉ"], rows,
                                       max_widths=[None, 32, None, 40]))

    @staticmethod
    def display_transactions(transactions: list, limit: int = 30):
        if not transactions:
            ConsoleView.warning("Chưa có giao dịch nào.")
            return
        rows = []
        for t in transactions[:limit]:
            label = Color.paint(t.type_label(), Color.GREEN if t.transaction_type == "IMPORT" else Color.YELLOW)
            rows.append([t.transaction_id, t.transaction_date, label, t.medicine_id, t.batch_number or "-",
                         f"{t.quantity:,}", f"{t.total_amount:,.0f}", t.supplier_id or "-", t.note or ""])
        print(ConsoleView.render_table(
            ["Mã GD", "Thời điểm", "Loại", "Mã thuốc", "Số lô", "SL", "Thành tiền", "NCC", "Ghi chú"],
            rows, ["<", "<", "<", "<", "<", ">", ">", "<", "<"],
            [None, None, None, None, 14, None, None, None, 36]))
        if len(transactions) > limit:
            ConsoleView.info(f"(Đang hiển thị {limit}/{len(transactions)} giao dịch mới nhất)")

    @staticmethod
    def display_statistics(stats: dict, risk_summary: dict):
        rows = [
            ["Thuốc kê đơn (ETC)", stats["Prescription"]["count"], f"{stats['Prescription']['quantity']:,}",
             f"{stats['Prescription']['value']:,.0f}"],
            ["Thuốc không kê đơn (OTC)", stats["OTC"]["count"], f"{stats['OTC']['quantity']:,}",
             f"{stats['OTC']['value']:,.0f}"],
            [Color.paint("TỔNG CỘNG", Color.BOLD), stats["total_count"], f"{stats['total_quantity']:,}",
             Color.paint(f"{stats['total_value']:,.0f}", Color.BOLD)],
        ]
        print("\n" + Color.paint("1) Giá trị tồn kho theo nhóm thuốc (VNĐ)", Color.BOLD))
        print(ConsoleView.render_table(["Nhóm", "Số lô", "Số lượng", "Giá trị"], rows, ["<", ">", ">", ">"]))
        if stats["expired_value"]:
            ConsoleView.warning(f"Giá trị đang nằm trong thuốc HẾT HẠN: {stats['expired_value']:,.0f} VNĐ")

        print("\n" + Color.paint("2) Phân loại mức độ rủi ro", Color.BOLD))
        risk_rows = [[Color.paint(level, *RISK_COLORS.get(level, ())), count] for level, count in risk_summary.items()]
        print(ConsoleView.render_table(["Mức rủi ro", "Số lô"], risk_rows, ["<", ">"]))
