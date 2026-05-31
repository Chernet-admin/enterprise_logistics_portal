# app.py - Full Access Control, Logistics Filtering, and Approval Workflow System
import streamlit as st
import pandas as pd

st.set_page_config(page_title="Global Logistics Portal", layout="wide")

# --- INITIALIZE GLOBAL DATABASE STATE ---
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False
    st.session_state["user_role"] = None
    st.session_state["assigned_station"] = None

# Create a dynamic mock data table for luxury item requests that saves changes
if "approval_database" not in st.session_state:
    st.session_state["approval_database"] = pd.DataFrame([
        {"Request_ID": 101, "Station": "JFK", "Item": "Designer Amenity Bags", "Quantity": 200, "Status": "PENDING APPROVAL"},
        {"Request_ID": 102, "Station": "LHR", "Item": "First-Class Champagne Kits", "Quantity": 50, "Status": "APPROVED"},
        {"Request_ID": 103, "Station": "ADD", "Item": "Premium Headsets Tier-1", "Quantity": 500, "Status": "PENDING APPROVAL"}
    ])

# --- LOGIN INTERFACE ---
if not st.session_state["logged_in"]:
    st.markdown("<h2 style='text-align: center; color: #1E3A8A;'>🌐 Global Station Portal Login</h2>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        login_button = st.button("Access System", use_container_width=True)
        
        if login_button:
            if username == "manager" and password == "admin123":
                st.session_state["logged_in"] = True
                st.session_state["user_role"] = "Manager"
                st.session_state["assigned_station"] = "ALL"
                st.rerun()
            elif username == "staff_jfk" and password == "jfk2026":
                st.session_state["logged_in"] = True
                st.session_state["user_role"] = "Station Staff"
                st.session_state["assigned_station"] = "JFK"
                st.rerun()
            elif username == "staff_add" and password == "add2026":
                st.session_state["logged_in"] = True
                st.session_state["user_role"] = "Station Staff"
                st.session_state["assigned_station"] = "ADD"
                st.rerun()
            else:
                st.error("Invalid credentials.")

# --- SECURE ACCESSED DASHBOARD ---
else:
    # Navigation Bar
    nav_col1, nav_col2 = st.columns([6, 1])
    with nav_col1:
        st.markdown(f"### 🏢 Portal Access: {st.session_state['user_role']} Control Hub")
    with nav_col2:
        if st.button("Log Out", use_container_width=True):
            st.session_state["logged_in"] = False
            st.session_state["user_role"] = None
            st.session_state["assigned_station"] = None
            st.rerun()
            
    st.divider()

    # Create layout tabs: Tab 1 for standard inventory, Tab 2 for the Approval Workflows
    tab1, tab2 = st.tabs(["📊 Inventory Balance Sheet", "🔑 Luxury Item Approvals"])

    with tab1:
        st.subheader("Global Station Metrics Overview")
        # Base Data
        inventory_data = {
            "Station": ["JFK", "IAD", "LHR", "JFK", "ADD"],
            "Item_Category": ["Luxury Assets", "In-Flight Services", "Catering Equipment", "Luxury Assets", "In-Flight Services"],
            "Item_Name": ["Premium First-Class Kits", "Standard Blankets", "Rotable Trays", "Designer Amenity Bags", "Headsets"],
            "Current_Balance": [1200, 4500, 8000, 650, 5200],
            "Minimum_Required": [1500, 4000, 7500, 500, 6000]
        }
        df = pd.DataFrame(inventory_data)
        df["Variance"] = df["Current_Balance"] - df["Minimum_Required"]
        df["Status"] = df["Variance"].apply(lambda x: "🚨 CRITICAL REFILL REQUIRED" if x < 0 else "✅ STABLE BALANCE")

        if st.session_state["user_role"] != "Manager":
            df = df[df["Station"] == st.session_state["assigned_station"]]
        st.dataframe(df, use_container_width=True)

    with tab2:
        st.subheader("Luxury & High-Value Item Tracking Control")
        
        # --- SUB-INTERFACE A: STAFF VIEW (SUBMIT NEW REQUESTS) ---
        if st.session_state["user_role"] == "Station Staff":
            current_hub = st.session_state["assigned_station"]
            st.info(f"Form active for Station: **{current_hub}**")
            
            with st.form("request_form"):
                item_name = st.selectbox("Select Luxury Item:", ["Designer Amenity Bags", "Premium First-Class Kits", "Gold-Tier Passenger Giftware"])
                qty = st.number_input("Requested Quantity:", min_value=1, step=1)
                submit_req = st.form_submit_button("Submit Request to Management")
                
                if submit_req:
                    # Append new row data directly into our session state database
                    new_id = int(st.session_state["approval_database"]["Request_ID"].max() + 1)
                    new_row = pd.DataFrame([{"Request_ID": new_id, "Station": current_hub, "Item": item_name, "Quantity": qty, "Status": "PENDING APPROVAL"}])
                    st.session_state["approval_database"] = pd.concat([st.session_state["approval_database"], new_row], ignore_index=True)
                    st.success(f"Request ID {new_id} successfully dispatched to corporate headquarters.")
                    st.rerun()

            # Show staff their historical requests
            st.write("### Your Station's Requests")
            staff_view_df = st.session_state["approval_database"]
            staff_view_df = staff_view_df[staff_view_df["Station"] == current_hub]
            st.dataframe(staff_view_df, use_container_width=True)

        # --- SUB-INTERFACE B: MANAGER VIEW (APPROVE/REJECT INTERACTIVE CONTROLS) ---
        elif st.session_state["user_role"] == "Manager":
            st.warning("⚠️ Administrative Control Panel: Action required on all pending station requests.")
            
            # Fetch the data from global state
            db = st.session_state["approval_database"]
            
            # Create interactive controls for rows that are PENDING APPROVAL
            pending_items = db[db["Status"] == "PENDING APPROVAL"]
            
            if pending_items.empty:
                st.success("🎉 All station requests processed. Queue is clean.")
            else:
                for index, row in pending_items.iterrows():
                    # Create a visually clean card interface for each pending item row
                    with st.container():
                        col_info, col_app, col_rej = st.columns([3, 1, 1])
                        with col_info:
                            st.write(f"**ID {row['Request_ID']}** | Station: **{row['Station']}** requests **{row['Quantity']}x** {row['Item']}")
                        with col_app:
                            if st.button("🟢 Approve", key=f"app_{row['Request_ID']}", use_container_width=True):
                                st.session_state["approval_database"].at[index, "Status"] = "APPROVED"
                                st.success(f"Approved item ID {row['Request_ID']}")
                                st.rerun()
                        with col_rej:
                            if st.button("🔴 Reject", key=f"rej_{row['Request_ID']}", use_container_width=True):
                                st.session_state["approval_database"].at[index, "Status"] = "REJECTED"
                                st.error(f"Rejected item ID {row['Request_ID']}")
                                st.rerun()
                    st.divider()

            # Display total global logs underneath
            st.write("### Complete Audit Trail & Logs")
            st.dataframe(st.session_state["approval_database"], use_container_width=True)