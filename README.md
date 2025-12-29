# 🧩 Kaggle Retail ETL Data Warehouse Pipeline  

**by Meriç Beşer**  

Bu proje, gerçek bir veri ambarı (Data Warehouse) ortamını simüle eden uçtan uca bir **ETL (Extract – Transform – Load)** sürecidir.  
Python, PostgreSQL, pandas, SQLAlchemy ve schedule kullanılarak tam entegre bir veri akışı, kalite kontrol, audit logging ve incremental yükleme sistemi tasarlanmıştır.  

---

## 📘 Proje Özeti  

Bu ETL pipeline, Kaggle perakende satış verilerini kullanarak bir **Data Warehouse mimarisi** kurar.  
Tüm veri akışı otomatik, denetlenebilir ve genişletilebilir yapıdadır.  

**Aşamalar:**
1. **Extract** – CSV dosyalarından veri okuma (otomatik encoding/delimiter tespiti)  
2. **Transform** – Boyut (dim) ve fact tablolarının oluşturulması  
3. **Load** – PostgreSQL’e full veya incremental yükleme  
4. **Data Quality** – Boş, negatif veya geçersiz kayıtların tespiti  
5. **Audit & Logging** – Her tablo için detaylı yükleme istatistikleri  

---

## ⚙️ Teknolojiler  

| Bileşen | Açıklama |
|---------|-----------|
| **Dil** | Python 3.11 |
| **Veritabanı** | PostgreSQL |
| **Kütüphaneler** | pandas, SQLAlchemy, psycopg2, schedule, chardet |
| **Veri Kaynağı** | Kaggle Retail Datasets |
| **Mimari Dizin** | `/data/raw`, `/logs`, `/transformers`, `/loaders`, `/quality` |

---

## 🧠 Mimari Akış  

```
Extract → Transform → Load → Audit → Data Quality → Power BI
```

📂 **Proje Yapısı:**
```
PyFlowETL/
│
├── extractors/
│   └── csv_extractor.py
├── transformers/
│   ├── sales_transformer.py
│   └── date_transformer.py
├── loaders/
│   └── data_loader.py
├── quality/
│   ├── audit_logger.py
│   └── dq_validator.py
├── config/
│   └── db_config.json
├── main.py
└── logs/
```

---

## 🧾 Boyut (Dim) ve Fact Tablolar  

| Tablo | Kaynak | Açıklama |
|--------|--------|-----------|
| **dim_customer** | retail_sales_dataset.csv | Müşteri bilgileri |
| **dim_product** | scanner_data.csv | Ürün bilgileri |
| **dim_store** | retail_transactions_dataset.csv | Mağaza bilgileri |
| **dim_date** | create_date_dimension() | Tarih boyutu |
| **fact_sale** | Üç veri kaynağının birleşimi | Satış işlemleri (FK ilişkili) |

---

## 🧩 Veri Kalitesi ve Audit Özellikleri  

✅ **Data Quality Kontrolleri**  
- Boş değer tespiti  
- Negatif sayı kontrolü  
- Geçersiz tarih formatı  
- Reject edilen kayıtların CSV + SQL log kaydı  

✅ **Audit Logging**  
- `etl_audit_log` tablosuna yükleme istatistikleri yazılır  
- Süre, satır sayısı, hata mesajı, çalıştıran kullanıcı  

✅ **Reject Logging**  
- Hatalı kayıtlar `etl_reject_log` tablosuna JSON formatında kaydedilir  

---

## 🧭 Çalıştırma  

### 1️⃣ PostgreSQL bağlantı ayarlarını ekle  
`config/db_config.json` dosyasına:
```json
{
  "postgresql": {
    "user": "postgres",
    "password": "your_password",
    "host": "localhost",
    "port": 5432,
    "database": "retail_dw"
  }
}
```

### 2️⃣ ETL sürecini başlat  
```bash
python main.py
```

