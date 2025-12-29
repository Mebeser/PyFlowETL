import schedule
import time
import os
import logging
import subprocess
import sys
from datetime import datetime

# -------------------------------------------------------------------
# LOGGING SETUP
# -------------------------------------------------------------------
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    filename="logs/etl_scheduler.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"  # ✅ Unicode güvenliği
)

# -------------------------------------------------------------------
# ETL RUNNER
# -------------------------------------------------------------------
def run_etl():
    """Ana ETL sürecini çalıştırır ve logları yönetir."""
    start_time = datetime.now()
    logging.info("ETL süreci başlatılıyor...")
    print(f"\nETL süreci başlatıldı: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")

    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(base_dir)
        main_path = os.path.join(project_root, "main.py")

        if not os.path.exists(main_path):
            logging.error(f"main.py bulunamadı: {main_path}")
            print(f"Hata: main.py bulunamadı → {main_path}")
            return

        python_exec = sys.executable

        result = subprocess.run(
            [python_exec, main_path],
            capture_output=True,
            text=True,
            cwd=project_root,
            encoding="utf-8",  # ✅ Burada da ekledik
            errors="replace"   # Unicode hatası yerine ? koyar
        )

        if result.returncode == 0:
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            logging.info(f"ETL süreci başarıyla tamamlandı ({duration:.2f} sn)")
            print(f"ETL süreci başarıyla tamamlandı ({duration:.2f} sn)")
        else:
            logging.error(f"ETL hata kodu {result.returncode}: {result.stderr}")
            print(f"ETL hata: {result.stderr}")

    except Exception as e:
        logging.exception(f"Scheduler çalıştırma hatası: {e}")
        print(f"Scheduler hatası: {e}")

# -------------------------------------------------------------------
# SCHEDULER CONFIG
# -------------------------------------------------------------------
def start_scheduler():
    """ETL zamanlayıcısını başlatır."""
    print("Scheduler başlatıldı. ETL her gün saat 09:00'da çalışacak.")
    logging.info("Scheduler başlatıldı. ETL her gün saat 09:00'da çalışacak.")

    # Günlük çalışma
    schedule.every().day.at("09:00").do(run_etl)

    # Test için hemen çalıştır
    #run_etl()

    while True:
        schedule.run_pending()
        time.sleep(30)

# -------------------------------------------------------------------
# MAIN ENTRY POINT
# -------------------------------------------------------------------
if __name__ == "__main__":
    try:
        start_scheduler()
    except KeyboardInterrupt:
        print("\nScheduler manuel olarak durduruldu.")
        logging.warning("Scheduler manuel olarak durduruldu.")
    except Exception as e:
        logging.exception(f"Scheduler hata ile sonlandı: {e}")
