import streamlit as st
import pandas as pd
from datetime import date, timedelta
import os
import uuid
import hashlib
import plotly.express as px

# --- APP CONFIGURATION ---
st.set_page_config(
    page_title="GymPro Management",
    page_icon="💪",
    layout="wide",
)

# --- GLOBAL CONSTANTS ---
ADMIN_USERNAME = "admin"
# This is the hash for the password: "admin"
ADMIN_PASSWORD_HASH = "8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918"

FEES = {"Monthly": 1000, "Quarterly": 2800, "Yearly": 10000}
TRAINER_FEES = {"Monthly": 1500, "Quarterly": 4000, "Yearly": 15000}


# --- DATA STORAGE SETUP ---
DATA_DIR = "data"
USERS_FILE = os.path.join(DATA_DIR, "users.csv")
TRAINERS_FILE = os.path.join(DATA_DIR, "trainers.csv")
PAYMENTS_FILE = os.path.join(DATA_DIR, "payments.csv")
ASSIGNMENTS_FILE = os.path.join(DATA_DIR, "user_trainer_assignments.csv")

def initialize_data_storage():
    """Creates the data directory and the necessary CSV files if they don't exist."""
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
        
    # Initialize users.csv
    if not os.path.exists(USERS_FILE):
        pd.DataFrame(columns=[
            "username", "password_hash", "full_name", "gender", "dob", "age", "email", "phone_no", "profession", "weight",
            "address", "chosen_plan", "schedule", "wants_trainer", "payment_method", "join_date"
        ]).to_csv(USERS_FILE, index=False)

    # Initialize trainers.csv
    if not os.path.exists(TRAINERS_FILE):
        pd.DataFrame(columns=[
            "TrainerID", "Name", "Specialization", "Salary"
        ]).to_csv(TRAINERS_FILE, index=False)

    # Initialize payments.csv
    if not os.path.exists(PAYMENTS_FILE):
        pd.DataFrame(columns=[
            "PaymentID", "username", "Date", "Amount", "Notes"
        ]).to_csv(PAYMENTS_FILE, index=False)

    # Initialize user_trainer_assignments.csv
    if not os.path.exists(ASSIGNMENTS_FILE):
        pd.DataFrame(columns=["username", "TrainerID"]).to_csv(ASSIGNMENTS_FILE, index=False)


def load_data(file_path, columns=[]):
    """Loads data from a CSV file, ensuring all expected columns exist."""
    try:
        df = pd.read_csv(file_path)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        return pd.DataFrame(columns=columns)
    for col in columns:
        if col not in df.columns:
            df[col] = pd.NA
    return df

def save_data(df, file_path):
    """Saves the DataFrame to a CSV file."""
    df.to_csv(file_path, index=False)

# --- Initialize data storage on first run ---
initialize_data_storage()

# --- AUTHENTICATION & UTILITY FUNCTIONS ---
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def check_password(password, hashed_password):
    if not isinstance(password, str) or not isinstance(hashed_password, str):
        return False
    return hash_password(password) == hashed_password

def calculate_age(born):
    today = date.today()
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


# --- Initialize session state ---
if 'logged_in' not in st.session_state:
    st.session_state.clear()
    st.session_state['logged_in'] = False

