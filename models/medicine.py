"""
Tầng thực thể Dược phẩm (người phụ trách: Đào Duy Tâm).

Thể hiện đủ 4 tính chất của lập trình hướng đối tượng:
- Trừu tượng (Abstraction): lớp Medicine kế thừa abc.ABC, khai báo @abstractmethod.
- Kế thừa (Inheritance): PrescriptionMedicine và OTCMedicine kế thừa Medicine.
- Đóng gói (Encapsulation): thuộc tính protected (_x), truy cập qua @property/setter có kiểm tra.
- Đa hình (Polymorphism): mỗi lớp con ghi đè get_medicine_type(), display_info(),
  requires_prescription(), to_dict()... và được gọi qua cùng một giao diện Medicine.
"""

from abc import ABC, abstractmethod
from datetime import date

from utils.validators import (
    parse_date,
    validate_date,
    validate_non_empty,
    validate_non_negative_int,
    validate_positive_float,
)

# Số ngày mặc định để coi là "cận date" (sắp hết hạn)
NEAR_EXPIRY_DAYS = 30

# Trạng thái hạn dùng
STATUS_EXPIRED = "EXPIRED"
STATUS_NEAR_EXPIRY = "NEAR_EXPIRY"
STATUS_VALID = "VALID"


class Medicine(ABC):
    """
    Lớp trừu tượng (Abstract Base Class) đại diện cho Dược phẩm tổng quát.
    Mỗi đối tượng Medicine tương ứng với MỘT lô thuốc trong kho (mã thuốc + số lô + hạn dùng).
    """

    def __init__(self, medicine_id: str, medicine_name: str, batch_number: str, expiry_date: str,
                 quantity: int, unit_price: float, supplier_id: str = ""):
        # Mã thuốc là khoá định danh, chỉ gán một lần khi khởi tạo (không có setter)
        self._medicine_id = validate_non_empty(medicine_id, "Mã thuốc").upper()

        # Gọi qua setter để kiểm tra hợp lệ dữ liệu ngay khi khởi tạo
        self.medicine_name = medicine_name
        self.batch_number = batch_number
        self.expiry_date = expiry_date
        self.quantity = quantity
        self.unit_price = unit_price
        self.supplier_id = supplier_id

    # --- TÍNH ĐÓNG GÓI: PROPERTY GETTER & SETTER CÓ KIỂM TRA DỮ LIỆU ---

    @property
    def medicine_id(self) -> str:
        """Getter: mã định danh duy nhất của thuốc (chỉ đọc)."""
        return self._medicine_id

    @property
    def medicine_name(self) -> str:
        return self._medicine_name

    @medicine_name.setter
    def medicine_name(self, value: str):
        """Tên thuốc không được để trống."""
        self._medicine_name = validate_non_empty(value, "Tên thuốc")

    @property
    def batch_number(self) -> str:
        return self._batch_number

    @batch_number.setter
    def batch_number(self, value: str):
        """Số lô không được để trống, lưu dạng chữ in hoa để tìm kiếm thống nhất."""
        self._batch_number = validate_non_empty(value, "Số lô").upper()

    @property
    def expiry_date(self) -> str:
        """Hạn sử dụng dạng chuỗi YYYY-MM-DD."""
        return self._expiry_date

    @expiry_date.setter
    def expiry_date(self, value: str):
        self._expiry_date = validate_date(value)

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, value):
        """Tồn kho là số nguyên >= 0 (được phép bằng 0 khi đã xuất hết)."""
        self._quantity = validate_non_negative_int(value, "Số lượng tồn kho")

    @property
    def unit_price(self) -> float:
        return self._unit_price

    @unit_price.setter
    def unit_price(self, value):
        """Đơn giá phải lớn hơn 0."""
        self._unit_price = validate_positive_float(value, "Đơn giá")

    @property
    def supplier_id(self) -> str:
        """Mã nhà cung cấp của lô thuốc (có thể để trống)."""
        return self._supplier_id

    @supplier_id.setter
    def supplier_id(self, value: str):
        self._supplier_id = "" if value is None else str(value).strip().upper()

    # --- NGHIỆP VỤ HẠN DÙNG ---

    def days_until_expiry(self, today: date = None) -> int:
        """
        Số ngày còn lại đến khi hết hạn.
        Dương: còn hạn; 0: hết hạn vào cuối ngày hôm nay; âm: đã quá hạn bấy nhiêu ngày.
        Tham số today cho phép kiểm thử với ngày cố định.
        """
        today = today or date.today()
        return (parse_date(self._expiry_date) - today).days

    def is_expired(self, today: date = None) -> bool:
        """Thuốc hết hạn khi ngày hết hạn < ngày hiện tại (vẫn dùng được trong chính ngày hết hạn)."""
        return self.days_until_expiry(today) < 0

    def is_near_expiry(self, days: int = NEAR_EXPIRY_DAYS, today: date = None) -> bool:
        """Còn hạn nhưng chỉ còn <= days ngày."""
        remaining = self.days_until_expiry(today)
        return 0 <= remaining <= days

    def get_status(self, days: int = NEAR_EXPIRY_DAYS, today: date = None) -> str:
        """Trả về một trong STATUS_EXPIRED / STATUS_NEAR_EXPIRY / STATUS_VALID."""
        if self.is_expired(today):
            return STATUS_EXPIRED
        if self.is_near_expiry(days, today):
            return STATUS_NEAR_EXPIRY
        return STATUS_VALID

    def update_quantity(self, amount: int) -> int:
        """
        Cộng (amount > 0, nhập kho) hoặc trừ (amount < 0, xuất kho) số lượng tồn.
        Ném ValueError nếu kết quả bị âm. Trả về số tồn mới.
        """
        new_quantity = self._quantity + int(amount)
        if new_quantity < 0:
            raise ValueError(
                f"Không đủ tồn kho: hiện có {self._quantity}, cần trừ {abs(int(amount))}."
            )
        self.quantity = new_quantity        # qua setter: kiểm tra cả giới hạn tối đa
        return new_quantity

    def calculate_stock_value(self) -> float:
        """Giá trị tồn kho = số lượng tồn x đơn giá."""
        return self._quantity * self._unit_price

    def _status_text(self) -> str:
        days_left = self.days_until_expiry()
        if days_left < 0:
            return f"ĐÃ HẾT HẠN ({-days_left} ngày)"
        if days_left <= NEAR_EXPIRY_DAYS:
            return f"CẬN DATE (còn {days_left} ngày)"
        return f"Còn {days_left} ngày"

    def __str__(self) -> str:
        return (f"[{self._medicine_id}] {self._medicine_name} | Lô: {self._batch_number} | "
                f"HSD: {self._expiry_date} | Tồn: {self._quantity} | Giá: {self._unit_price:,.0f}đ")

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._medicine_id!r}, {self._medicine_name!r})"

    # --- TÍNH ĐA HÌNH: CÁC PHƯƠNG THỨC TRỪU TƯỢNG BẮT BUỘC LỚP CON GHI ĐÈ ---

    @abstractmethod
    def get_medicine_type(self) -> str:
        """Mã loại thuốc dùng khi lưu trữ: 'Prescription' hoặc 'OTC'."""

    @abstractmethod
    def get_type_label(self) -> str:
        """Tên loại thuốc hiển thị cho người dùng."""

    @abstractmethod
    def requires_prescription(self) -> bool:
        """Có bắt buộc đơn thuốc khi xuất kho hay không."""

    @abstractmethod
    def get_extra_info(self) -> str:
        """Thông tin đặc thù của từng loại thuốc (một dòng)."""

    def display_info(self) -> str:
        """
        Hiển thị đầy đủ thông tin thuốc.
        Khung chung viết ở lớp cha, phần khác nhau do lớp con cung cấp qua
        get_type_label() và get_extra_info() (mẫu Template Method).
        """
        return f"[{self.get_type_label()}] {self} | {self.get_extra_info()} | Trạng thái: {self._status_text()}"

    def to_dict(self) -> dict:
        """Chuyển phần thông tin chung thành dict; lớp con bổ sung trường riêng."""
        return {
            "type": self.get_medicine_type(),
            "medicine_id": self._medicine_id,
            "medicine_name": self._medicine_name,
            "batch_number": self._batch_number,
            "expiry_date": self._expiry_date,
            "quantity": self._quantity,
            "unit_price": self._unit_price,
            "supplier_id": self._supplier_id,
        }

    @staticmethod
    def from_dict(data: dict) -> "Medicine":
        """
        Factory method: tạo đúng lớp con từ dict đọc ra file JSON dựa vào trường 'type'.
        Ném ValueError nếu loại thuốc không hợp lệ.
        """
        medicine_type = str(data.get("type", "")).strip()
        cls = MEDICINE_TYPES.get(medicine_type)
        if cls is None:
            raise ValueError(f"Loại thuốc '{medicine_type}' không hợp lệ (chỉ nhận Prescription/OTC).")
        return cls._from_dict(data)

    @classmethod
    @abstractmethod
    def _from_dict(cls, data: dict) -> "Medicine":
        """Mỗi lớp con tự biết cách khởi tạo từ dict của mình."""

    def clone(self) -> "Medicine":
        """Tạo bản sao độc lập (dùng để thử cập nhật trước khi áp dụng thật)."""
        return Medicine.from_dict(self.to_dict())


