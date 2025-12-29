import json
import psycopg2
import logging
import os

os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    filename="logs/postgres_test.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

def connect_postgres():
    try:
        # Config dosyasını oku
        with open("config/db_config.json", "r") as f:
            config = json.load(f)["postgresql"]

        conn = psycopg2.connect(
            host=config["host"],
            port=config["port"],
            database=config["database"],
            user=config["user"],
            password=config["password"]
        )

        logging.info("PostgreSQL bağlantısı başarılı.")
        print("✅ PostgreSQL bağlantısı kuruldu.")
        conn.close()

    except Exception as e:
        logging.error(f"Bağlantı hatası: {e}")
        print(f"❌ PostgreSQL bağlantı hatası: {e}")