# --- LOGIN & REGISTRATION UI ---
if not st.session_state['logged_in']:
    st.title("Welcome to GymPro Management")
    choice = st.sidebar.selectbox("Select Action", ["User Login", "User Registration", "Admin Login"])

    if choice == "User Login":
        st.header("User Login")
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login")
            if submitted:
                users_df = load_data(USERS_FILE)
                clean_username = username.strip()
                user = users_df[users_df['username'] == clean_username]
                if not user.empty and check_password(password, user.iloc[0]['password_hash']):
                    st.session_state['logged_in'] = True
                    st.session_state['username'] = clean_username
                    st.session_state['is_admin'] = (clean_username == ADMIN_USERNAME)
                    st.success("Logged in successfully!"); st.rerun()
                else:
                    st.error("Incorrect username or password.")

    elif choice == "User Registration":
        st.header("Create a New User Account")
        with st.form("user_registration_form"):
            st.subheader("Account Details")
            c1, c2 = st.columns(2)
            new_username, email = c1.text_input("Username*"), c2.text_input("Email*")
            new_password, confirm_password = c1.text_input("Password*", type="password"), c2.text_input("Confirm Password*", type="password")
            
            st.divider()
            st.subheader("Personal Information")
            c3, c4 = st.columns(2)
            full_name, gender = c3.text_input("Full Name*"), c4.selectbox("Gender*", ["Male", "Female", "Other"])
            dob, weight = c3.date_input("Date of Birth*", value=date(2000, 1, 1)), c4.number_input("Weight (kg)", 30.0, value=60.0)
            phone_no, profession = c3.text_input("Phone Number*"), c4.text_input("Profession")
            address = st.text_area("Address")

            st.divider()
            st.subheader("Membership Details")
            c5, c6 = st.columns(2)
            plan, join_date = c5.selectbox("Membership Plan*", list(FEES.keys())), c6.date_input("Joining Date*", date.today())
            schedule = st.selectbox("Preferred Schedule", ["Morning (5am-10am)", "Afternoon (12pm-4pm)", "Evening (5pm-10pm)"])
            wants_trainer, payment_method = st.toggle("Personal Trainer?"), st.radio("Payment", ["Cash", "Online"], horizontal=True)

            total_fee = FEES[plan] + (TRAINER_FEES[plan] if wants_trainer else 0)
            st.markdown(f"### Total Amount: **₹{total_fee:,}**")

            if st.form_submit_button("Register"):
                users_df = load_data(USERS_FILE)
                clean_username = new_username.strip()
                
                # --- Validation and User Creation Logic ---
                if not all([clean_username, email, new_password, confirm_password, full_name, phone_no]):
                    st.error("Please fill all required fields marked with *.")
                elif new_password != confirm_password:
                    st.error("Passwords do not match.")
                elif clean_username == ADMIN_USERNAME:
                    st.error("This username is reserved.")
                elif clean_username in users_df['username'].dropna().values:
                    st.error("Username already exists.")
                elif email.strip() in users_df['email'].dropna().values:
                    st.error("An account with this email already exists.")
                else:
                    new_user_data = {
                        "username": clean_username, "password_hash": hash_password(new_password), "full_name": full_name,
                        "gender": gender, "dob": dob.strftime("%Y-%m-%d"), "age": calculate_age(dob),
                        "email": email.strip(), "phone_no": phone_no.strip(), "profession": profession.strip(), "weight": weight, "address": address, "chosen_plan": plan,
                        "schedule": schedule, "wants_trainer": wants_trainer, "payment_method": payment_method,
                        "join_date": join_date.strftime("%Y-%m-%d")
                    }
                    updated_users_df = pd.concat([users_df, pd.DataFrame([new_user_data])], ignore_index=True)
                    save_data(updated_users_df, USERS_FILE)
                    st.success("Registration successful! Please log in.")
    
    elif choice == "Admin Login":
        st.header("Admin Login")
        with st.form("admin_login_form"):
            username = st.text_input("Admin Username")
            password = st.text_input("Admin Password", type="password")
            if st.form_submit_button("Login"):
                if username.strip() == ADMIN_USERNAME and check_password(password, ADMIN_PASSWORD_HASH):
                    st.session_state['logged_in'] = True
                    st.session_state['username'] = ADMIN_USERNAME
                    st.session_state['is_admin'] = True
                    st.success("Admin login successful!"); st.rerun()
                else:
                    st.error("Incorrect credentials.")

