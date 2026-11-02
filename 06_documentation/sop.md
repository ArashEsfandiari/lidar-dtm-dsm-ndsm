# SOP — Standard Operating Procedure
**Project:** LiDAR DTM/DSM/nDSM — Group 4
**Version:** 1.0 (P0)
**Owner:** Mahan (Methodology) · **Reviewer:** Arash (Supervision)

## 0. قواعد غیرقابل‌مذاکره (Non-negotiables)
1. `00_raw/` فقط-خواندنی است. هر نوشتن ممنوع. SHA-256 پیش از هر پردازش محاسبه می‌شود.
2. `nodata = -9999` در همه رسترها. صفرگذاری بدون توجیه مستند ممنوع.
3. Grid (Extent/Origin/Pixel Size) یکبار قفل می‌شود در `01_metadata/grid_definition.txt` و دیگر تغییر نمی‌کند.
4. قاعده تک‌متغیره: در همه Resolutionها، **`radius = 1.5 × Cell Size`** ثابت است.
5. پیش از تفریق DSM−DTM: QA هم‌ترازی CRS، Transform، Extent، Origin و NoData اجباری است (Gate 3).
6. هر خروجی باید به input + cell size + method + code version قابل ردیابی باشد.
7. NoData هرگز پنهانی حذف نمی‌شود؛ تعداد و درصد آن ثبت می‌شود.

## 1. درخت تصمیم Cell Size (اصلاح ایراد ۱)
پس از P1 (استخراج Density)، این درخت اجرا می‌شود:
- **≥ 4.0 pts/m²:** Cell Size های پیشنهادی: 0.25 / 0.50 / 1.00 m
- **2.0–3.9 pts/m²:** Cell Size های پیشنهادی: 0.50 / 1.00 / 2.00 m
- **1.0–1.9 pts/m²:** Cell Size های پیشنهادی: 1.00 / 2.00 / 3.00 m
- **< 1.0 pts/m²:** Cell Size های پیشنهادی: 2.00 / 3.00 / 5.00 m (پروژه باید بازطراحی شود)
*قاعده سرانگشتی: `Cell Size ≥ Spacing / 2` که `Spacing ≈ 1/√Density`. تصمیم نهایی در Gate 2.*

## 2. گام Pilot Subset (اصلاح ایراد ۳)
قبل از اجرای کامل DTM/DSM روی کل AOI:
1. یک subset کوچک جدا کن (≈ ۰.۱ km²).
2. Pipeline کامل را روی subset اجرا کن و زمان بگیر.
3. تخمین: `Estimated_full_time = pilot_time × (AOI_area / pilot_area)`
4. اگر تخمین > ۱.۵× بودجه P3 → AOI کوچک‌تر یا Cell Size بزرگ‌تر انتخاب شود.
5. مستندسازی در `07_logs/qa_reports/pilot_test.md`.

## 3. تعداد نقاط کنترل (اصلاح ایراد ۲)
**۲۴ نقطه کنترل ارتفاعی** (بالاتر از حداقل ۲۰):
- Ground/Street: ۸ نقطه
- Building Roof: ۸ نقطه
- Vegetation: ۸ نقطه
- هر نقطه: `id`, `class`, `x`, `y`, `z_ref`, `source_radius`, `note`
- `z_ref` = میانه Z پنج نقطه خام نزدیک در شعاع ≤ ۰.۵ m
- نقاط روی لبه عارضه، شیب تند یا NoData ممنوع.

## 4. معیارهای پذیرش (Gates)
- **Gate 1:** تراکم کافی (پایان P1) - محاسبه Density/Spacing
- **Gate 2:** Ground Classification معتبر (پایان P2) - تایید Class 2 یا SMRF + تعیین Cell Size ها
- **Gate 3:** هم‌ترازی Grid (پایان P3) - `gdalinfo` ۹ رستر یکسان + Pilot Test (CRS: EPSG:26910)
- **Gate 4:** Validation (پایان P4) - ۲۴ نقطه، MAE/RMSE، NoData%
- **Gate 5:** Maps & Report (پایان P5) - ۹ نقشه، ۳ پروفایل، اسلاید
