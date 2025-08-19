import sqlite3
import pandas as pd

DB_PATH = "foodwaste.db"

# -----------------------------
# Database Setup
# -----------------------------
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Create tables
cursor.execute(""" 
CREATE TABLE IF NOT EXISTS providers (
    provider_id INTEGER PRIMARY KEY,
    name TEXT,
    type TEXT,
    address TEXT,
    city TEXT,
    contact TEXT
);
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS receivers (
    receiver_id INTEGER PRIMARY KEY,
    name TEXT,
    type TEXT,
    city TEXT,
    contact TEXT
);
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS food_listings (
    food_id INTEGER PRIMARY KEY,
    food_name TEXT,
    quantity INTEGER,
    expiry_date DATE,
    provider_id INTEGER,
    provider_type TEXT,
    food_type TEXT,
    meal_type TEXT,
    FOREIGN KEY (provider_id) REFERENCES providers(provider_id)
);
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS claims (
    claim_id INTEGER PRIMARY KEY,
    food_id INTEGER,
    receiver_id INTEGER,
    status TEXT,
    timestamp DATETIME,
    FOREIGN KEY (food_id) REFERENCES food_listings(food_id),
    FOREIGN KEY (receiver_id) REFERENCES receivers(receiver_id)
);
""")

conn.commit()
print("Tables created successfully.")

# -----------------------------
# Load CSVs into DataFrames
# -----------------------------
providers = pd.read_csv(
    r"C:\Users\HP\OneDrive\Documents\Streamlit Project\foodwaste_management_system\data\providers_clean.csv"
)
receivers = pd.read_csv(
    r"C:\Users\HP\OneDrive\Documents\Streamlit Project\foodwaste_management_system\data\receivers_clean.csv"
)
food_listings = pd.read_csv(
    r"C:\Users\HP\OneDrive\Documents\Streamlit Project\foodwaste_management_system\data\food_listings_clean.csv"
)
claims = pd.read_csv(
    r"C:\Users\HP\OneDrive\Documents\Streamlit Project\foodwaste_management_system\data\claims_clean.csv"
)

# Drop location column if it exists in CSV
if "location" in food_listings.columns:
    food_listings.drop(columns=["location"], inplace=True)

# -----------------------------
# Load into SQLite (replace old data)
# -----------------------------
providers.to_sql("providers", conn, if_exists="replace", index=False)
receivers.to_sql("receivers", conn, if_exists="replace", index=False)
food_listings.to_sql("food_listings", conn, if_exists="replace", index=False)
claims.to_sql("claims", conn, if_exists="replace", index=False)

conn.commit()
print("Data loaded successfully.")

# -----------------------------
# CRUD Operations
# -----------------------------
def add_food_listings(food_data):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO food_listings
            (food_name, quantity, expiry_date, provider_id, provider_type, food_type, meal_type)
            VALUES (?,?,?,?,?,?,?)
        """, food_data)
        conn.commit()

def get_food_listings():
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query("SELECT * FROM food_listings", conn)

def update_food_quantity(food_id, new_qty):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE food_listings SET quantity = ? WHERE food_id = ?", (new_qty, food_id))
        conn.commit()

def delete_food(food_id):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM food_listings WHERE food_id = ?", (food_id,))
        conn.commit()
