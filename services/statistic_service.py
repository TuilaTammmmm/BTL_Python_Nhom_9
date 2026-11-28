"""
Thống kê, cảnh báo và báo cáo kho (người phụ trách: Hồ Thế Tân).

Bao gồm Mở rộng 2: phân loại mức độ rủi ro từng lô thuốc và xuất báo cáo kiểm kê
ra file .txt / .csv.
"""

import csv
import os
from datetime import datetime

from models.medicine import NEAR_EXPIRY_DAYS

DEFAULT_LOW_STOCK = 20

RISK_EXPIRED = "HẾT HẠN - KHẨN CẤP"
RISK_NEAR_EXPIRY = "CẬN DATE - CẦN XỬ LÝ"
RISK_OUT_OF_STOCK = "HẾT HÀNG"
RISK_LOW_STOCK = "TỒN THẤP"
RISK_NORMAL = "BÌNH THƯỜNG"
RISK_LEVELS = (RISK_EXPIRED, RISK_NEAR_EXPIRY, RISK_OUT_OF_STOCK, RISK_LOW_STOCK, RISK_NORMAL)


class StatisticService:

    @staticmethod
    def get_expired_medicines(medicines: list) -> list:
        result = [m for m in medicines if m.is_expired()]
        return sorted(result, key=lambda m: (m.expiry_date, m.medicine_id))

    @staticmethod
    def get_near_expiry_medicines(medicines: list, days: int = NEAR_EXPIRY_DAYS) -> list:
        result = [m for m in medicines if m.is_near_expiry(days)]
        return sorted(result, key=lambda m: (m.expiry_date, m.medicine_id))

    @staticmethod
    def get_low_stock_medicines(medicines: list, threshold: int = DEFAULT_LOW_STOCK) -> list:
        result = [m for m in medicines if m.quantity < threshold]
        return sorted(result, key=lambda m: (m.quantity, m.medicine_id))

    @staticmethod
    def calculate_total_value(medicines: list) -> dict:

        groups = {"Prescription": {"count": 0, "quantity": 0, "value": 0.0},
                  "OTC": {"count": 0, "quantity": 0, "value": 0.0}}
        expired_value = 0.0
        for m in medicines:
            group = groups.setdefault(m.get_medicine_type(), {"count": 0, "quantity": 0, "value": 0.0})
            value = m.calculate_stock_value()    
            group["count"] += 1
            group["quantity"] += m.quantity
            group["value"] += value
            if m.is_expired():
                expired_value += value
        result = dict(groups)
        result["total_value"] = sum(g["value"] for g in groups.values())
        result["total_quantity"] = sum(g["quantity"] for g in groups.values())
        result["total_count"] = sum(g["count"] for g in groups.values())
        result["expired_value"] = expired_value
        return result

    @staticmethod
    def classify_risk(medicine, days: int = NEAR_EXPIRY_DAYS, threshold: int = DEFAULT_LOW_STOCK) -> str:
        if medicine.is_expired():
            return RISK_EXPIRED
        if medicine.is_near_expiry(days):
            return RISK_NEAR_EXPIRY
        if medicine.quantity == 0:
            return RISK_OUT_OF_STOCK
        if medicine.quantity < threshold:
            return RISK_LOW_STOCK
        return RISK_NORMAL

    @staticmethod
    def risk_summary(medicines: list, days: int = NEAR_EXPIRY_DAYS, threshold: int = DEFAULT_LOW_STOCK) -> dict:
        summary = {level: 0 for level in RISK_LEVELS}
        for m in medicines:
            summary[StatisticService.classify_risk(m, days, threshold)] += 1
        return summary

    #Xuất báo cáo (Mở rộng 2) 

    @staticmethod
    def build_report_lines(medicines: list, days: int = NEAR_EXPIRY_DAYS,
                           threshold: int = DEFAULT_LOW_STOCK) -> list:

        stats = StatisticService.calculate_total_value(medicines)
        line = "=" * 100
        lines = [
            line,
            "BÁO CÁO KIỂM KÊ KHO DƯỢC PHẨM - NHÓM 09".center(100),
            f"Thời điểm lập: {datetime.now():%d/%m/%Y %H:%M:%S}".center(100),
            line,
            "",
            "I. TỔNG QUAN GIÁ TRỊ KHO",
            f"  - Tổng số lô thuốc       : {stats['total_count']}",
            f"  - Tổng số lượng tồn      : {stats['total_quantity']:,}",
            f"  - Thuốc kê đơn (ETC)     : {stats['Prescription']['count']} lô | "
            f"{stats['Prescription']['value']:,.0f} VNĐ",
            f"  - Thuốc không kê đơn     : {stats['OTC']['count']} lô | {stats['OTC']['value']:,.0f} VNĐ",
            f"  - TỔNG GIÁ TRỊ TỒN KHO   : {stats['total_value']:,.0f} VNĐ",
            f"  - Giá trị thuốc hết hạn  : {stats['expired_value']:,.0f} VNĐ (cần huỷ / trả nhà cung cấp)",
            "",
            "II. PHÂN LOẠI MỨC ĐỘ RỦI RO",
        ]
        for level, count in StatisticService.risk_summary(medicines, days, threshold).items():
            lines.append(f"  - {level:<22}: {count} lô")

        sections = (
            ("III. THUỐC ĐÃ HẾT HẠN", StatisticService.get_expired_medicines(medicines)),
            (f"IV. THUỐC CẬN DATE (TRONG {days} NGÀY)", StatisticService.get_near_expiry_medicines(medicines, days)),
            (f"V. THUỐC TỒN KHO THẤP (DƯỚI {threshold})",
             StatisticService.get_low_stock_medicines(medicines, threshold)),
        )
        for title, items in sections:
            lines += ["", title]
            if not items:
                lines.append("  (Không có)")
            for m in items:
                lines.append(f"  - [{m.medicine_id}] {m.medicine_name} | Lô {m.batch_number} | "
                             f"HSD {m.expiry_date} ({m.days_until_expiry()} ngày) | Tồn {m.quantity}")

        lines += ["", "VI. CHI TIẾT TOÀN BỘ KHO",
                  f"  {'Mã':<8}{'Tên thuốc':<28}{'Loại':<8}{'Số lô':<14}{'HSD':<12}"
                  f"{'Tồn':>7}{'Đơn giá':>12}{'Giá trị':>15}  Rủi ro"]
        for m in sorted(medicines, key=lambda x: x.medicine_id):
            lines.append(f"  {m.medicine_id:<8}{m.medicine_name[:27]:<28}{m.get_type_label():<8}"
                         f"{m.batch_number[:13]:<14}{m.expiry_date:<12}{m.quantity:>7}"
                         f"{m.unit_price:>12,.0f}{m.calculate_stock_value():>15,.0f}  "
                         f"{StatisticService.classify_risk(m, days, threshold)}")
        lines += ["", line]
        return lines

    @staticmethod
    def export_report_txt(medicines: list, filename: str = "Bao_cao_kho.txt",
                          days: int = NEAR_EXPIRY_DAYS, threshold: int = DEFAULT_LOW_STOCK) -> str:
        folder = os.path.dirname(os.path.abspath(filename))
        os.makedirs(folder, exist_ok=True)
        with open(filename, "w", encoding="utf-8") as f:
            f.write("\n".join(StatisticService.build_report_lines(medicines, days, threshold)) + "\n")
        return os.path.abspath(filename)

    @staticmethod
    def export_report_csv(medicines: list, filename: str = "Bao_cao_kho.csv",
                          days: int = NEAR_EXPIRY_DAYS, threshold: int = DEFAULT_LOW_STOCK) -> str:
        folder = os.path.dirname(os.path.abspath(filename))
        os.makedirs(folder, exist_ok=True)
        with open(filename, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Mã thuốc", "Tên thuốc", "Loại", "Số lô", "Hạn sử dụng", "Số ngày còn lại",
                             "Tồn kho", "Đơn giá", "Giá trị tồn", "Nhà cung cấp", "Mức rủi ro"])
            for m in sorted(medicines, key=lambda x: x.medicine_id):
                writer.writerow([m.medicine_id, m.medicine_name, m.get_type_label(), m.batch_number,
                                 m.expiry_date, m.days_until_expiry(), m.quantity, f"{m.unit_price:.0f}",
                                 f"{m.calculate_stock_value():.0f}", m.supplier_id,
                                 StatisticService.classify_risk(m, days, threshold)])
        return os.path.abspath(filename)
