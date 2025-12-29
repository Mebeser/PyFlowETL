import pandas as pd
import logging
from datetime import datetime

# ---------------------------------------------------------------------
# 🔧 LOGGING CONFIGURATION
# ---------------------------------------------------------------------
logging.basicConfig(
    filename="logs/date_transformer.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)

# ---------------------------------------------------------------------
# 🧩 DIM_DATE CREATOR
# ---------------------------------------------------------------------
def create_date_dimension(source_df=None, start_year=2020, end_year=2030):
    """
    Dim_Date tablosunu oluşturur.
    
    Eğer source_df verilirse → o dataframe’in tarih aralığına göre dinamik oluşturur.
    Eğer verilmezse → start_year ve end_year aralığını kullanır.
    """

    try:
        logging.info("Transform: Dim_Date tablosu oluşturuluyor...")

        # --- 1️⃣ Tarih aralığı belirleme ---
        if source_df is not None:
            # Kaynak veride tarih sütunu tespiti
            date_col = next((c for c in source_df.columns if "date" in c.lower()), None)
            if not date_col:
                raise ValueError("Kaynak DataFrame'de tarih kolonu bulunamadı.")
            
            source_df[date_col] = pd.to_datetime(source_df[date_col], errors="coerce")
            min_date = source_df[date_col].min()
            max_date = source_df[date_col].max()
        else:
            min_date = datetime(start_year, 1, 1)
            max_date = datetime(end_year, 12, 31)

        # --- 2️⃣ Tarih aralığı üret ---
        date_range = pd.date_range(start=min_date, end=max_date, freq="D")

        # --- 3️⃣ Boyut tablosu oluştur ---
        df = pd.DataFrame({
            "date_id": [int(d.strftime("%Y%m%d")) for d in date_range],
            "full_date": date_range,
            "day": date_range.day,
            "month": date_range.month,
            "year": date_range.year,
            "day_of_week": date_range.dayofweek + 1,
            "day_name": date_range.day_name(),
            "month_name": date_range.month_name(),
            "quarter": date_range.quarter,
            "is_weekend": date_range.dayofweek.isin([5, 6])
        })

        # --- 4️⃣ Loglama ---
        logging.info(f"✅ Dim_Date tablosu oluşturuldu ({len(df)} satır, {min_date.date()} → {max_date.date()})")
        print(f"✅ Dim_Date tablosu oluşturuldu: {len(df)} satır ({min_date.date()} → {max_date.date()})")

        return df

    except Exception as e:
        logging.error(f"❌ Dim_Date oluşturma hatası: {e}")
        print(f"❌ Dim_Date oluşturma hatası: {e}")
        return pd.DataFrame()
