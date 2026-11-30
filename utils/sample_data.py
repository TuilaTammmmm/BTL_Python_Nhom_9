"""
Bộ dữ liệu mẫu ban đầu (người phụ trách: Đào Duy Tâm).

Hạn sử dụng được tính TƯƠNG ĐỐI theo ngày chạy để buổi demo lúc nào cũng có đủ
các trường hợp: thuốc đã hết hạn, thuốc cận date, thuốc tồn thấp, thuốc bình thường.
Tạo lại dữ liệu mẫu bất cứ lúc nào bằng:  python main.py --reset-data
"""

from datetime import date, datetime, timedelta

from models.medicine import OTCMedicine, PrescriptionMedicine
from models.supplier import Supplier
from models.transaction import DATETIME_FORMAT, TYPE_IMPORT, MedicineTransaction


def _d(days: int, today: date) -> str:
    return (today + timedelta(days=days)).strftime("%Y-%m-%d")


def build_sample_data(today: date = None):
    """Trả về (medicines, suppliers, transactions) mẫu."""
    today = today or date.today()

    suppliers = [
        Supplier("NCC01", "Công ty CP Dược Hậu Giang", "02923891433", "288 Bis Nguyễn Văn Cừ, Cần Thơ"),
        Supplier("NCC02", "Công ty CP Traphaco", "02436830069", "75 Yên Ninh, Ba Đình, Hà Nội"),
        Supplier("NCC03", "Công ty CP Dược phẩm Imexpharm", "02773851941", "Số 4, đường 30/4, Đồng Tháp"),
        Supplier("NCC04", "Công ty TNHH Zuellig Pharma VN", "02839102650", "Quận 7, TP. Hồ Chí Minh"),
    ]

    medicines = [
        # ----- Thuốc kê đơn (ETC) -----
        PrescriptionMedicine("ETC001", "Amoxicillin 500mg", "AMX2501", _d(420, today), 300, 1500,
                             "Bác sĩ đa khoa", "NCC01"),
        PrescriptionMedicine("ETC002", "Augmentin 625mg", "AUG2412", _d(-25, today), 40, 14500,
                             "Bác sĩ đa khoa", "NCC04"),
        PrescriptionMedicine("ETC003", "Cefuroxim 500mg", "CEF2603", _d(12, today), 120, 6200,
                             "Bác sĩ đa khoa", "NCC03"),
        PrescriptionMedicine("ETC004", "Metformin 850mg", "MET2507", _d(510, today), 15, 900,
                             "Bác sĩ nội tiết", "NCC01"),
        PrescriptionMedicine("ETC005", "Amlodipin 5mg", "AML2509", _d(640, today), 500, 600,
                             "Bác sĩ tim mạch", "NCC02"),
        PrescriptionMedicine("ETC006", "Omeprazol 20mg", "OME2511", _d(26, today), 80, 1200,
                             "Bác sĩ tiêu hoá", "NCC03"),
        PrescriptionMedicine("ETC007", "Losartan 50mg", "LOS2506", _d(300, today), 0, 2500,
                             "Bác sĩ tim mạch", "NCC04"),
        PrescriptionMedicine("ETC008", "Azithromycin 250mg", "AZI2402", _d(-120, today), 25, 8500,
                             "Bác sĩ đa khoa", "NCC03"),
        # ----- Thuốc không kê đơn (OTC) -----
        OTCMedicine("OTC001", "Paracetamol 500mg", "PAR2508", _d(700, today), 1000, 500,
                    "Giảm đau, hạ sốt. Uống 1-2 viên/lần, cách 4-6 giờ", "Người lớn", "NCC01"),
        OTCMedicine("OTC002", "Hapacol 250 sủi bọt", "HAP2510", _d(5, today), 60, 2000,
                    "Hạ sốt cho trẻ, hoà tan trong nước", "Trẻ em 6-12 tuổi", "NCC01"),
        OTCMedicine("OTC003", "Vitamin C 500mg sủi", "VTC2504", _d(-3, today), 35, 3500,
                    "Bổ sung vitamin C, tăng đề kháng", "Người lớn", "NCC02"),
        OTCMedicine("OTC004", "Boganic Forte", "BOG2509", _d(380, today), 12, 4800,
                    "Bổ gan, giải độc gan", "Người lớn", "NCC02"),
        OTCMedicine("OTC005", "Siro ho Prospan 100ml", "PRO2507", _d(220, today), 45, 79000,
                    "Long đờm, giảm ho", "Trẻ em và người lớn", "NCC04"),
        OTCMedicine("OTC006", "Berberin 100mg", "BER2512", _d(18, today), 200, 300,
                    "Trị tiêu chảy, rối loạn tiêu hoá", "Người lớn", "NCC02"),
        OTCMedicine("OTC007", "Oresol 245", "ORE2601", _d(800, today), 150, 2500,
                    "Bù nước và điện giải", "Mọi đối tượng", "NCC03"),
    ]

    # Giao dịch nhập tồn ban đầu cho từng lô (lô có tồn 0 vẫn có lịch sử nhập + xuất hết)
    transactions = []
    stamp = datetime.combine(today - timedelta(days=30), datetime.min.time()).replace(hour=8)
    counter = 0
    for m in medicines:
        counter += 1
        imported = m.quantity if m.quantity > 0 else 50
        transactions.append(MedicineTransaction(
            f"GD{counter:05d}", m.medicine_id, imported, TYPE_IMPORT,
            (stamp + timedelta(minutes=counter)).strftime(DATETIME_FORMAT),
            "Nhập tồn đầu kỳ (dữ liệu mẫu)", m.supplier_id, m.batch_number, m.unit_price))
        if m.quantity == 0:
            counter += 1
            transactions.append(MedicineTransaction(
                f"GD{counter:05d}", m.medicine_id, imported, "EXPORT",
                (stamp + timedelta(days=7, minutes=counter)).strftime(DATETIME_FORMAT),
                "Đơn thuốc: DT-0001 | Xuất cho quầy thuốc số 1", "", m.batch_number, m.unit_price))
    return medicines, suppliers, transactions
