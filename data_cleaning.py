#Loading csv values
import pandas as pd

providers = pd.read_csv(r"C:\Users\HP\OneDrive\Documents\Streamlit Project\foodwaste_management_system\data\providers_data.csv")
receivers = pd.read_csv(r"C:\Users\HP\OneDrive\Documents\Streamlit Project\foodwaste_management_system\data\receivers_data.csv")
food_listings = pd.read_csv(r"C:\Users\HP\OneDrive\Documents\Streamlit Project\foodwaste_management_system\data\food_listings_data.csv")
claims = pd.read_csv(r"C:\Users\HP\OneDrive\Documents\Streamlit Project\foodwaste_management_system\data\claims_data.csv")

print("Providers:\n", providers.head())
print("Receivers:\n", receivers.head())
print("Food Listings:\n", food_listings.head())
print("Claims:\n", claims.head())


#Check for Missing Values & Duplicates
print("-------------------------------------------------------------------------------------------")
print(providers.isnull().sum())
print("-------------------------")
print(receivers.isnull().sum())
print("-------------------------")
print(food_listings.isnull().sum())
print("-------------------------")
print(claims.isnull().sum())
print("-------------------------")

providers.drop_duplicates(inplace=True)
receivers.drop_duplicates(inplace=True)
food_listings.drop_duplicates(inplace=True)
claims.drop_duplicates(inplace=True)

#fixing data types - convert date columns
food_listings['Expiry_Date'] = pd.to_datetime(food_listings['Expiry_Date'],errors="coerce")
claims['Timestamp'] = pd.to_datetime(claims['Timestamp'],errors='coerce')

#converting quantity to integer of not already
food_listings['Quantity'] = pd.to_numeric(food_listings['Quantity'],errors='coerce').fillna(0).astype(int)

#saving cleaned data

receivers.to_csv(r"data\receivers_clean.csv", index=False)
food_listings.to_csv(r"data\food_listings_clean.csv", index=False)
claims.to_csv(r"data\claims_clean.csv", index=False)
print("Cleaned CSVs saved.")