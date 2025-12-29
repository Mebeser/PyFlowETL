import pandas as pd
import logging
import os
import chardet
import csv
from datetime import datetime

# ---------------------------------------------------------------------
# 🔧 LOGGING CONFIGURATION
# ---------------------------------------------------------------------
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    filename="logs/extract_csv.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)

# ---------------------------------------------------------------------
# 🧠 SMART CSV EXTRACTOR
# ---------------------------------------------------------------------
def extract_csv_data(file_path):
    """
    CSV dosyasını güvenli biçimde okur:
    - Encoding otomatik algılanır (UTF-8 / ISO-8859-1 fallback)
    - Ayraç (delimiter) otomatik tespit edilir
    - Log kaydı oluşturulur
    """
    try:
        if not os.path.exists(file_path):
            msg = f"❌ Dosya bulunamadı: {file_path}"
            logging.error(msg)
            raise FileNotFoundError(msg)

        # 1️⃣ Encoding tespiti
        with open(file_path, "rb") as f:
            raw_data = f.read(8192)
            detected_enc = chardet.detect(raw_data)["encoding"] or "utf-8"

        # 2️⃣ Ayraç tespiti (CSV Sniffer)
        with open(file_path, "r", encoding=detected_enc, errors="ignore") as f:
            sample = f.read(4096)
            try:
                dialect = csv.Sniffer().sniff(sample)
                sep = dialect.delimiter
            except csv.Error:
                sep = ","  # fallback: virgül

        # 3️⃣ CSV'yi oku (bozuk satırları atla)
        df = pd.read_csv(
            file_path,
            encoding=detected_enc,
            sep=sep,
            on_bad_lines="skip",
            low_memory=False
        )

        logging.info(f"✅ {os.path.basename(file_path)} başarıyla okundu ({len(df)} satır, ayraç='{sep}', enc='{detected_enc}')")
        print(f"📥 {os.path.basename(file_path)} okundu → {len(df)} satır (ayraç='{sep}', enc='{detected_enc}')")

        return df

    except Exception as e:
        logging.exception(f"❌ CSV extract hatası ({file_path}): {e}")
        print(f"❌ CSV extract hatası ({file_path}): {e}")
        return pd.DataFrame()  # daima DataFrame döner (None yerine)


# ---------------------------------------------------------------------
# 🏪 RETAIL DATASET EXTRACTORS
# ---------------------------------------------------------------------
def extract_retail_sales(path="data/raw/retail_sales_dataset.csv"):
    """Ana satış verisini çeker."""
    return extract_csv_data(path)

def extract_transactions(path="data/raw/Retail_Transactions_Dataset.csv"):
    """Detaylı işlem (transaction) verisini çeker."""
    return extract_csv_data(path)

def extract_scanner_data(path="data/raw/scanner_data.csv"):
    """Ürün bazlı (SKU) scanner datasını çeker."""
    return extract_csv_data(path)


# ---------------------------------------------------------------------
# 🕰️ LEGACY SUPPORT (Geriye dönük)
# ---------------------------------------------------------------------
def extract_customers(path="data/customers.csv"):
    return extract_csv_data(path)

def extract_products(path="data/products.csv"):
    return extract_csv_data(path)

def extract_sales(path="data/sales_raw.csv"):
    return extract_csv_data(path)


# ---------------------------------------------------------------------
# 🧪 MANUAL TEST (Konsol)
# ---------------------------------------------------------------------
if __name__ == "__main__":
    print("\n🔍 Extract test başlatılıyor...\n")

    retail_sales_df = extract_retail_sales()
    transactions_df = extract_transactions()
    scanner_df = extract_scanner_data()

    print("\n--- Özet ---")
    print(f"Retail Sales → {len(retail_sales_df)} satır")
    print(f"Transactions → {len(transactions_df)} satır")
    print(f"Scanner Data → {len(scanner_df)} satır")
    print("\n✅ Test tamamlandı.")