class PrescriptionMedicine(Medicine):
    """
    Thuốc kê đơn (ETC). Đặc thù: chỉ được xuất khi có đơn thuốc của bác sĩ;
    lưu thêm thông tin giấy phép / chuyên khoa bác sĩ được phép kê đơn.
    """

    def __init__(self, medicine_id: str, medicine_name: str, batch_number: str, expiry_date: str,
                 quantity: int, unit_price: float, doctor_license: str = "", supplier_id: str = ""):
        super().__init__(medicine_id, medicine_name, batch_number, expiry_date, quantity, unit_price, supplier_id)
        self.doctor_license = doctor_license

    @property
    def doctor_license(self) -> str:
        """Giấy phép / chuyên khoa bác sĩ được kê đơn thuốc này."""
        return self._doctor_license

    @doctor_license.setter
    def doctor_license(self, value: str):
        self._doctor_license = "" if value is None else str(value).strip()

    def get_medicine_type(self) -> str:
        return "Prescription"

    def get_type_label(self) -> str:
        return "KÊ ĐƠN"

    def requires_prescription(self) -> bool:
        return True

    def get_extra_info(self) -> str:
        return f"GP bác sĩ: {self._doctor_license or 'Chưa chỉ định'}"

    def to_dict(self) -> dict:
        data = super().to_dict()
        data["doctor_license"] = self._doctor_license
        return data

    @classmethod
    def _from_dict(cls, data: dict) -> "PrescriptionMedicine":
        return cls(data.get("medicine_id"), data.get("medicine_name"), data.get("batch_number"),
                   data.get("expiry_date"), data.get("quantity"), data.get("unit_price"),
                   doctor_license=data.get("doctor_license", ""), supplier_id=data.get("supplier_id", ""))


