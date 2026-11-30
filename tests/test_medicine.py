"""
Unit test chuyên biệt cho module models/medicine.py (tác giả module: Đào Duy Tâm).

Chạy từ thư mục gốc 2.Code:
    python -m unittest tests/test_medicine.py -v
hoặc chạy toàn bộ bộ test:
    python -m unittest discover -s tests -v
"""

import os
import sys
import unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.medicine import (  # noqa: E402
    MEDICINE_TYPES,
    NEAR_EXPIRY_DAYS,
    STATUS_EXPIRED,
    STATUS_NEAR_EXPIRY,
    STATUS_VALID,
    Medicine,
    OTCMedicine,
    PrescriptionMedicine,
)
from utils.validators import MAX_PRICE, MAX_QUANTITY  # noqa: E402


def _day(offset: int, base: date = None) -> str:
    """Trả về chuỗi YYYY-MM-DD cách ngày gốc (mặc định hôm nay) offset ngày."""
    ref = base or date.today()
    return (ref + timedelta(days=offset)).strftime("%Y-%m-%d")


def _make_otc(**overrides) -> OTCMedicine:
    """Tạo đối tượng OTCMedicine mẫu để dùng lại trong các test."""
    defaults = {
        "medicine_id": "otc01",
        "medicine_name": "Paracetamol 500mg",
        "batch_number": "p01",
        "expiry_date": _day(180),
        "quantity": 100,
        "unit_price": 5000.0,
        "usage_note": "Giảm đau, hạ sốt",
        "target_group": "Người lớn",
        "supplier_id": "ncc01",
    }
    defaults.update(overrides)
    return OTCMedicine(**defaults)


def _make_etc(**overrides) -> PrescriptionMedicine:
    """Tạo đối tượng PrescriptionMedicine mẫu để dùng lại trong các test."""
    defaults = {
        "medicine_id": "etc01",
        "medicine_name": "Amoxicillin 500mg",
        "batch_number": "a01",
        "expiry_date": _day(180),
        "quantity": 50,
        "unit_price": 12000.0,
        "doctor_license": "BS-001",
        "supplier_id": "ncc02",
    }
    defaults.update(overrides)
    return PrescriptionMedicine(**defaults)


class TestMedicineAbstractionAndEncapsulation(unittest.TestCase):
    """Kiểm tra tính trừu tượng (ABC) và đóng gói (@property/setter) của Medicine."""

    def test_cannot_instantiate_abstract_medicine(self):
        """Không cho khởi tạo trực tiếp lớp trừu tượng Medicine (ném TypeError)."""
        with self.assertRaises(TypeError):
            Medicine("M01", "Thuốc A", "L01", _day(30), 10, 1000)

    def test_incomplete_subclass_cannot_be_instantiated(self):
        """Lớp con thiếu @abstractmethod vẫn bị chặn khởi tạo (ném TypeError)."""
        class IncompleteMedicine(Medicine):
            def get_medicine_type(self) -> str:
                return "Incomplete"

        with self.assertRaises(TypeError):
            IncompleteMedicine("M01", "Thuốc A", "L01", _day(30), 10, 1000)

    def test_medicine_id_normalized_and_readonly(self):
        """medicine_id tự cắt khoảng trắng + in hoa, cấm sửa lại và cấm rỗng."""
        m = _make_otc(medicine_id="  otc99  ")
        self.assertEqual(m.medicine_id, "OTC99")
        with self.assertRaises(AttributeError):
            m.medicine_id = "NEW_ID"
        for bad in ("", "   ", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                _make_otc(medicine_id=bad)

    def test_name_and_batch_validation_and_normalization(self):
        """Tên thuốc & số lô (in hoa) chuẩn hoá đúng; gán rỗng bị chặn và giữ giá trị cũ."""
        m = _make_otc(medicine_name="  Ibuprofen 400mg  ", batch_number="  lo_b2  ")
        self.assertEqual(m.medicine_name, "Ibuprofen 400mg")
        self.assertEqual(m.batch_number, "LO_B2")

        for bad in ("", "   ", None):
            with self.subTest(field="medicine_name", bad=bad), self.assertRaises(ValueError):
                m.medicine_name = bad
            with self.subTest(field="batch_number", bad=bad), self.assertRaises(ValueError):
                m.batch_number = bad

        self.assertEqual(m.medicine_name, "Ibuprofen 400mg")
        self.assertEqual(m.batch_number, "LO_B2")

    def test_expiry_date_normalization_and_validation(self):
        """Hạn dùng chuẩn hoá về YYYY-MM-DD; ngày sai định dạng/không tồn tại bị chặn."""
        m = _make_otc(expiry_date=" 2027-1-5 ")
        self.assertEqual(m.expiry_date, "2027-01-05")

        for bad in ("2026-02-30", "2026-13-01", "31-12-2026", "2026/12/31", "", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                m.expiry_date = bad
        self.assertEqual(m.expiry_date, "2027-01-05")

    def test_quantity_validation_and_preservation(self):
        """Số lượng nhận số nguyên >= 0; chặn âm, thập phân, bool, chữ, vượt MAX_QUANTITY."""
        m = _make_otc(quantity="0")
        self.assertEqual(m.quantity, 0)
        m.quantity = 25.0
        self.assertEqual(m.quantity, 25)
        self.assertIsInstance(m.quantity, int)

        for bad in (-1, "-10", 2.5, "2.5", "abc", True, False, None, MAX_QUANTITY + 1):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                m.quantity = bad
        self.assertEqual(m.quantity, 25)

    def test_unit_price_validation_and_preservation(self):
        """Đơn giá > 0 (hỗ trợ '25,500', '1_250.5'); chặn <= 0, NaN, Inf, bool, vượt MAX_PRICE."""
        m = _make_otc(unit_price="25,500")
        self.assertEqual(m.unit_price, 25500.0)
        m.unit_price = "1_250.5"
        self.assertEqual(m.unit_price, 1250.5)

        for bad in (0, -500, "0", "abc", "", True, float("nan"), float("inf"), float("-inf"), None, MAX_PRICE + 1):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                m.unit_price = bad
        self.assertEqual(m.unit_price, 1250.5)

    def test_supplier_id_optional_normalization(self):
        """supplier_id cho phép rỗng/None và tự động chuẩn hoá in hoa."""
        self.assertEqual(_make_otc(supplier_id=None).supplier_id, "")
        self.assertEqual(_make_otc(supplier_id="  ncc05 ").supplier_id, "NCC05")