# --- MAIN APPLICATION UI (after login) ---
else:
    st.title("💪 GymPro Management")
    st.sidebar.success(f"Logged in as {st.session_state['username']}")
    if st.sidebar.button("Logout"): st.session_state.clear(); st.rerun()
    st.sidebar.header("Navigation")

    if st.session_state.get('is_admin'):
        menu_options = ["Dashboard", "Admin Panel"]
    else:
        menu_options = ["My Profile"]
    choice = st.sidebar.selectbox("Menu", menu_options)

    if st.session_state.get('is_admin'):
        if choice == "Dashboard":
            st.header("Gym Dashboard")
            users_df, payments_df = load_data(USERS_FILE), load_data(PAYMENTS_FILE)
            payments_df['Date'] = pd.to_datetime(payments_df['Date'])
            
            c1, c2, c3 = st.columns(3)
            c1.metric("Total Registered Users", users_df.shape[0])
            c2.metric("Total Revenue", f"₹{payments_df['Amount'].sum():,}")
            c3.metric("Revenue (Last 30 Days)", f"₹{payments_df[payments_df['Date'] > (pd.Timestamp.now() - pd.Timedelta(days=30))]['Amount'].sum():,}")
            
            st.subheader("User Registrations Over Time")
            if not users_df.empty and 'join_date' in users_df.columns:
                users_df['join_date'] = pd.to_datetime(users_df['join_date'])
                registrations = users_df.groupby(users_df['join_date'].dt.to_period('M')).size().reset_index(name='count')
                registrations['join_date'] = registrations['join_date'].dt.to_timestamp()
                fig = px.line(registrations, x='join_date', y='count', title="Monthly New User Registrations", markers=True)
                st.plotly_chart(fig, use_container_width=True)

        elif choice == "Admin Panel":
            st.header("🔑 Admin Panel")
            tabs = st.tabs(["User Management", "Trainer Staff", "User Payments", "Assign Trainers"])
            
            with tabs[0]:
                st.subheader("Registered User Information")
                users_df = load_data(USERS_FILE)
                if not users_df.empty:
                    st.dataframe(users_df.drop(columns=['password_hash']), use_container_width=True)
                else:
                    st.info("No registered users yet.")

            with tabs[1]:
                st.subheader("Manage Trainer Staff")
                trainers_df = load_data(TRAINERS_FILE, columns=["TrainerID", "Name", "Specialization", "Salary"])

                # FIX: Explicitly set column types to prevent input errors in the data editor.
                # Convert object columns that should be strings to string type, filling NaNs.
                for col in ["TrainerID", "Name", "Specialization"]:
                    if col in trainers_df.columns:
                        trainers_df[col] = trainers_df[col].astype(str).replace('nan', '')

                # Convert Salary to a numeric type, filling any errors/NaNs with 0.
                if 'Salary' in trainers_df.columns:
                    trainers_df['Salary'] = pd.to_numeric(trainers_df['Salary'], errors='coerce').fillna(0)

                edited_trainers = st.data_editor(
                    trainers_df,
                    num_rows="dynamic",
                    use_container_width=True,
                    key="trainer_editor",
                    column_config={
                        "TrainerID": st.column_config.TextColumn(
                            "Trainer ID",
                            help="Unique ID is auto-generated for new trainers.",
                            disabled=True,
                        ),
                        "Name": st.column_config.TextColumn(
                            "Trainer Name",
                            required=True,
                        ),
                        "Specialization": st.column_config.TextColumn(
                            "Specialization (e.g., Yoga, Weightlifting)",
                        ),
                        "Salary": st.column_config.NumberColumn(
                            "Salary (₹)",
                            format="₹%d",
                            min_value=0,
                        )
                    }
                )

                if not trainers_df.equals(edited_trainers):
                    # Find new rows (where TrainerID is empty) and assign a new ID
                    new_rows_mask = edited_trainers['TrainerID'] == ''
                    for index in edited_trainers[new_rows_mask].index:
                        edited_trainers.at[index, 'TrainerID'] = uuid.uuid4().hex[:6]
                    
                    save_data(edited_trainers, TRAINERS_FILE)
                    st.success("Trainer data updated!")
                    st.rerun()

            with tabs[2]:
                st.subheader("Manage User Payments")
                payments_df, users_df = load_data(PAYMENTS_FILE), load_data(USERS_FILE)
                if not users_df.empty:
                    user = st.selectbox("Select User", users_df['username'].unique())
                    if user:
                        st.write(f"Payment History for **{user}**")
                        st.dataframe(payments_df[payments_df['username'] == user], use_container_width=True)
                        with st.expander("Add New Payment Record"):
                            with st.form("new_payment", clear_on_submit=True):
                                amount, notes = st.number_input("Amount (₹)"), st.text_area("Notes")
                                if st.form_submit_button("Add Payment"):
                                    new_payment = {"PaymentID": uuid.uuid4().hex[:6], "username": user, "Date": date.today(), "Amount": amount, "Notes": notes}
                                    save_data(pd.concat([payments_df, pd.DataFrame([new_payment])]), PAYMENTS_FILE); st.rerun()
                else:
                    st.warning("No users registered to manage payments.")

            with tabs[3]:
                st.subheader("Assign Trainers to Users")
                assignments_df = load_data(ASSIGNMENTS_FILE)
                users_df, trainers_df = load_data(USERS_FILE), load_data(TRAINERS_FILE)
                
                # FIX: Ensure TrainerID is the same data type (string) in both dataframes before merging.
                if 'TrainerID' in assignments_df.columns:
                    assignments_df['TrainerID'] = assignments_df['TrainerID'].astype(str)
                if 'TrainerID' in trainers_df.columns:
                    trainers_df['TrainerID'] = trainers_df['TrainerID'].astype(str)

                if not users_df.empty and not trainers_df.empty:
                    assign_user = st.selectbox("Select User to Assign", users_df['username'])
                    assign_trainer = st.selectbox("Select Trainer", trainers_df['Name'])
                    
                    if st.button("Assign Trainer"):
                        trainer_id = trainers_df[trainers_df['Name'] == assign_trainer]['TrainerID'].iloc[0]
                        # Remove old assignment if exists
                        assignments_df.drop(assignments_df[assignments_df['username'] == assign_user].index, inplace=True)
                        new_assign = {"username": assign_user, "TrainerID": trainer_id}
                        save_data(pd.concat([assignments_df, pd.DataFrame([new_assign])]), ASSIGNMENTS_FILE)
                        st.success(f"Assigned {assign_trainer} to {assign_user}.")

                    st.subheader("Current Assignments")
                    if not assignments_df.empty:
                        merged_assignments = pd.merge(assignments_df, trainers_df, on="TrainerID")
                        st.dataframe(merged_assignments[['username', 'Name']], use_container_width=True)
                else:
                    st.warning("Please add users and trainers before assigning.")

    else: # Regular User View
        st.header(f"My Profile: {st.session_state['username']}")
        users_df, payments_df = load_data(USERS_FILE), load_data(PAYMENTS_FILE)
        user_info = users_df[users_df['username'] == st.session_state['username']].iloc[0]
        
        st.subheader("Membership Details")
        plan = user_info.get('chosen_plan', 'N/A')
        total_fee = FEES.get(plan, 0) + (TRAINER_FEES.get(plan, 0) if user_info.get('wants_trainer') else 0)

        c1, c2, c3 = st.columns(3)
        c1.metric("Plan", plan)
        c2.metric("Schedule", user_info.get('schedule', 'N/A'))
        c3.metric("Your Fee", f"₹{total_fee:,}")

        st.subheader("Payment History")
        user_payments = payments_df[payments_df['username'] == st.session_state['username']]
        st.dataframe(user_payments[['Date', 'Amount', 'Notes']], use_container_width=True)

        with st.expander("View/Edit Personal Information"):
            with st.form("user_edit_form"):
                user_index = users_df[users_df['username'] == st.session_state['username']].index[0]
                
                c1, c2 = st.columns(2)
                full_name = c1.text_input("Full Name", value=user_info.get('full_name', ''))
                email = c2.text_input("Email", value=user_info.get('email', ''))
                phone_no = c1.text_input("Phone Number", value=user_info.get('phone_no', ''))
                profession = c2.text_input("Profession", value=user_info.get('profession', ''))
                weight = c1.number_input("Weight (kg)", value=float(user_info.get('weight', 0.0)))
                address = st.text_area("Address", value=user_info.get('address', ''))

                if st.form_submit_button("Save Changes"):
                    users_df.at[user_index, 'full_name'] = full_name
                    users_df.at[user_index, 'email'] = email
                    users_df.at[user_index, 'phone_no'] = phone_no
                    users_df.at[user_index, 'profession'] = profession
                    users_df.at[user_index, 'weight'] = weight
                    users_df.at[user_index, 'address'] = address
                    save_data(users_df, USERS_FILE)
                    st.success("Information updated!"); st.rerun()