class OTCMedicine(Medicine):
    """
    Thuốc không kê đơn (OTC). Đặc thù: bán tự do, kèm hướng dẫn sử dụng và nhóm đối tượng dùng.
    """

    def __init__(self, medicine_id: str, medicine_name: str, batch_number: str, expiry_date: str,
                 quantity: int, unit_price: float, usage_note: str = "", target_group: str = "",
                 supplier_id: str = ""):
        super().__init__(medicine_id, medicine_name, batch_number, expiry_date, quantity, unit_price, supplier_id)
        self.usage_note = usage_note
        self.target_group = target_group

    @property
    def usage_note(self) -> str:
        """Hướng dẫn / chỉ định sử dụng."""
        return self._usage_note

    @usage_note.setter
    def usage_note(self, value: str):
        self._usage_note = "" if value is None else str(value).strip()

    @property
    def target_group(self) -> str:
        """Nhóm đối tượng sử dụng (người lớn, trẻ em...)."""
        return self._target_group

    @target_group.setter
    def target_group(self, value: str):
        self._target_group = "" if value is None else str(value).strip()

    def get_medicine_type(self) -> str:
        return "OTC"

    def get_type_label(self) -> str:
        return "OTC"

    def requires_prescription(self) -> bool:
        return False

    def get_extra_info(self) -> str:
        note = self._usage_note or "Đọc kỹ hướng dẫn trước khi dùng"
        group = self._target_group or "Mọi đối tượng"
        return f"Chỉ định: {note} | Đối tượng: {group}"

    def to_dict(self) -> dict:
        data = super().to_dict()
        data["usage_note"] = self._usage_note
        data["target_group"] = self._target_group
        return data

    @classmethod
    def _from_dict(cls, data: dict) -> "OTCMedicine":
        return cls(data.get("medicine_id"), data.get("medicine_name"), data.get("batch_number"),
                   data.get("expiry_date"), data.get("quantity"), data.get("unit_price"),
                   usage_note=data.get("usage_note", ""), target_group=data.get("target_group", ""),
                   supplier_id=data.get("supplier_id", ""))


# Bảng tra cứu loại thuốc -> lớp tương ứng (dùng cho factory Medicine.from_dict)
MEDICINE_TYPES = {
    "Prescription": PrescriptionMedicine,
    "OTC": OTCMedicine,
}
