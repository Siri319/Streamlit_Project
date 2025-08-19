# app.py
import sqlite3
from datetime import date
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt



from sqlfolder.analysis import (
    providers_per_city, receivers_per_city, top_provider_type, provider_contacts,
    top_receivers, total_food_quantity, top_city_listings,
    claims_per_food, top_successful_provider, claim_status_percentage,
    avg_claim_per_receiver, top_claimed_meal, total_donated_by_provider,
    expired_food_items
)

# ---------- CONFIG ----------
DB_PATH = r"C:\Users\HP\OneDrive\Documents\Streamlit Project\foodwaste_management_system\sqlfolder\foodwaste.db"
st.set_page_config(page_title="Local Food Wastage Management System", layout="wide")

# ---------- DB HELPERS ----------
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def run_query_df(query: str, params: tuple = ()):
    with get_conn() as conn:
        return pd.read_sql_query(query, conn, params=params)

def run_execute(query: str, params: tuple = ()):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        conn.commit()

# ---------- SMALL HELPERS ----------
def df_lower_cols(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with lowercase column names."""
    if df is None or df.empty:
        return df
    df = df.copy()
    df.columns = df.columns.str.lower()
    return df

def get_df_lower(query: str, params: tuple = ()):
    """Run a query and normalize column names to lowercase."""
    return df_lower_cols(run_query_df(query, params))


# ---------- CRUD FUNCTIONS ----------
def next_food_id():
    df = run_query_df("SELECT IFNULL(MAX(food_id), 0) + 1 AS next_id FROM food_listings;")
    return int(df.iloc[0]["next_id"])

def get_providers_df():
    return run_query_df("SELECT provider_id, name, type, city, contact FROM providers ORDER BY name;")

def get_food_listings_df(city=None, provider=None, food_type=None, meal_type=None):
    q = "SELECT * FROM food_listings WHERE 1=1"
    params = []
    if city:       q += " AND location = ?";      params.append(city)
    if provider:   q += " AND provider_id = ?";   params.append(provider)
    if food_type:  q += " AND food_type = ?";     params.append(food_type)
    if meal_type:  q += " AND meal_type = ?";     params.append(meal_type)
    q += " ORDER BY expiry_date ASC;"
    return run_query_df(q, tuple(params))

def add_food_listing_row(food_name, quantity, expiry_date, provider_id, provider_type,
                         location, food_type, meal_type):
    fid = next_food_id()
    run_execute("""
        INSERT INTO food_listings
        (food_id, food_name, quantity, expiry_date, provider_id, provider_type, location, food_type, meal_type)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
    """, (fid, food_name, int(quantity), str(expiry_date), int(provider_id), provider_type, location, food_type, meal_type))
    return fid

def update_food_quantity(food_id, new_qty):
    run_execute("UPDATE food_listings SET quantity = ? WHERE food_id = ?;", (int(new_qty), int(food_id)))

def delete_food(food_id):
    run_execute("DELETE FROM food_listings WHERE food_id = ?;", (int(food_id),))

# ---------- UI ----------
st.title("🍲 Local Food Wastage Management System")

page = st.sidebar.radio(
    "Navigate",
    ["Home", "Browse Listings", "Analysis Dashboard" ,"Manage Listings","Analytics & Reports", "Claim Food","Contacts"]
)

# -------------------------------- HOME --------------------------------
if page == "Home":
    st.markdown("""
    **Goal:** connect surplus food providers with receivers, reduce waste, and learn from trends.  
    Use the sidebar to navigate:
    - **Browse Listings**: Filter by city/provider/food type and see what's available.
    - **Analysis Dashboard**: Key KPIs & charts powered by SQL.
    - **Manage Listings**: Add, update, or delete food items (CRUD).
    - **Contacts**: Find providers & receivers quickly.
    """)
    st.info("Database: `foodwaste.db` | Data from your cleaned CSVs.")

# ---------------------------- BROWSE LISTINGS --------------------------
elif page == "Browse Listings":
    st.subheader("🔎 Browse & Filter Food Listings")

    base_df = run_query_df("SELECT * FROM food_listings;")

    # Normalize all column names to lowercase for consistency
    base_df.columns = base_df.columns.str.lower()

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        if "city" in base_df.columns:
            city = st.selectbox("City", [""] + sorted(base_df["city"].dropna().unique().tolist()))
        else:
            st.warning("⚠ City based searches are considered null and void")
            city = None
    with col2:
        provider_ids = sorted(base_df["provider_id"].dropna().unique().tolist()) if "provider_id" in base_df.columns else []
        provider = st.selectbox("Provider ID", [""] + [int(x) for x in provider_ids]) if provider_ids else None
    with col3:
        if "food_type" in base_df.columns:
            food_type = st.selectbox("Food Type", [""] + sorted(base_df["food_type"].dropna().unique().tolist()))
        else:
            food_type = None
    with col4:
        if "meal_type" in base_df.columns:
            meal_type = st.selectbox("Meal Type", [""] + sorted(base_df["meal_type"].dropna().unique().tolist()))
        else:
            meal_type = None

    # Apply filters safely
    filtered = get_food_listings_df(
        city=city or None,
        provider=provider or None,
        food_type=food_type or None,
        meal_type=meal_type or None
    )

    st.caption(f"{len(filtered)} listing(s) found")
    st.dataframe(filtered, use_container_width=True)

    st.markdown("#### Soonest Expiring (next 10)")
    soon = filtered.copy()
    if not soon.empty and "expiry_date" in soon.columns:
        soon["expiry_date"] = pd.to_datetime(soon["expiry_date"], errors="coerce")
        soon = soon.sort_values("expiry_date").head(10)
    st.dataframe(soon, use_container_width=True)

    st.markdown("### ⚠️ Urgent: Expiring Soon")

    alerts = base_df.copy()
    if "expiry_date" in alerts.columns:
        alerts["expiry_date"] = pd.to_datetime(alerts["expiry_date"], errors="coerce")
        soon_expiring = alerts[alerts["expiry_date"] <= (pd.Timestamp.today() + pd.Timedelta(days=2))]
        st.dataframe(soon_expiring, use_container_width=True)

        if soon_expiring.empty:
            st.success("No urgent expirations 🚀")


# --------------------------- ANALYSIS DASHBOARD ------------------------
elif page == "Analysis Dashboard":
    st.subheader("📊 Analysis & Insights")

    # Top row KPIs
    c1, c2, c3 = st.columns(3)
    with c1:
        df_qty = total_food_quantity()
        st.metric("Total Quantity Available", int(df_qty.iloc[0,0]) if not df_qty.empty else 0)
    with c2:
        df_cities = run_query_df("SELECT COUNT(DISTINCT location) AS cities FROM food_listings;")
        st.metric("Cities with Listings", int(df_cities.iloc[0,0]) if not df_cities.empty else 0)
    with c3:
        df_claims = run_query_df("SELECT COUNT(*) AS claims FROM claims;")
        st.metric("Total Claims", int(df_claims.iloc[0,0]) if not df_claims.empty else 0)

    st.divider()

    # Providers per city (bar)
    st.markdown("#### Providers per City")
    df_ppc = providers_per_city()
    df_ppc.rename(columns={"City": "city"}, inplace=True)

# Show only top 10 cities
    df_ppc = df_ppc.sort_values("provider_count", ascending=False).head(10)

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.bar(df_ppc["city"], df_ppc["provider_count"])
    ax.set_xlabel("City")
    ax.set_ylabel("Providers")
    ax.set_title("Top 10 Cities with Most Providers")
    plt.xticks(rotation=45, ha="right")
    st.pyplot(fig)


    # Claim status distribution (pie)
    st.markdown("#### Claim Status %")
    df_status = claim_status_percentage()
    st.dataframe(df_status, use_container_width=True)
    if not df_status.empty:
        fig2, ax2 = plt.subplots()
        df_status = claim_status_percentage()
        df_status.columns = df_status.columns.str.lower()   # normalize all column names
        fig2, ax2 = plt.subplots(figsize=(3, 3))  
        ax2.pie(df_status["percentage"], labels=df_status["status"], autopct="%1.1f%%")

        ax2.pie(df_status["percentage"], labels=df_status["status"], autopct="%1.1f%%")
        ax2.set_title("Claims by Status")
        st.pyplot(fig2)

   

# ---------------------------- MANAGE LISTINGS --------------------------
elif page == "Manage Listings":
    st.subheader("🛠 Manage Food Listings (CRUD)")
    tab_add, tab_update, tab_delete, tab_view = st.tabs(["Add", "Update Qty", "Delete", "View All"])

    # ============================
    # TAB: ADD LISTING
    # ============================
    with tab_add:
        prov_df = get_providers_df()
        st.write("DEBUG: Providers DF →", prov_df.head())  # check structure

        prov_map = {}
        if not prov_df.empty:
            # Find the id and name columns dynamically
            id_col = next((c for c in prov_df.columns if "id" in c.lower()), None)
            name_col = next((c for c in prov_df.columns if "name" in c.lower()), None)

            if id_col:
                if name_col:
                    prov_map = {f'{row[name_col]} (#{row[id_col]})': row[id_col] for _, row in prov_df.iterrows()}
                else:
                    prov_map = {f'Provider #{row[id_col]}': row[id_col] for _, row in prov_df.iterrows()}

        prov_choice = st.selectbox("Provider", list(prov_map.keys())) if prov_map else None
        provider_id = prov_map.get(prov_choice) if prov_choice else None

        col1, col2 = st.columns(2)
        with col1:
            food_name = st.text_input("Food Name")
            quantity = st.number_input("Quantity", min_value=1, step=1, value=10)
            expiry_date = st.date_input("Expiry Date", min_value=date.today())
            meal_type = st.selectbox("Meal Type", ["breakfast", "lunch", "dinner", "snacks"])
        with col2:
            provider_type = st.text_input("Provider Type (e.g., restaurant)")
            location = st.text_input("City / Location")
            food_type = st.selectbox("Food Type", ["vegetarian", "non-vegetarian", "vegan", "other"])

        if st.button("➕ Add Listing", use_container_width=True, type="primary", disabled=(provider_id is None)):
            fid = add_food_listing_row(
                food_name, quantity, expiry_date,
                provider_id, provider_type, location, food_type, meal_type
            )
            st.success(f"Added listing #{fid} for {food_name}")

    # ============================
    # TAB: UPDATE QUANTITY
    # ============================
    with tab_update:
        df_all = run_query_df("SELECT food_id, food_name, quantity FROM food_listings ORDER BY food_id;")
        st.dataframe(df_all, use_container_width=True, height=240)
        food_id = st.number_input("Food ID", min_value=1, step=1)
        new_qty = st.number_input("New Quantity", min_value=1, step=1)
        if st.button("📝 Update Quantity"):
            update_food_quantity(food_id, new_qty)
            st.success(f"Updated food_id {food_id} to quantity {new_qty}")

    # ============================
    # TAB: DELETE LISTING
    # ============================
    with tab_delete:
        df_all2 = run_query_df("SELECT food_id, food_name, expiry_date FROM food_listings ORDER BY food_id;")
        st.dataframe(df_all2, use_container_width=True, height=240)
        del_id = st.number_input("Food ID to delete", min_value=1, step=1)
        if st.button("🗑️ Delete Listing"):
            delete_food(del_id)
            st.warning(f"Deleted food_id {del_id}")

    # ============================
    # TAB: VIEW ALL LISTINGS
    # ============================
    with tab_view:
        st.dataframe(get_food_listings_df(), use_container_width=True)


# ------------------------------- CONTACTS ------------------------------
# ----------------- CONTACTS PAGE -----------------
# ----------------- CONTACTS PAGE -----------------
elif page == "Contacts":
    st.subheader("📞 Provider Contacts")

    # Load providers table
    prov_df = run_query_df("SELECT * FROM providers;")
    prov_df.columns = prov_df.columns.str.lower()

    if prov_df.empty:
        st.warning("⚠️ No providers found in database.")
    else:
        # Detect location column (city/location)
        loc_col = next((c for c in prov_df.columns if "city" in c or "location" in c), None)

        # 🔍 Search by provider name
        search_name = st.text_input("Search Provider by Name").strip().lower()
        if search_name:
            prov_df = prov_df[prov_df["name"].str.lower().str.contains(search_name, na=False)]

        # 📍 Filter by city/location
        if loc_col:
            cities = prov_df[loc_col].dropna().unique().tolist()
            selected_city = st.selectbox("Filter by City/Location", ["All"] + cities)
            if selected_city != "All":
                prov_df = prov_df[prov_df[loc_col] == selected_city]

        # 📊 Summary chart (providers per city)
        # 📊 Summary chart (providers per city)
        # 📊 Summary chart (providers per city)
        if loc_col and not prov_df.empty:
            city_counts = prov_df.copy()

            # ✅ Handle missing city values
            city_counts[loc_col] = city_counts[loc_col].fillna("Unknown")
            city_counts[loc_col] = city_counts[loc_col].replace("", "Unknown")

            city_counts = city_counts.groupby(loc_col).size().reset_index(name="count")
            city_counts = city_counts.sort_values("count", ascending=False)

            # ✅ Show only top 10 cities
            top_n = 10
            city_counts = city_counts.head(top_n)

            fig, ax = plt.subplots(figsize=(8, 5))  # bigger chart
            ax.bar(city_counts[loc_col], city_counts["count"], color="skyblue")

            ax.set_xlabel("City / Location")
            ax.set_ylabel("Number of Providers")
            ax.set_title(f"Top {top_n} Cities by Provider Count")
            ax.tick_params(axis="x", rotation=45)

            st.pyplot(fig)



        # 📋 Display provider table
        display_cols = [c for c in ["provider_id", "name", "type", "contact", loc_col] if c in prov_df.columns]
        st.dataframe(prov_df[display_cols], use_container_width=True)

        # 📞 Show contacts in a friendly format
        st.subheader("Contact Directory")
        for _, row in prov_df.iterrows():
            contact = row.get("contact", "")
            prov_name = row.get("name", f"Provider #{row.get('provider_id', '?')}")
            city_val = row.get(loc_col, "Unknown") if loc_col else "Unknown"

            # Make contact clickable if email/phone
            if "@" in str(contact):
                contact_display = f"[{contact}](mailto:{contact})"
            elif str(contact).replace("+", "").replace("-", "").isdigit():
                contact_display = f"[{contact}](tel:{contact})"
            else:
                contact_display = str(contact)

            st.markdown(f"- **{prov_name}** ({city_val}) → {contact_display}")
#----------------claim food page
elif page == "Claim Food":
    st.subheader("🛒 Claim Food Listings")

    listings = run_query_df("""
        SELECT food_id, food_name, quantity, expiry_date 
        FROM food_listings 
        WHERE quantity > 0 
        ORDER BY expiry_date;
    """)
    st.dataframe(listings, use_container_width=True, height=250)

    food_id = st.number_input("Enter Food ID to claim", min_value=1, step=1)
    claim_qty = st.number_input("Quantity to claim", min_value=1, step=1)
    ngo_name = st.text_input("Your NGO / Name")

    if st.button("✅ Claim Food", type="primary"):
        # Fetch current qty
        current = run_query_df(f"SELECT quantity FROM food_listings WHERE food_id = {food_id};")
        if not current.empty:
            current_qty = current.iloc[0]["quantity"]
            if claim_qty <= current_qty:
                update_food_quantity(food_id, current_qty - claim_qty)
                st.success(f"{ngo_name} claimed {claim_qty} unit(s) from listing #{food_id}")
            else:
                st.error("Not enough quantity available.")

#-----------------analytics and report---------------------------
elif page == "Analytics & Reports":
    st.subheader("📊 Analytics & Reports")

    # Load tables safely (all col names -> lowercase)
    listings = get_df_lower("SELECT * FROM food_listings;")
    claims   = get_df_lower("SELECT * FROM claims;")
    providers = get_df_lower("SELECT * FROM providers;")

    # --- KPIs row ---
    c1, c2, c3, c4 = st.columns(4)

    # total available quantity (from listings)
    if not listings.empty and "quantity" in listings.columns:
        total_qty = int(listings["quantity"].fillna(0).sum())
    else:
        total_qty = 0
    c1.metric("Total Quantity Available", total_qty)

    # total claims
    total_claims = int(claims.shape[0]) if not claims.empty else 0
    c2.metric("Total Claims", total_claims)

    # claim success rate
    success_rate = 0.0
    if not claims.empty and "status" in claims.columns:
        total_rows = len(claims)
        completed = (claims["status"].str.lower() == "completed").sum()
        if total_rows > 0:
            success_rate = round(100.0 * completed / total_rows, 1)
    c3.metric("Claim Success Rate", f"{success_rate}%")

    # unique providers count
    prov_count = int(providers["provider_id"].nunique()) if (not providers.empty and "provider_id" in providers.columns) else 0
    c4.metric("Providers Registered", prov_count)

    st.divider()

    # --- Food type distribution (pie) ---
    st.markdown("#### 🥗 Food Type Distribution")
    if not listings.empty and "food_type" in listings.columns:
        type_counts = listings["food_type"].fillna("unknown").value_counts().reset_index()
        type_counts.columns = ["food_type", "count"]
        st.dataframe(type_counts, use_container_width=True, height=240)

        if not type_counts.empty:
            fig, ax = plt.subplots(figsize=(4, 4))
            ax.pie(type_counts["count"], labels=type_counts["food_type"], autopct="%1.1f%%", startangle=90)
            ax.set_title("Food Type Share")
            st.pyplot(fig)
    else:
        st.info("No 'food_type' column in food_listings or no data.")

    st.divider()

    # --- Top providers by total quantity donated (bar) ---
    st.markdown("#### 🏅 Top Providers by Donated Quantity")
    if not listings.empty and "provider_id" in listings.columns and "quantity" in listings.columns:
        top_prov = listings.groupby("provider_id", as_index=False)["quantity"].sum().sort_values("quantity", ascending=False).head(10)
        # Try to attach provider names if available
        if not providers.empty and "provider_id" in providers.columns and "name" in providers.columns:
            top_prov = top_prov.merge(providers[["provider_id", "name"]], on="provider_id", how="left")
            label_col = "name"
        else:
            label_col = "provider_id"

        st.dataframe(top_prov[[label_col, "quantity"]], use_container_width=True)

        if not top_prov.empty:
            fig2, ax2 = plt.subplots(figsize=(8, 4))
            ax2.bar(top_prov[label_col].astype(str), top_prov["quantity"])
            ax2.set_xlabel("Provider")
            ax2.set_ylabel("Total Quantity")
            ax2.set_title("Top 10 Providers by Donated Quantity")
            ax2.tick_params(axis="x", rotation=45)
            st.pyplot(fig2)
    else:
        st.info("Not enough data to compute top providers.")

    st.divider()

    # --- Expiry trend (listings by expiry_date) ---
    st.markdown("#### ⏳ Listings by Expiry Date (next 30 days)")
    if not listings.empty and "expiry_date" in listings.columns:
        tmp = listings.copy()
        tmp["expiry_date"] = pd.to_datetime(tmp["expiry_date"], errors="coerce")
        win = pd.Timestamp.today() + pd.Timedelta(days=30)
        tmp = tmp[tmp["expiry_date"].between(pd.Timestamp.today().normalize(), win)]
        daily = tmp.groupby(tmp["expiry_date"].dt.date).size().reset_index(name="count").sort_values("expiry_date")

        st.dataframe(daily, use_container_width=True, height=240)

        if not daily.empty:
            fig3, ax3 = plt.subplots(figsize=(8, 3.5))
            ax3.bar(daily["expiry_date"].astype(str), daily["count"])
            ax3.set_xlabel("Expiry Date")
            ax3.set_ylabel("Listings")
            ax3.set_title("Listings Expiring in Next 30 Days")
            ax3.tick_params(axis="x", rotation=45)
            st.pyplot(fig3)
    else:
        st.info("No 'expiry_date' in listings or no data to show.")

    st.divider()

    # --- Export reports ---
    st.markdown("#### 📥 Export Data")
    colA, colB, colC = st.columns(3)
    with colA:
        if not listings.empty:
            st.download_button("Download Listings CSV", data=listings.to_csv(index=False).encode("utf-8"), file_name="listings.csv", mime="text/csv")
    with colB:
        if not claims.empty:
            st.download_button("Download Claims CSV", data=claims.to_csv(index=False).encode("utf-8"), file_name="claims.csv", mime="text/csv")
    with colC:
        if not providers.empty:
            st.download_button("Download Providers CSV", data=providers.to_csv(index=False).encode("utf-8"), file_name="providers.csv", mime="text/csv")


