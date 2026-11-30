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


class TestMedicineExpiryAndStock(unittest.TestCase):
    """Kiểm tra logic tính hạn dùng, trạng thái và cập nhật tồn kho."""

    def test_expiry_days_and_status_with_fixed_today(self):
        """Kiểm tra days_until_expiry, is_expired, is_near_expiry, get_status tại các mốc biên."""
        today = date(2026, 6, 1)
        expired = _make_otc(expiry_date=_day(-1, today))
        due_today = _make_otc(expiry_date=_day(0, today))
        edge_near = _make_otc(expiry_date=_day(NEAR_EXPIRY_DAYS, today))
        valid = _make_otc(expiry_date=_day(NEAR_EXPIRY_DAYS + 1, today))

        self.assertEqual(expired.days_until_expiry(today), -1)
        self.assertTrue(expired.is_expired(today))
        self.assertFalse(expired.is_near_expiry(today=today))
        self.assertEqual(expired.get_status(today=today), STATUS_EXPIRED)

        self.assertEqual(due_today.days_until_expiry(today), 0)
        self.assertFalse(due_today.is_expired(today))
        self.assertTrue(due_today.is_near_expiry(today=today))
        self.assertEqual(due_today.get_status(today=today), STATUS_NEAR_EXPIRY)

        self.assertEqual(edge_near.days_until_expiry(today), NEAR_EXPIRY_DAYS)
        self.assertTrue(edge_near.is_near_expiry(today=today))
        self.assertEqual(edge_near.get_status(today=today), STATUS_NEAR_EXPIRY)

        self.assertFalse(valid.is_expired(today))
        self.assertFalse(valid.is_near_expiry(today=today))
        self.assertEqual(valid.get_status(today=today), STATUS_VALID)

    def test_custom_near_expiry_days_and_default_today(self):
        """Kiểm tra ngưỡng cận date tuỳ chỉnh (days) và mặc định today=None."""
        today = date(2026, 6, 1)
        m = _make_otc(expiry_date=_day(10, today))
        self.assertTrue(m.is_near_expiry(days=10, today=today))
        self.assertFalse(m.is_near_expiry(days=9, today=today))
        self.assertEqual(m.get_status(days=9, today=today), STATUS_VALID)

        future = _make_otc(expiry_date=_day(5))
        self.assertEqual(future.days_until_expiry(), 5)

    def test_update_quantity_and_stock_value(self):
        """update_quantity cộng/trừ tồn, chặn âm hoặc vượt MAX_QUANTITY; tính đúng giá trị tồn."""
        m = _make_otc(quantity=20, unit_price=1500)
        self.assertEqual(m.calculate_stock_value(), 30000.0)

        self.assertEqual(m.update_quantity(10), 30)
        self.assertEqual(m.update_quantity(0), 30)
        self.assertEqual(m.update_quantity(-30), 0)
        self.assertEqual(m.calculate_stock_value(), 0.0)

        with self.assertRaises(ValueError):
            m.update_quantity(-1)
        self.assertEqual(m.quantity, 0)

        m.quantity = MAX_QUANTITY
        with self.assertRaises(ValueError):
            m.update_quantity(1)
        self.assertEqual(m.quantity, MAX_QUANTITY)


class TestMedicinePolymorphismAndSerialization(unittest.TestCase):
    """Kiểm tra đa hình lớp con, hiển thị thông tin, dict round-trip và clone."""

    def test_subclass_polymorphic_methods_and_defaults(self):
        """PrescriptionMedicine và OTCMedicine trả đúng loại, quyền kê đơn và thông tin phụ."""
        etc_with_license = _make_etc(doctor_license="  BS-123  ")
        etc_empty = _make_etc(doctor_license=None)
        self.assertEqual(etc_with_license.get_medicine_type(), "Prescription")
        self.assertEqual(etc_with_license.get_type_label(), "KÊ ĐƠN")
        self.assertTrue(etc_with_license.requires_prescription())
        self.assertEqual(etc_with_license.get_extra_info(), "GP bác sĩ: BS-123")
        self.assertEqual(etc_empty.doctor_license, "")
        self.assertEqual(etc_empty.get_extra_info(), "GP bác sĩ: Chưa chỉ định")

        otc_with_info = _make_otc(usage_note="  Uống sau ăn ", target_group="  Trẻ em ")
        otc_empty = _make_otc(usage_note=None, target_group="")
        self.assertEqual(otc_with_info.get_medicine_type(), "OTC")
        self.assertEqual(otc_with_info.get_type_label(), "OTC")
        self.assertFalse(otc_with_info.requires_prescription())
        self.assertEqual(otc_with_info.get_extra_info(), "Chỉ định: Uống sau ăn | Đối tượng: Trẻ em")
        self.assertEqual(
            otc_empty.get_extra_info(),
            "Chỉ định: Đọc kỹ hướng dẫn trước khi dùng | Đối tượng: Mọi đối tượng",
        )

    def test_str_repr_and_display_info_statuses(self):
        """__str__, __repr__ và display_info hiển thị đúng định dạng và nhãn trạng thái hạn dùng."""
        expired = _make_etc(expiry_date=_day(-3), unit_price=12500)
        near = _make_otc(expiry_date=_day(5), unit_price=5000)
        valid = _make_otc(expiry_date=_day(NEAR_EXPIRY_DAYS + 10), unit_price=5000)

        self.assertEqual(repr(expired), "PrescriptionMedicine('ETC01', 'Amoxicillin 500mg')")
        self.assertIn("[ETC01] Amoxicillin 500mg", str(expired))
        self.assertIn("Giá: 12,500đ", str(expired))

        self.assertIn("[KÊ ĐƠN]", expired.display_info())
        self.assertIn("ĐÃ HẾT HẠN (3 ngày)", expired.display_info())
        self.assertIn("[OTC]", near.display_info())
        self.assertIn("CẬN DATE (còn 5 ngày)", near.display_info())
        self.assertIn(f"Còn {NEAR_EXPIRY_DAYS + 10} ngày", valid.display_info())

    def test_to_dict_from_dict_and_clone_independence(self):
        """to_dict/from_dict khôi phục đúng lớp con; chặn type sai; clone tạo bản sao độc lập."""
        self.assertEqual(set(MEDICINE_TYPES.keys()), {"Prescription", "OTC"})

        for original in (_make_otc(), _make_etc()):
            data = original.to_dict()
            rebuilt = Medicine.from_dict(data)
            self.assertIs(type(rebuilt), type(original))
            self.assertEqual(rebuilt.to_dict(), data)

            cloned = original.clone()
            self.assertIsNot(cloned, original)
            self.assertIs(type(cloned), type(original))
            self.assertEqual(cloned.to_dict(), data)

            cloned.quantity = 999
            cloned.medicine_name = "Tên đã sửa"
            self.assertNotEqual(original.quantity, 999)
            self.assertNotEqual(original.medicine_name, "Tên đã sửa")

        # Kiểm tra trim khoảng trắng ở trường type
        otc_data = _make_otc().to_dict()
        otc_data["type"] = "  OTC  "
        self.assertIsInstance(Medicine.from_dict(otc_data), OTCMedicine)

        for bad_data in ({}, {"type": ""}, {"type": "Herbal"}):
            with self.subTest(bad_data=bad_data), self.assertRaises(ValueError):
                Medicine.from_dict(bad_data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
