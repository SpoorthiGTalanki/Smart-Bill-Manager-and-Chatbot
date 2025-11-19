import streamlit as st
import io
from db import create_tables, register_user, authenticate_user, save_bill, get_pending_bills,mark_bill_paid_by_id,get_all_bills,get_paid_bills
from ocr_extractor import extract_text_from_image
from parser import parse_bill_text
import re
st.set_page_config(page_title="Bill Chatbot & Manager", page_icon="💰")
create_tables()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    tab1, tab2 = st.tabs(["Login", "Register"])

    with tab1:
        st.header("🔑 User Login")
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_password")
        if st.button("Login"):
            user = authenticate_user(email, password)
            if user:
                st.session_state.logged_in = True
                st.session_state.user = user
                st.success(f"Welcome back, {user['user_name']}!")
                st.rerun()
            else:
                st.error("Invalid email or password.")

    with tab2:
        st.header("🆕 New User Registration")
        user_name = st.text_input("Name", key="reg_name")
        reg_email = st.text_input("Email", key="reg_email")
        reg_password = st.text_input("Password", type="password", key="reg_password")
        if st.button("Register"):
            if user_name and reg_email and reg_password:
                user_id = register_user(user_name, reg_email, reg_password)
                if user_id:
                    st.success("Registration successful! Please login.")
                else:
                    st.error("Email already registered. Please login instead.")
            else:
                st.warning("Fill all fields to register.")
    st.stop()

user_id = st.session_state.user['user_id']
st.title(f"👋 Hello, {st.session_state.user['user_name']}!")

with st.expander("📤 Upload a New Bill"):
    uploaded_file = st.file_uploader("Upload bill image (JPG, PNG)", type=["jpg", "jpeg", "png"])
    if uploaded_file:
        image_bytes = uploaded_file.read()
        # Extract full text using OCR
        text = extract_text_from_image(image_bytes)
        # Parse to get amount, currency, subscription type etc
        amount, currency, subscription,order_id,shipment_address = parse_bill_text(text)
        if order_id:
            st.markdown(f"**Order ID:** {order_id}")
        if shipment_address:
            st.markdown(f"**Shipment Address:** {shipment_address}")
            
        bill_name = subscription if subscription else "Unknown Bill"
        due_date = None  # Optionally, you can parse due_date if you extend parser.py

        st.markdown(f"**🧾 Detected Bill Type:** {bill_name}")
        st.markdown(f"**💰 Amount:** ₹{amount}")
        st.markdown(f"**💱 Currency:** {currency}")
        bill_id = save_bill(user_id, bill_name, amount, due_date, "pending", image_bytes)
        st.success(f"✅ Bill saved successfully! Bill ID: {bill_id}")


st.header("🤖 Chatbot for Your Bills")
prompt = st.text_input("Enter your message (e.g., show pending bills, mark electricity paid)")
if st.button("Send") and prompt:
    ask = prompt.lower()
    if "pending" in ask and "bill" in ask:
        bills = get_pending_bills(user_id)
        if bills:
            for bill in bills:
                st.write(f"Bill ID: {bill['bill_id']} — {bill['bill_name']} — ₹{bill['amount']} — Due: {bill['due_date']} — Status: {bill['status']}")
        else:
            st.info("🎉 No pending bills found.")
    
    elif "mark" in ask and "paid" in ask:
        # Extract bill name between 'mark' and 'paid'
        match = re.search(r'mark\s+(\d+)\s+paid', ask)
        if match:
            bill_id_to_mark = int(match.group(1))
            mark_bill_paid_by_id(user_id, bill_id_to_mark)
            st.success(f"✅ Bill {bill_id_to_mark} marked as paid!")
        else:
            st.info("Please specify the bill ID,For example: 'mark 2 paid'")
    
    elif "paid history" in ask or "show paid" in ask or ("history" in ask and "paid" in ask):
        paid_bills = get_paid_bills(user_id)
        if paid_bills:
            st.write("### Paid Bills History")
            for bill in paid_bills:
                st.write(
                    f"Bill ID: {bill['bill_id']} | Type: {bill['bill_name']} | Amount: ₹{bill['amount']} | Status: {bill['status'].capitalize()}"
                )
        else:
            st.info("No bills marked as paid found.")
        
    elif "show history" in ask or "history" in ask:
        history_bills = get_all_bills(user_id)
        if history_bills:
            st.write("### Bill History")
            for bill in history_bills:
                st.write(f"Bill ID: {bill['bill_id']} | Type: {bill['bill_name']} | Amount: ₹{bill['amount']} | Status: {bill['status'].capitalize()}")
        else:
            st.info("No bill history found.")

    else:
        st.write("💬 I can help with viewing pending bills or marking them as paid or history of bills")

st.info("You are logged in. Use the bill chatbot and manager securely.")
