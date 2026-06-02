# app.py - Advanced Logistics Portal with Automated Alert Generation Logic
import streamlit as st
import pandas as pd
import plotly.express as px
import sqlite3
from datetime import datetime

st.set_page_config(page_title="Global Logistics Portal", layout="wide")

# --- DATABASE CORE FUNCTIONS ---
def get_db_connection():
    """Establishes a connection to the local SQLite database file."""
    conn = sqlite3.connect("logistics.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes database schemas for transactional approvals and stock tracking."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS approvals (
            Request_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            Station TEXT NOT NULL,
            Item TEXT NOT NULL,
            Quantity INTEGER NOT NULL,
            Status TEXT NOT NULL,
            Timestamp TEXT,
            Modified_By TEXT
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            Item_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            Station TEXT NOT NULL,
            Item_Category TEXT NOT NULL,
            Item_Name TEXT NOT NULL,
            Current_Balance INTEGER NOT NULL,
            Minimum_Required INTEGER NOT NULL
        )
    """)
    conn.commit()
    
    cursor.execute("SELECT COUNT(*) FROM inventory")
    if cursor.fetchone()[0] == 0:
        seed_inventory = [
            ("JFK", "Luxury Assets", "Premium First-Class Kits", 1200, 1500),
            ("IAD", "In-Flight Services", "Standard Blankets", 4500, 4000),
            ("LHR", "Catering Equipment", "Rotable Trays", 8000, 7500),
            ("JFK", "Luxury Assets", "Designer Amenity Bags", 650, 500),
            ("ADD", "In-Flight Services", "Headsets", 5200, 6000)
        ]
        cursor.executemany("""
            INSERT INTO inventory (Station, Item_Category, Item_Name, Current_Balance, Minimum_Required) 
            VALUES (?, ?, ?, ?, ?)
        """, seed_inventory)
        conn.commit()
    conn.close()

init_db()

# --- INITIALIZE SESSION STATE FOR AUTHENTICATION ---
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False
    st.session_state["user_role"] = None
    st.session_state["assigned_station"] = None
    st.session_state["username"] = None

# --- LOGIN INTERFACE ---
if not st.session_state["logged_in"]:
    st.markdown("<h2 style='text-align: center; color: #1E3A8A;'>🌐 Global Station Portal Login</h2>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        username = st.text_input("Username", key="input_user")
        password = st.text_input("Password", type="password", key="input_pass")
        if st.button("Access System", use_container_width=True):
            if username == "manager" and password == "admin123":
                st.session_state["logged_in"] = True
                st.session_state["user_role"] = "Manager"
                st.session_state["assigned_station"] = "ALL"
                st.session_state["username"] = "manager"
                st.toast("Success! Access Granted.")
                st.rerun()
            elif username == "staff_jfk" and password == "jfk2026":
                st.session_state["logged_in"] = True
                st.session_state["user_role"] = "Station Staff"
                st.session_state["assigned_station"] = "JFK"
                st.session_state["username"] = "staff_jfk"
                st.toast("Success! Access Granted.")
                st.rerun()
            elif username == "staff_add" and password == "add2026":
                st.session_state["logged_in"] = True
                st.session_state["user_role"] = "Station Staff"
                st.session_state["assigned_station"] = "ADD"
                st.session_state["username"] = "staff_add"
                st.toast("Success! Access Granted.")
                st.rerun()
            else:
                st.error("Invalid credentials.")

# --- SECURE ACCESSED DASHBOARD ---
else:
    nav_col1, nav_col2 = st.columns([6, 1])
    with nav_col1:
        st.markdown(f"### 🏢 Portal Access: {st.session_state['user_role']} Control Hub ({st.session_state['username'].upper()})")
    with nav_col2:
        if st.button("Log Out", use_container_width=True):
            st.session_state["logged_in"] = False
            st.session_state["user_role"] = None
            st.session_state["assigned_station"] = None
            st.session_state["username"] = None
            st.rerun()
            
    st.divider()

    # SQL READ: Pull historical ledger items
    conn = get_db_connection()
    if st.session_state["user_role"] == "Manager":
        df = pd.read_sql_query("SELECT * FROM inventory", conn)
    else:
        df = pd.read_sql_query("SELECT * FROM inventory WHERE Station = ?", conn, params=(st.session_state["assigned_station"],))
    conn.close()

    df["Variance"] = df["Current_Balance"] - df["Minimum_Required"]
    df["Status"] = df["Variance"].apply(lambda x: "🚨 CRITICAL" if x < 0 else "✅ STABLE")

    tab1, tab2 = st.tabs(["📊 Analytics Dashboard & Inventory Management", "🔑 Luxury Item Approvals"])

    with tab1:
        st.write("### 📈 Key Performance Indicators")
        metric_col1, metric_col2, metric_col3 = st.columns(3)
        
        critical_count = len(df[df["Variance"] < 0])
        total_items = df["Current_Balance"].sum()
        
        conn = get_db_connection()
        if st.session_state["user_role"] == "Manager":
            pending_query = "SELECT COUNT(*) FROM approvals WHERE Status = 'PENDING APPROVAL'"
            pending_approvals = conn.execute(pending_query).fetchone()[0]
        else:
            pending_query = "SELECT COUNT(*) FROM approvals WHERE Status = 'PENDING APPROVAL' AND Station = ?"
            pending_approvals = conn.execute(pending_query, (st.session_state["assigned_station"],)).fetchone()[0]
        conn.close()
        
        with metric_col1:
            st.metric(label="Total Stocked Items", value=f"{total_items:,}")
        with metric_col2:
            st.metric(label="Critical Stock Warnings", value=critical_count, delta=-critical_count if critical_count > 0 else 0, delta_color="inverse")
        with metric_col3:
            st.metric(label="Pending Orders Queue", value=pending_approvals)
            
        st.divider()

        # --- NEW BUSINESS LOGIC FEATURE: AUTOMATED ACTION REPORT PANELS ---
        critical_df = df[df["Status"] == "🚨 CRITICAL"]
        if not critical_df.empty:
            st.error("### ⚠️ Active Supply Chain Shortage Warnings Detected")
            for index, row in critical_df.iterrows():
                deficit = abs(row["Variance"])
                report_paragraph = (
                    f"OFFICIAL LOGISTICS DEFICIT REPORT:\n"
                    f"Station hub {row['Station']} reports that inventory line item '{row['Item_Name']}' "
                    f"has dropped below safety parameters. Current balance is checked at {row['Current_Balance']:,} units, "
                    f"against a system minimum requirement threshold of {row['Minimum_Required']:,} units. "
                    f"An immediate supply injection order of {deficit:,} units is requested to stabilize local station logistics operations."
                )
                
                with st.expander(f"📋 Click to copy Report Script for {row['Station']} - {row['Item_Name']}"):
                    st.text_area("IT / Procurement Paragraph Script Script:", value=report_paragraph, height=130, key=f"txt_{row['Item_ID']}")
            st.divider()
        
        st.write("### 📊 Station Stock Discrepancy (Variance Analysis)")
        fig = px.bar(df, x="Item_Name", y="Variance", color="Status",
                     color_discrete_map={"🚨 CRITICAL": "#DC2626", "✅ STABLE": "#16A34A"}, text="Variance")
        st.plotly_chart(fig, use_container_width=True)

        st.write("### 🛠️ Live Storage Editor Ledger")
        if st.session_state["user_role"] == "Manager":
            st.info("💡 You can edit cells directly inside the interactive table grid below. Click 'Save Database Adjustments' to push updates permanently.")
            
            edited_df = st.data_editor(df, key="inventory_editor", use_container_width=True, disabled=["Item_ID", "Station", "Item_Category", "Item_Name", "Variance", "Status"])
            
            if st.button("💾 Save Database Adjustments", type="primary"):
                conn = get_db_connection()
                for index, row in edited_df.iterrows():
                    conn.execute("""
                        UPDATE inventory 
                        SET Current_Balance = ?, Minimum_Required = ? 
                        WHERE Item_ID = ?
                    """, (int(row["Current_Balance"]), int(row["Minimum_Required"]), int(row["Item_ID"])))
                conn.commit()
                conn.close()
                st.success("Relational database state successfully updated and hardened!")
                st.rerun()
        else:
            st.dataframe(df, use_container_width=True)

    with tab2:
        st.subheader("Luxury & High-Value Item Tracking Control")
        
        if st.session_state["user_role"] == "Station Staff":
            current_hub = st.session_state["assigned_station"]
            
            with st.form("request_form"):
                item_name = st.selectbox("Select Luxury Item:", ["Designer Amenity Bags", "Premium First-Class Kits", "Gold-Tier Passenger Giftware"])
                qty = st.number_input("Requested Quantity:", min_value=1, step=1)
                if st.form_submit_button("Submit Request"):
                    time_stamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
                    conn = get_db_connection()
                    conn.execute("""
                        INSERT INTO approvals (Station, Item, Quantity, Status, Timestamp, Modified_By) 
                        VALUES (?, ?, ?, 'PENDING APPROVAL', ?, ?)
                    """, (current_hub, item_name, qty, time_stamp, st.session_state["username"]))
                    conn.commit()
                    conn.close()
                    st.success("Request logged inside secure relational storage.")
                    st.rerun()
            
            conn = get_db_connection()
            station_df = pd.read_sql_query("SELECT * FROM approvals WHERE Station = ?", conn, params=(current_hub,))
            conn.close()
            st.dataframe(station_df, use_container_width=True)
            
        elif st.session_state["user_role"] == "Manager":
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM approvals WHERE Status = 'PENDING APPROVAL'")
            pending_rows = cursor.fetchall()
            
            if not pending_rows:
                st.success("🎉 All station database requests completely processed.")
            else:
                for row in pending_rows:
                    col_info, col_app, col_rej = st.columns([3, 1, 1])
                    with col_info:
                        st.write(f"**ID {row['Request_ID']}** | Station: **{row['Station']}** | Item: **{row['Item']}** (Qty: **{row['Quantity']}**)")
                    with col_app:
                        if st.button("🟢 Approve", key=f"app_{row['Request_ID']}"):
                            time_stamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
                            conn_action = get_db_connection()
                            conn_action.execute("""
                                UPDATE approvals SET Status = 'APPROVED', Timestamp = ?, Modified_By = ? 
                                WHERE Request_ID = ?
                            """, (time_stamp, st.session_state["username"], row['Request_ID']))
                            conn_action.commit()
                            conn_action.close()
                            st.rerun()
                    with col_rej:
                        if st.button("🔴 Reject", key=f"rej_{row['Request_ID']}"):
                            time_stamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
                            conn_action = get_db_connection()
                            conn_action.execute("""
                                UPDATE approvals SET Status = 'REJECTED', Timestamp = ?, Modified_By = ? 
                                WHERE Request_ID = ?
                            """, (time_stamp, st.session_state["username"], row['Request_ID']))
                            conn_action.commit()
                            conn_action.close()
                            st.rerun()
            
            st.write("### Complete Relational Audit Trail & History Logs")
            conn = get_db_connection()
            full_audit_df = pd.read_sql_query("SELECT * FROM approvals ORDER BY Request_ID DESC", conn)
            conn.close()
            st.dataframe(full_audit_df, use_container_width=True)