### 3️⃣ (Opsiyonel) Günlük otomatik ETL  
```bash
python etl_scheduler.py
```

---

## 📊 Power BI Entegrasyonu  

Power BI doğrudan PostgreSQL’e bağlanarak:  
- Satışlar (şehir / kategori bazlı)  
- Aylık gelir eğilimleri  
- En çok satan ürün & mağaza raporları  
oluşturulabilir.  

---

## 🧠 Öğrenme Odakları  

- ETL & Data Pipeline temelleri  
- Veri kalitesi ve denetim  
- Data Warehouse (Star Schema) mimarisi  
- Incremental Load stratejisi  
- Python + SQL entegrasyonu  

---

## 👤 Yazar  

**Meriç Beşer**  
📎 [LinkedIn Profilim](https://www.linkedin.com/in/meric-beser-24014b151/)  
💻 *“Veri ile anlam yaratmak sadece teknik değil, aynı zamanda yaratıcı bir süreçtir.”*  

---

# 🌍 ENGLISH VERSION

## 🧩 Kaggle Retail ETL Data Warehouse Pipeline  

**by Meriç Beşer**  

This project simulates a full **ETL (Extract – Transform – Load)** data warehouse environment.  
It implements a fully automated, auditable, and scalable ETL pipeline built with **Python**, **PostgreSQL**, **pandas**, and **SQLAlchemy**.  

---

## 📘 Overview  

This ETL pipeline integrates Kaggle retail sales datasets into a **data warehouse model**.  
The process is designed to be automated, reliable, and transparent.  

**Steps:**
1. **Extract** – Load data from CSV files (automatic encoding & delimiter detection)  
2. **Transform** – Build dimension and fact tables  
3. **Load** – Insert into PostgreSQL (Full or Incremental)  
4. **Data Quality** – Validate, reject invalid or missing records  
5. **Audit & Logging** – Track every ETL operation in audit tables  

---

## ⚙️ Technologies  

| Component | Description |
|------------|--------------|
| **Language** | Python 3.11 |
| **Database** | PostgreSQL |
| **Libraries** | pandas, SQLAlchemy, psycopg2, schedule, chardet |
| **Data Source** | Kaggle Retail Datasets |
| **Structure** | `/data/raw`, `/logs`, `/transformers`, `/loaders`, `/quality` |

---

## 🧠 Architecture  

```
Extract → Transform → Load → Audit → Data Quality → Power BI
```

📂 **Project Structure:**
```
PyFlowETL/
├── extractors/
├── transformers/
├── loaders/
├── quality/
├── config/
├── main.py
└── logs/
```

---

## 🧾 Data Model  

| Table | Source | Description |
|--------|--------|-------------|
| **dim_customer** | retail_sales_dataset.csv | Customer info |
| **dim_product** | scanner_data.csv | Product info |
| **dim_store** | retail_transactions_dataset.csv | Store info |
| **dim_date** | Generated | Date dimension |
| **fact_sale** | Combined sources | Sales facts (FK-linked) |

---

## ✅ Data Quality & Audit  

- Null & negative value checks  
- Invalid date validation  
- Reject logs saved in CSV + SQL  
- Audit logging in `etl_audit_log`  

---

## ⚙️ Run Instructions  

1️⃣ Update PostgreSQL credentials in `config/db_config.json`  
2️⃣ Run the ETL pipeline:  
```bash
python main.py
```
3️⃣ Optional daily automation:  
```bash
python etl_scheduler.py
```

---

## 📊 Power BI Integration  

You can directly connect Power BI to PostgreSQL for:  
- Sales by City / Product  
- Monthly Revenue Trends  
- Top Customers & Stores  

---

## 👤 Author  

**Meriç Beşer**  
📎 [LinkedIn Profile](https://www.linkedin.com/in/meric-beser-24014b151/)  
💻 *“Creating meaning from data is both technical and creative.”*  
