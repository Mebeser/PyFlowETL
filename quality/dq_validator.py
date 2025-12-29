import pandas as pd
import os
import logging
import datetime as dt
from quality.audit_logger import update_dq_issues, save_reject_to_db

# ---------------------------------------------------------------------
# 🔧 LOGGING CONFIGURATION
# ---------------------------------------------------------------------
os.makedirs("logs", exist_ok=True)
os.makedirs("data/rejects", exist_ok=True)

logging.basicConfig(
    filename="logs/dq_report.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)

# ---------------------------------------------------------------------
# 🧠 UNIVERSAL DQ VALIDATION ENGINE
# ---------------------------------------------------------------------
def validate_data(df, table_name, run_id=None):
    """
    🔍 Veri Kalitesi (Data Quality) Kontrolleri:
    - Null değer kontrolü
    - Negatif sayılar kontrolü
    - Geçersiz tarih kontrolü
    - Reject kaydı (hem CSV hem SQL)
    - Audit tablosuna DQ Issues işleme
    """

    logging.info(f"🔍 DQ kontrolü başlatıldı: {table_name}")
    print(f"\n🔍 Data Quality kontrolü yapılıyor: {table_name}")

    # Başlangıç verisi
    total_rows = len(df)
    dq_issues = 0
    invalid_records = pd.DataFrame()
    dq_summary = []

    # -----------------------------------------------------------------
    # 1️⃣ NULL / EMPTY VALUE CHECK
    # -----------------------------------------------------------------
    null_rows = df[df.isnull().any(axis=1)].copy()
    if not null_rows.empty:
        null_rows["dq_reason"] = "Boş değer tespit edildi"
        invalid_records = pd.concat([invalid_records, null_rows], ignore_index=True)
        dq_issues += len(null_rows)
        dq_summary.append(f"{len(null_rows)} null değer")
        logging.warning(f"{len(null_rows)} boş değer bulundu ({table_name})")

    # -----------------------------------------------------------------
    # 2️⃣ NEGATIVE VALUE CHECK
    # -----------------------------------------------------------------
    numeric_cols = df.select_dtypes(include=["int64", "float64"]).columns
    for col in numeric_cols:
        neg_rows = df[df[col] < 0].copy()
        if not neg_rows.empty:
            neg_rows["dq_reason"] = f"Negatif değer ({col})"
            invalid_records = pd.concat([invalid_records, neg_rows], ignore_index=True)
            dq_issues += len(neg_rows)
            dq_summary.append(f"{len(neg_rows)} negatif ({col})")
            logging.warning(f"{len(neg_rows)} negatif değer bulundu: {col}")

    # -----------------------------------------------------------------
    # 3️⃣ DATE FORMAT VALIDATION
    # -----------------------------------------------------------------
    date_columns = [c for c in df.columns if "date" in c.lower()]
    for col in date_columns:
        try:
            invalid_date_mask = pd.to_datetime(df[col], errors="coerce").isnull()
            invalid_dates = df[invalid_date_mask].copy()
            if not invalid_dates.empty:
                invalid_dates["dq_reason"] = f"Geçersiz tarih ({col})"
                invalid_records = pd.concat([invalid_records, invalid_dates], ignore_index=True)
                dq_issues += len(invalid_dates)
                dq_summary.append(f"{len(invalid_dates)} geçersiz tarih ({col})")
                logging.warning(f"{len(invalid_dates)} geçersiz tarih formatı bulundu: {col}")
        except Exception as e:
            logging.error(f"📅 Tarih kontrolü hatası ({col}): {e}")

    # -----------------------------------------------------------------
    # 4️⃣ SAVE REJECT RECORDS
    # -----------------------------------------------------------------
    if not invalid_records.empty:
        timestamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        reject_file = f"data/rejects/rejects_{table_name}_{timestamp}.csv"

        try:
            invalid_records.to_csv(reject_file, index=False, encoding="utf-8-sig")
            print(f"❌ {len(invalid_records)} hatalı kayıt reject klasörüne kaydedildi → {reject_file}")
            logging.info(f"❌ {len(invalid_records)} kayıt reject dosyasına kaydedildi: {reject_file}")

            if run_id:
                save_reject_to_db(invalid_records, table_name, run_id, reason="Veri Kalitesi Hatası")
        except Exception as e:
            logging.error(f"⚠️ Reject kayıt hatası ({table_name}): {e}")
            print(f"⚠️ Reject kayıt hatası ({table_name}): {e}")
    else:
        logging.info(f"✅ {table_name} tablosu DQ testinden geçti (boş hata yok).")
        print(f"✅ {table_name} verisi DQ testinden geçti.")

    # -----------------------------------------------------------------
    # 5️⃣ UPDATE AUDIT LOG
    # -----------------------------------------------------------------
    if run_id:
        update_dq_issues(run_id, dq_issues)
        logging.info(f"📊 Audit tablosu güncellendi ({table_name}): {dq_issues} issue")
        print(f"📊 DQ Issues güncellendi ({table_name}): {dq_issues}")
    else:
        logging.warning(f"⚠️ {table_name} için run_id bulunamadı — Audit'e işlenemedi.")

    # -----------------------------------------------------------------
    # 6️⃣ FINAL SUMMARY
    # -----------------------------------------------------------------
    summary_text = ", ".join(dq_summary) if dq_summary else "Temiz veri"
    print(f"📋 {table_name} DQ Özeti → {summary_text}")
    logging.info(f"📋 {table_name} DQ Özeti: {summary_text}")

    # Dönüş
    df.dq_issue_count = dq_issues
    df.total_rows = total_rows
    return df
