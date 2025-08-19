import sqlite3
import pandas as pd
from datetime import date

DB_PATH = r"C:\Users\HP\OneDrive\Documents\Streamlit Project\foodwaste_management_system\sqlfolder\foodwaste.db"

def run_query(query, params=()):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df

# 1. Number of providers in each city
def providers_per_city():
    return run_query("""
        SELECT city, COUNT(*) as provider_count
        FROM providers
        GROUP BY city;
    """)

# 2. Number of receivers in each city
def receivers_per_city():
    return run_query("""
        SELECT city, COUNT(*) as receiver_count
        FROM receivers
        GROUP BY city;
    """)

# 3. Provider type contributing most food
def top_provider_type():
    return run_query("""
        SELECT provider_type, SUM(quantity) as total_quantity
        FROM food_listings
        GROUP BY provider_type
        ORDER BY total_quantity DESC
        LIMIT 1;
    """)

# 4. Contact info of providers in a city
def provider_contacts():
    return run_query("""
        SELECT name, contact
        FROM providers
        GROUP BY city;
    """)

# 5. Receivers who claimed the most food
def top_receivers():
    return run_query("""
        SELECT r.name, COUNT(c.claim_id) as claims_count
        FROM receivers r
        JOIN claims c ON r.receiver_id = c.receiver_id
        GROUP BY r.name
        ORDER BY claims_count DESC
        LIMIT 5;
    """)

# 6. Total quantity of food available
def total_food_quantity():
    return run_query("""
        SELECT SUM(quantity) as total_quantity
        FROM food_listings;
    """)

# 7. City with the highest number of food listings
def top_city_listings():
    return run_query("""
        SELECT location, COUNT(*) as listings
        FROM food_listings
        GROUP BY location
        ORDER BY listings DESC
        LIMIT 1;
    """)

# 8. Most common food types
def common_food_type():
    return run_query("""
        SELECT food_type, COUNT(*) as counts
        FROM food_listings
        GROUP BY food_type
        ORDER BY counts DESC;
    """)

# 9. Claims per food items
def claims_per_food():
    return run_query("""
        SELECT f.food_name, COUNT(c.claim_id) as claims_count
        FROM food_listings f
        JOIN claims c ON f.food_id = c.food_id
        GROUP BY f.food_name;
    """)

# 10. Provider with most successful claims
def top_successful_provider():
    return run_query("""
        SELECT p.name, COUNT(c.claim_id) as successful_claims
        FROM providers p
        JOIN food_listings f ON p.provider_id = f.provider_id
        JOIN claims c ON f.food_id = c.food_id
        WHERE c.status = 'Completed'
        GROUP BY p.name
        ORDER BY successful_claims DESC
        LIMIT 1;
    """)

# 11. Percentage of claim statuses
def claim_status_percentage():
    return run_query("""
        SELECT status, 
        COUNT(*) * 100.0 / (SELECT COUNT(*) FROM claims) AS percentage
        FROM claims
        GROUP BY status;
    """)

# 12. Average quantity claimed per receiver
def avg_claim_per_receiver():
    return run_query("""
        SELECT r.name, AVG(f.quantity) AS avg_quantity
        FROM receivers r
        JOIN claims c ON r.receiver_id = c.receiver_id
        JOIN food_listings f ON c.food_id = f.food_id
        GROUP BY r.name;
    """)

# 13. Most claimed meal type
def top_claimed_meal():
    return run_query("""
        SELECT meal_Type, COUNT(*) AS claim_Count
        FROM food_Listings f
        JOIN claims c ON f.food_ID = c.food_ID
        GROUP BY meal_Type
        ORDER BY claim_count DESC
        LIMIT 1;
    """)

# 14. Total quantity donated by each provider
def total_donated_by_provider():
    return run_query("""
        SELECT p.name, SUM(f.quantity) AS total_donated
        FROM providers p
        JOIN food_listings f ON p.provider_id = f.provider_id
        GROUP BY p.name
        ORDER BY total_donated DESC;
    """)

# 15. Expired food items (for waste tracking)
def expired_food_items(today_date=None):
    if today_date is None:
        today_date = date.today()
    return run_query("""
        SELECT food_name, expiry_date, quantity
        FROM food_listings
        WHERE expiry_date < ?;
    """, (today_date,))

# -------------------------------
# Debug mode: only runs if file is executed directly
# -------------------------------
if __name__ == "__main__":
    queries = [
        ("Providers per city", providers_per_city),
        ("Receivers per city", receivers_per_city),
        ("Top provider type", top_provider_type),
        ("Provider contacts", provider_contacts),
        ("Top receivers", top_receivers),
        ("Total food quantity", total_food_quantity),
        ("Top city listings", top_city_listings),
        ("Common food type", common_food_type),
        ("Claims per food", claims_per_food),
        ("Top successful provider", top_successful_provider),
        ("Claim status percentage", claim_status_percentage),
        ("Avg claim per receiver", avg_claim_per_receiver),
        ("Top claimed meal", top_claimed_meal),
        ("Total donated by provider", total_donated_by_provider),
        ("Expired food items", expired_food_items),
    ]
    
    for title, func in queries:
        print(f"--- {title} ---")
        print(func())
        print("-" * 50)
