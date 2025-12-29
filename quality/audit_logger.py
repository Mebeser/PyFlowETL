import pandas as pd
import json
import logging
import os
import getpass
from datetime import datetime
from sqlalchemy import create_engine, text

# ---------------------------------------------------------------------
# 🔧 LOGGING CONFIGURATION
# ---------------------------------------------------------------------
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    filename="logs/audit_log.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)

# ---------------------------------------------------------------------
# 🧠 DATABASE CONNECTION
# ---------------------------------------------------------------------
def get_engine():
    """PostgreSQL bağlantı motorunu döndürür."""
    try:
        with open("config/db_config.json", "r", encoding="utf-8") as f:
            config = json.load(f)["postgresql"]
        conn_str = (
            f"postgresql+psycopg2://{config['user']}:{config['password']}"
            f"@{config['host']}:{config['port']}/{config['database']}"
        )
        return create_engine(conn_str, pool_pre_ping=True)
    except Exception as e:
        logging.error(f"❌ DB bağlantı hatası: {e}")
        raise


# ---------------------------------------------------------------------
# 🧾 AUDIT TABLE INITIALIZATION
# ---------------------------------------------------------------------
def init_audit_table():
    """Audit tablosunu oluşturur veya eksik kolonları ekler."""
    try:
        engine = get_engine()
        with engine.begin() as conn:
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS etl_audit_log (
                    run_id SERIAL PRIMARY KEY,
                    table_name VARCHAR(100),
                    rows_loaded INT,
                    start_time TIMESTAMP,
                    end_time TIMESTAMP,
                    status VARCHAR(50),
                    error_message TEXT,
                    run_by VARCHAR(50),
                    duration_seconds NUMERIC(10,2),
                    dq_issues INT DEFAULT 0,
                    etl_version VARCHAR(20) DEFAULT 'v3.0',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """))
        logging.info("✅ Audit tablosu başarıyla oluşturuldu veya mevcut.")
        print("✅ Audit tablosu kontrol edildi.")
    except Exception as e:
        logging.error(f"❌ Audit tablo hatası: {e}")
        print(f"❌ Audit tablo hatası: {e}")


# ---------------------------------------------------------------------
# 🚫 REJECT TABLE INITIALIZATION
# ---------------------------------------------------------------------
def init_reject_table():
    """Reject edilen kayıtlar için tabloyu oluşturur."""
    try:
        engine = get_engine()
        with engine.begin() as conn:
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS etl_reject_log (
                    reject_id SERIAL PRIMARY KEY,
                    table_name VARCHAR(100),
                    rejected_data JSONB,
                    reason TEXT,
                    reject_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    run_id INT
                );
            """))
        logging.info("✅ Reject tablosu oluşturuldu / kontrol edildi.")
        print("✅ Reject tablosu kontrol edildi.")
    except Exception as e:
        logging.error(f"❌ Reject tablo hatası: {e}")
        print(f"❌ Reject tablo hatası: {e}")


# ---------------------------------------------------------------------
# 🧩 LOG TABLE STATUS
# ---------------------------------------------------------------------
def log_table_status(table_name, rows_loaded, start_time, end_time, status,
                     error_message=None, dq_issues=0, etl_version="v3.0"):
    """Audit log kaydı ekler ve run_id döndürür."""
    duration = round((end_time - start_time).total_seconds(), 2)
    run_by = getpass.getuser()

    try:
        engine = get_engine()
        with engine.begin() as conn:
            result = conn.execute(text("""
                INSERT INTO etl_audit_log 
                    (table_name, rows_loaded, start_time, end_time, status, 
                     error_message, run_by, duration_seconds, dq_issues, etl_version)
                VALUES 
                    (:table_name, :rows_loaded, :start_time, :end_time, :status, 
                     :error_message, :run_by, :duration_seconds, :dq_issues, :etl_version)
                RETURNING run_id;
            """), {
                "table_name": table_name,
                "rows_loaded": rows_loaded,
                "start_time": start_time,
                "end_time": end_time,
                "status": status,
                "error_message": error_message,
                "run_by": run_by,
                "duration_seconds": duration,
                "dq_issues": dq_issues,
                "etl_version": etl_version
            })

            run_id = result.scalar()
            msg = f"📊 Audit log eklendi → {table_name} | {status} | run_id={run_id} | {duration:.2f} sn"
            print(msg)
            logging.info(msg)
            return run_id

    except Exception as e:
        logging.error(f"❌ Audit log insert hatası ({table_name}): {e}")
        print(f"❌ Audit log insert hatası ({table_name}): {e}")
        return None


# ---------------------------------------------------------------------
# 🧮 UPDATE DQ ISSUES
# ---------------------------------------------------------------------
def update_dq_issues(run_id, dq_issue_count):
    """Belirli bir run_id için Data Quality issue sayısını günceller."""
    try:
        engine = get_engine()
        with engine.begin() as conn:
            result = conn.execute(text("""
                UPDATE etl_audit_log
                SET dq_issues = :dq
                WHERE run_id = :rid
            """), {"dq": dq_issue_count, "rid": run_id})

            if result.rowcount == 0:
                msg = f"⚠️ DQ güncellemesi başarısız (run_id={run_id})"
                print(msg)
                logging.warning(msg)
            else:
                msg = f"✅ DQ Issues güncellendi | run_id={run_id} | {dq_issue_count} issue"
                print(msg)
                logging.info(msg)

    except Exception as e:
        logging.error(f"❌ DQ issues update hatası (run_id={run_id}): {e}")
        print(f"❌ DQ issues update hatası (run_id={run_id}): {e}")


# ---------------------------------------------------------------------
# 🚧 SAVE REJECTED RECORDS
# ---------------------------------------------------------------------
def save_reject_to_db(invalid_records, table_name, run_id, reason=None):
    """Geçersiz (reject) kayıtları etl_reject_log tablosuna kaydeder."""
    if invalid_records.empty:
        return

    try:
        engine = get_engine()
        with engine.begin() as conn:
            for _, row in invalid_records.iterrows():
                rejected_json = row.to_json(force_ascii=False)
                conn.execute(text("""
                    INSERT INTO etl_reject_log (table_name, rejected_data, reason, run_id)
                    VALUES (:tname, :rdata, :reason, :rid)
                """), {
                    "tname": table_name,
                    "rdata": rejected_json,
                    "reason": reason or "Boş / hatalı veri",
                    "rid": run_id
                })
        msg = f"🚫 {len(invalid_records)} kayıt reject edildi → {table_name}"
        print(msg)
        logging.info(msg)
    except Exception as e:
        logging.error(f"❌ Reject insert hatası ({table_name}): {e}")
        print(f"❌ Reject insert hatası ({table_name}): {e}")
