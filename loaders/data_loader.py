import pandas as pd
from sqlalchemy import create_engine, text
import logging
import os
import json
from datetime import datetime

# --------------------------------------------------------------------
# 🔧 LOGGING SETUP
# --------------------------------------------------------------------
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    filename="logs/load_postgres.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)

# --------------------------------------------------------------------
# 🧠 DATABASE CONNECTION
# --------------------------------------------------------------------
def get_engine():
    """Config dosyasından PostgreSQL bağlantı motoru oluşturur."""
    try:
        with open("config/db_config.json", "r", encoding="utf-8") as f:
            config = json.load(f)["postgresql"]
        url = (
            f"postgresql+psycopg2://{config['user']}:{config['password']}"
            f"@{config['host']}:{config['port']}/{config['database']}"
        )
        return create_engine(url, pool_pre_ping=True)
    except Exception as e:
        logging.error(f"❌ Veritabanı bağlantı hatası: {e}")
        raise


# --------------------------------------------------------------------
# 🔁 FULL LOAD (Dimension Tables)
# --------------------------------------------------------------------
def full_load(df, table_name, primary_key=None, foreign_keys=None, schema="public"):
    """Dimension tabloları için tam (replace) yükleme."""
    try:
        engine = get_engine()
        start_time = datetime.now()

        with engine.begin() as conn:
            conn.execute(text(f"DROP TABLE IF EXISTS {schema}.{table_name} CASCADE;"))
            df.to_sql(
                table_name,
                con=conn,
                index=False,
                if_exists="replace",
                schema=schema
            )

            # Primary Key
            if primary_key:
                conn.execute(text(f"""
                    ALTER TABLE {schema}.{table_name}
                    ADD PRIMARY KEY ({primary_key});
                """))

            # Foreign Keys
            if foreign_keys:
                for fk_col, ref in foreign_keys.items():
                    ref_table, ref_col = ref
                    conn.execute(text(f"""
                        ALTER TABLE {schema}.{table_name}
                        ADD CONSTRAINT fk_{table_name}_{fk_col}
                        FOREIGN KEY ({fk_col})
                        REFERENCES {schema}.{ref_table}({ref_col})
                        ON DELETE CASCADE;
                    """))

        duration = (datetime.now() - start_time).total_seconds()
        print(f"✅ FULL LOAD → {table_name} ({len(df)} satır, {duration:.2f} sn)")
        logging.info(f"✅ Full load tamamlandı: {table_name} ({len(df)} satır, {duration:.2f} sn)")

    except Exception as e:
        logging.error(f"❌ Full Load hatası ({table_name}): {e}")
        print(f"❌ Full Load hatası ({table_name}): {e}")


# --------------------------------------------------------------------
# ⚙️ INCREMENTAL LOAD (Fact Tables)
# --------------------------------------------------------------------
def incremental_load(df, table_name, key_column, schema="public"):
    """Fact tabloları için incremental (append) yükleme."""
    try:
        engine = get_engine()
        start_time = datetime.now()

        # Tablo var mı kontrol et
        with engine.connect() as conn:
            table_exists = conn.execute(text(f"""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = '{schema}' AND table_name = '{table_name}'
                );
            """)).scalar()

        # İlk yükleme
        if not table_exists:
            df.to_sql(table_name, con=engine, index=False, if_exists="replace", schema=schema)
            print(f"🆕 İlk yükleme: {table_name} ({len(df)} satır)")
            logging.info(f"🆕 İlk yükleme tamamlandı: {table_name}")
            return

        # Var olan anahtarları çek
        existing_keys = pd.read_sql(
            f"SELECT {key_column} FROM {schema}.{table_name}",
            con=engine
        )[key_column].astype(str).tolist()

        # Yeni kayıtları bul
        df[key_column] = df[key_column].astype(str)
        new_rows = df[~df[key_column].isin(existing_keys)]

        if not new_rows.empty:
            new_rows.to_sql(table_name, con=engine, index=False, if_exists="append", schema=schema)
            print(f"🧩 {len(new_rows)} yeni kayıt eklendi → {table_name}")
            logging.info(f"{len(new_rows)} yeni kayıt eklendi: {table_name}")
        else:
            print(f"ℹ️ Yeni kayıt bulunamadı → {table_name}")
            logging.info(f"Yeni kayıt bulunamadı: {table_name}")

        duration = (datetime.now() - start_time).total_seconds()
        print(f"✅ Incremental yükleme tamamlandı → {table_name} ({duration:.2f} sn)")
        logging.info(f"✅ Incremental yükleme tamamlandı → {table_name} ({duration:.2f} sn)")

    except Exception as e:
        logging.error(f"❌ Incremental Load hatası ({table_name}): {e}")
        print(f"❌ Incremental Load hatası ({table_name}): {e}")


# --------------------------------------------------------------------
# 🤖 AUTO SMART LOADER
# --------------------------------------------------------------------
def load_smart(df, table_name, primary_key=None, foreign_keys=None, key_column=None, schema="public"):
    """
    Akıllı yükleyici:
    - 'dim_' ile başlayan tablolar → Full Load
    - 'fact_' ile başlayan tablolar → Incremental Load
    """
    try:
        if table_name.startswith("dim_"):
            full_load(df, table_name, primary_key=primary_key, foreign_keys=foreign_keys, schema=schema)
        elif table_name.startswith("fact_"):
            if not key_column:
                raise ValueError("Fact tablolar için 'key_column' zorunludur!")
            incremental_load(df, table_name, key_column=key_column, schema=schema)
        else:
            print(f"⚠️ {table_name} için otomatik yükleme tipi belirlenemedi.")
            logging.warning(f"⚠️ {table_name} için otomatik yükleme tipi belirlenemedi.")
    except Exception as e:
        logging.error(f"❌ Smart Load hata ({table_name}): {e}")
        print(f"❌ Smart Load hata ({table_name}): {e}")
