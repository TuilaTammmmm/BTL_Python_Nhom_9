"""
Các hàm kiểm tra tính hợp lệ của dữ liệu đầu vào (người phụ trách: Hồ Thế Tân).

Quy ước: mỗi hàm nhận vào giá trị thô (thường là chuỗi người dùng gõ),
trả về giá trị đã chuẩn hoá nếu hợp lệ, ngược lại ném ValueError kèm thông báo
tiếng Việt rõ ràng. Tầng model và tầng UI cùng dùng chung các hàm này nên quy
tắc kiểm tra chỉ được viết ở một nơi duy nhất.
"""

import re
from datetime import date, datetime

DATE_FORMAT = "%Y-%m-%d"

# Giới hạn trên hợp lý cho kho thuốc: chặn số khổng lồ gây tràn số khi tính toán / lưu trữ
MAX_QUANTITY = 1_000_000_000          # 1 tỷ đơn vị
MAX_PRICE = 1_000_000_000_000         # 1.000 tỷ VNĐ


def validate_non_empty(value, field_name: str = "Giá trị") -> str:
    """Chuỗi không được rỗng (sau khi bỏ khoảng trắng hai đầu)."""
    text = "" if value is None else str(value).strip()
    if not text:
        raise ValueError(f"{field_name} không được để trống!")
    return text


def validate_date(date_str) -> str:
    """Kiểm tra ngày đúng định dạng YYYY-MM-DD và là ngày có thật."""
    text = "" if date_str is None else str(date_str).strip()
    try:
        parsed = datetime.strptime(text, DATE_FORMAT).date()
    except ValueError:
        raise ValueError(
            f"Ngày '{text}' không hợp lệ! Vui lòng nhập đúng định dạng YYYY-MM-DD (ví dụ 2027-01-31)."
        ) from None
    # strptime chấp nhận '2026-1-5'; chuẩn hoá lại để dữ liệu lưu trữ luôn đồng nhất
    return parsed.strftime(DATE_FORMAT)


def parse_date(date_str: str) -> date:
    """Chuyển chuỗi YYYY-MM-DD (đã hợp lệ) thành đối tượng date."""
    return datetime.strptime(date_str, DATE_FORMAT).date()


def _to_int(value, field_name: str) -> int:
    if isinstance(value, bool):  # bool là lớp con của int, cần loại trừ
        raise ValueError(f"{field_name} phải là số nguyên!")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not value.is_integer():
            raise ValueError(f"{field_name} phải là số nguyên, không được có phần thập phân!")
        return int(value)
    text = "" if value is None else str(value).strip()
    # Chỉ nhận chữ số ASCII 0-9 (loại các ký tự như '²' hay chữ số Ả Rập mà int() xử lý khác nhau)
    if not re.fullmatch(r"[+-]?[0-9]+", text):
        raise ValueError(f"{field_name} phải là số nguyên!")
    return int(text)


def _check_max(number, limit, field_name: str):
    if number > limit:
        raise ValueError(f"{field_name} quá lớn (tối đa {limit:,})!")
    return number


def validate_positive_int(value, field_name: str = "Số lượng") -> int:
    """Số nguyên dương > 0."""
    number = _to_int(value, field_name)
    if number <= 0:
        raise ValueError(f"{field_name} phải lớn hơn 0!")
    return _check_max(number, MAX_QUANTITY, field_name)


def validate_non_negative_int(value, field_name: str = "Số lượng") -> int:
    """Số nguyên >= 0 (dùng cho tồn kho: được phép bằng 0 sau khi xuất hết)."""
    number = _to_int(value, field_name)
    if number < 0:
        raise ValueError(f"{field_name} không được là số âm!")
    return _check_max(number, MAX_QUANTITY, field_name)


def validate_positive_float(value, field_name: str = "Đơn giá") -> float:
    """Số thực > 0. Chấp nhận cả dấu phân cách hàng nghìn như '25,000' hoặc '25_000'."""
    if isinstance(value, bool):
        raise ValueError(f"{field_name} phải là số!")
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        text = "" if value is None else str(value).strip().replace(",", "").replace("_", "")
        try:
            number = float(text)
        except (ValueError, OverflowError):
            raise ValueError(f"{field_name} phải là số!") from None
    if number != number or number in (float("inf"), float("-inf")):  # NaN / vô cực
        raise ValueError(f"{field_name} không hợp lệ!")
    if number <= 0:
        raise ValueError(f"{field_name} phải lớn hơn 0!")
    return _check_max(number, MAX_PRICE, field_name)


def validate_phone(value) -> str:
    """Số điện thoại Việt Nam: 9-11 chữ số, có thể bắt đầu bằng '+84'. Cho phép bỏ trống."""
    text = "" if value is None else re.sub(r"[\s.\-]", "", str(value))
    if not text:
        return ""
    if not re.fullmatch(r"(\+84|0)\d{8,10}", text):
        raise ValueError(f"Số điện thoại '{value}' không hợp lệ! (ví dụ: 0912345678)")
    return text


def validate_yes_no(value) -> bool:
    """Câu trả lời xác nhận Y/N. Trả về True nếu đồng ý."""
    text = "" if value is None else str(value).strip().lower()
    if text in ("y", "yes", "c", "co", "có"):
        return True
    if text in ("n", "no", "k", "khong", "không"):
        return False
    raise ValueError("Vui lòng nhập Y (đồng ý) hoặc N (không đồng ý)!")
