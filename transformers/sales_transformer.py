import pandas as pd
import logging

logging.basicConfig(
    filename="logs/transform_sales.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# ---------------------------------------------------------------------
# 🧩 1. CUSTOMER DIMENSION
# ---------------------------------------------------------------------
def transform_customers(retail_sales_df):
    """ retail_sales_dataset.csv → dim_customer """
    df = retail_sales_df.copy()
    df.columns = df.columns.str.strip().str.replace(" ", "_")

    df = df[["Customer_ID", "Gender", "Age"]].drop_duplicates().reset_index(drop=True)
    df["Gender"] = df["Gender"].astype(str).str.title()

    df["customer_code"] = df["Customer_ID"].astype(str)
    df["customer_id"] = df.index + 1

    df.rename(columns={
        "Gender": "gender",
        "Age": "age"
    }, inplace=True)

    logging.info(f"{len(df)} müşteri kaydı oluşturuldu.")
    print(f"✅ dim_customer oluşturuldu ({len(df)} kayıt).")
    return df


# ---------------------------------------------------------------------
# 🧩 2. PRODUCT DIMENSION
# ---------------------------------------------------------------------
def transform_products(scanner_df):
    """ scanner_data.csv → dim_product """
    df = scanner_df.copy()
    df.columns = df.columns.str.strip().str.replace(" ", "_")

    df = df[["SKU_Category", "SKU", "Sales_Amount"]].drop_duplicates().reset_index(drop=True)
    df.rename(columns={
        "SKU_Category": "category",
        "SKU": "product_name",
        "Sales_Amount": "price"
    }, inplace=True)

    df["category"] = df["category"].astype(str).str.title()
    df["product_name"] = df["product_name"].astype(str).str.upper()
    df["price"] = pd.to_numeric(df["price"], errors="coerce").fillna(0)

    df["product_id"] = df.index + 1
    logging.info(f"{len(df)} ürün kaydı hazırlandı.")
    print(f"✅ dim_product oluşturuldu ({len(df)} kayıt).")
    return df


# ---------------------------------------------------------------------
# 🧩 3. STORE DIMENSION
# ---------------------------------------------------------------------
def transform_stores(transactions_df):
    """ Retail_Transactions_Dataset.csv → dim_store """
    df = transactions_df.copy()
    df.columns = df.columns.str.strip().str.replace(" ", "_")

    df = df[["City", "Store_Type"]].drop_duplicates().reset_index(drop=True)
    df["City"] = df["City"].astype(str).str.title()
    df["Store_Type"] = df["Store_Type"].astype(str).str.title()
    df["store_id"] = df.index + 1

    df.rename(columns={"City": "city", "Store_Type": "store_type"}, inplace=True)

    logging.info(f"{len(df)} mağaza kaydı oluşturuldu.")
    print(f"✅ dim_store oluşturuldu ({len(df)} kayıt).")
    return df


# ---------------------------------------------------------------------
# 🧩 4. FACT TABLE
# ---------------------------------------------------------------------
def transform_fact_sales(retail_sales_df, transactions_df, scanner_df):
    """ retail_sales + transactions + scanner → fact_sale (FK'li) """
    sales = retail_sales_df.copy()
    sales.columns = sales.columns.str.strip().str.replace(" ", "_")

    transactions_df.columns = transactions_df.columns.str.strip().str.replace(" ", "_")
    scanner_df.columns = scanner_df.columns.str.strip().str.replace(" ", "_")

    # Quantity & Total
    qty_col = next((c for c in ["Quantity", "Total_Items"] if c in sales.columns), None)
    total_col = next((c for c in ["Total_Amount", "Total_Cost", "Sales_Amount"] if c in sales.columns), None)
    if not qty_col:
        raise KeyError("Quantity kolonu bulunamadı.")

    # Tarih
    date_col = next((c for c in ["Date", "TransactionDate"] if c in sales.columns), None)
    sales[date_col] = pd.to_datetime(sales[date_col], errors="coerce")
    sales["date_id"] = sales[date_col].dt.strftime("%Y%m%d").astype(float)

    # Ürün
    product_col = next((c for c in ["Product_Category", "Product", "SKU"] if c in sales.columns), None)

    # FK Lookup
    product_lookup = scanner_df[["SKU_Category"]].drop_duplicates().reset_index(drop=True)
    product_lookup["product_id"] = product_lookup.index + 1
    sales = sales.merge(product_lookup, left_on=product_col, right_on="SKU_Category", how="left")

    store_lookup = transactions_df[["City", "Store_Type"]].drop_duplicates().reset_index(drop=True)
    store_lookup["store_id"] = store_lookup.index + 1
    sales["store_id"] = (sales.index % len(store_lookup)) + 1

    # Customer normalizasyonu
    sales["customer_id"] = sales.index + 1

    # Total hesapla
    sales["quantity"] = pd.to_numeric(sales[qty_col], errors="coerce").fillna(0)
    sales["total_amount"] = pd.to_numeric(sales[total_col], errors="coerce").fillna(0)

    fact = sales[["customer_id", "product_id", "store_id", "quantity", "total_amount", "date_id"]].copy()
    fact["sale_id"] = fact.index + 1
    fact = fact[["sale_id", "customer_id", "product_id", "store_id", "quantity", "total_amount", "date_id"]]

    logging.info(f"{len(fact)} satış kaydı dönüştürüldü (fact_sale).")
    print(f"✅ fact_sale oluşturuldu ({len(fact)} kayıt).")
    return fact
