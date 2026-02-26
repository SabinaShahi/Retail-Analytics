import pandas as pd
import mysql.connector

conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="sabyna@8573",  # Change to your MySQL password
    database="retail_db"
)
cursor = conn.cursor()
print("Connected to database ✅")

print("\nReading Excel file...")
xl = pd.ExcelFile('retail_sales.xlsx')
stores_df       = xl.parse('Stores')
customers_df    = xl.parse('Customers')
products_df     = xl.parse('Products')
transactions_df = xl.parse('Transactions')
print("Excel file loaded ✅")

def clean(df):
    return df.where(pd.notnull(df), None)

stores_df       = clean(stores_df)
customers_df    = clean(customers_df)
products_df     = clean(products_df)
transactions_df = clean(transactions_df)

# Clear existing data
print("\nClearing old data...")
cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
cursor.execute("TRUNCATE TABLE transactions")
cursor.execute("TRUNCATE TABLE customers")
cursor.execute("TRUNCATE TABLE products")
cursor.execute("TRUNCATE TABLE stores")
cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
conn.commit()
print("Old data cleared ✅")

# Import Stores
print("\nImporting stores...")
for _, row in stores_df.iterrows():
    cursor.execute("""
        INSERT INTO stores (StoreID, StoreName, City, Region)
        VALUES (%s, %s, %s, %s)
    """, (str(row['StoreID']), str(row['StoreName']), str(row['City']), str(row['Region'])))
conn.commit()
print(f"  {len(stores_df)} stores imported ✅")

# Import Customers
print("Importing customers...")
for _, row in customers_df.iterrows():
    cursor.execute("""
        INSERT INTO customers
        (CustomerID, FirstName, LastName, Gender, BirthDate, City, JoinDate)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (
        str(row['CustomerID']),
        str(row['FirstName']),
        str(row['LastName']),
        str(row['Gender']),
        str(row['BirthDate'])[:10],
        str(row['City']),
        str(row['JoinDate'])[:10]
    ))
conn.commit()
print(f"  {len(customers_df)} customers imported ✅")

# Import Products
print("Importing products...")
for _, row in products_df.iterrows():
    cursor.execute("""
        INSERT INTO products
        (ProductID, ProductName, Category, SubCategory, UnitPrice, CostPrice)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (
        str(row['ProductID']),
        str(row['ProductName']),
        str(row['Category']),
        str(row['SubCategory']),
        float(row['UnitPrice']),
        float(row['CostPrice'])
    ))
conn.commit()
print(f"  {len(products_df)} products imported ✅")

# Import Transactions
print("Importing transactions...")
for _, row in transactions_df.iterrows():
    cursor.execute("""
        INSERT INTO transactions
        (TransactionID, Date, CustomerID, ProductID, StoreID,
         Quantity, Discount, PaymentMethod)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        str(row['TransactionID']),
        str(row['Date'])[:10],
        str(row['CustomerID']),
        str(row['ProductID']),
        str(row['StoreID']),
        int(row['Quantity']),
        float(row['Discount']),
        str(row['PaymentMethod'])
    ))
conn.commit()
print(f"  {len(transactions_df)} transactions imported ✅")

# Summary
cursor.execute("SELECT COUNT(*) FROM stores")
s = cursor.fetchone()[0]
cursor.execute("SELECT COUNT(*) FROM customers")
c = cursor.fetchone()[0]
cursor.execute("SELECT COUNT(*) FROM products")
p = cursor.fetchone()[0]
cursor.execute("SELECT COUNT(*) FROM transactions")
t = cursor.fetchone()[0]

print(f"""
Database Summary:
  Stores:       {s}
  Customers:    {c}
  Products:     {p}
  Transactions: {t}
""")

cursor.close()
conn.close()
print("Import complete! 🎉")
