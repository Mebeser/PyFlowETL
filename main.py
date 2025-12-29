import logging
from datetime import datetime

# Quality & Control
from quality.audit_logger import init_audit_table, init_reject_table, log_table_status
from quality.dq_validator import validate_data

# Extractors
from extractors.csv_extractor import extract_csv_data

# Transformers
from transformers.sales_transformer import (
    transform_customers,
    transform_products,
    transform_stores,
    transform_fact_sales
)
from transformers.date_transformer import create_date_dimension

# Loaders
from loaders.data_loader import load_smart

# ---------------------------------------------------------------------
# LOG AYARLARI
# ---------------------------------------------------------------------
logging.basicConfig(
    filename="logs/etl_enterprise.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)

# ---------------------------------------------------------------------
# 🧠 ANA ETL PIPELINE
# ---------------------------------------------------------------------
def run_etl():
    """Ana ETL süreci - Audit, DQ ve otomatik yükleme destekli."""
    start_pipeline = datetime.now()
    print("\n🚀 Kaggle ETL süreci başlatılıyor...")
    logging.info("ETL süreci başlatıldı.")

    try:
        # --- 0️⃣ AUDIT TABLE CHECK ---
        print("🗄️ Audit tabloları kontrol ediliyor...")
        init_audit_table()
        init_reject_table()

        # --- 1️⃣ EXTRACT ---
        print("📥 Veriler okunuyor...")
        retail_sales_df = extract_csv_data("data/raw/retail_sales_dataset.csv")
        transactions_df = extract_csv_data("data/raw/Retail_Transactions_Dataset.csv")
        scanner_df = extract_csv_data("data/raw/scanner_data.csv")

        # Tarih boyutunu Kaggle verisine göre dinamik oluştur
        date_df = create_date_dimension(retail_sales_df)

        # --- 2️⃣ TRANSFORM ---
        print("🔄 Transform işlemleri başlatılıyor...")
        dim_customer = transform_customers(retail_sales_df)
        dim_product = transform_products(scanner_df)
        dim_store = transform_stores(transactions_df)
        fact_sale = transform_fact_sales(retail_sales_df, transactions_df, scanner_df)

        # --- 3️⃣ LOAD (DIMENSIONS) ---
        print("📊 Boyut tabloları yükleniyor...")
        dimension_tables = [
            (dim_customer, "dim_customer", "customer_id"),
            (dim_product, "dim_product", "product_id"),
            (dim_store, "dim_store", "store_id"),
            (date_df, "dim_date", "date_id")
        ]

        for df, table, pk in dimension_tables:
            start = datetime.now()
            try:
                load_smart(df, table_name=table, primary_key=pk)
                run_id = log_table_status(table, len(df), start, datetime.now(), "SUCCESS")
                validate_data(df, table, run_id=run_id)
            except Exception as e:
                log_table_status(table, 0, start, datetime.now(), "FAILED", str(e))
                logging.error(f"❌ {table} yükleme hatası: {e}")
                print(f"❌ {table} yükleme hatası: {e}")

        # --- 4️⃣ LOAD (FACT) ---
        print("🧾 Fact tablo yükleniyor...")
        start = datetime.now()
        try:
            load_smart(fact_sale, "fact_sale", key_column="sale_id")
            run_id_fact = log_table_status("fact_sale", len(fact_sale), start, datetime.now(), "SUCCESS")
            validate_data(fact_sale, "fact_sale", run_id=run_id_fact)
        except Exception as e:
            log_table_status("fact_sale", 0, start, datetime.now(), "FAILED", str(e))
            logging.error(f"❌ fact_sale yükleme hatası: {e}")
            print(f"❌ fact_sale yükleme hatası: {e}")

        # --- 5️⃣ SUCCESS ---
        print("\n✅ Kaggle ETL süreci başarıyla tamamlandı.")
        logging.info("ETL süreci başarıyla tamamlandı.")

    except Exception as e:
        logging.exception(f"❌ ETL genel hata: {e}")
        print(f"⚠️ ETL genel hata: {e}")

    finally:
        duration = (datetime.now() - start_pipeline).total_seconds()
        print(f"⏱️ Toplam ETL süresi: {duration:.2f} saniye")
        logging.info(f"ETL pipeline tamamlandı ({duration:.2f} sn).")


# ---------------------------------------------------------------------
# 🏁 ENTRY POINT
# ---------------------------------------------------------------------
if __name__ == "__main__":
    print(f"\nETL başlatıldı: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    run_etl()
