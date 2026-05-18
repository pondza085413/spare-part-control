import streamlit as st
import pandas as pd
import requests
from datetime import datetime

st.set_page_config(
    page_title="Control Spare Part",
    page_icon="⚙️",
    layout="wide"
)

SUPABASE_URL = str(st.secrets["SUPABASE_URL"]).strip().replace("/rest/v1", "").rstrip("/")
SUPABASE_KEY = str(st.secrets["SUPABASE_KEY"]).strip()

HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation"
}

# =========================
# API FUNCTIONS
# =========================
def get_data(table, query="select=*"):

    url = f"{SUPABASE_URL}/rest/v1/{table}?{query}"

    try:
        response = requests.get(url, headers=HEADERS, timeout=20)

    except requests.exceptions.RequestException as e:
        st.error("เชื่อมต่อ Supabase ไม่ได้")
        st.write("URL ที่ระบบกำลังเรียก:", url)
        st.write("Error:", str(e))
        st.stop()

    if response.status_code != 200:
        st.error(f"โหลดข้อมูล {table} ไม่สำเร็จ")
        st.write(response.text)
        st.stop()

    return response.json()
def insert_data(table, payload):
    url = f"{SUPABASE_URL}/rest/v1/{table}"
    return requests.post(url, headers=HEADERS, json=payload)

def update_stock(part_id, new_stock):
    url = f"{SUPABASE_URL}/rest/v1/spare_parts?id=eq.{part_id}"

    payload = {
        "stock": int(new_stock)
    }

    return requests.patch(url, headers=HEADERS, json=payload)

# =========================
# LOAD DATA
# =========================
parts = pd.DataFrame(
    get_data("spare_parts", "select=*&order=created_at.desc")
)

required_cols = [
    "barcode",
    "category",
    "stock",
    "min_stock",
    "max_stock",
    "location"
]

for col in required_cols:
    if col not in parts.columns:
        parts[col] = 0


transactions = pd.DataFrame(
    get_data("transactions", "select=*")
)

transaction_cols = [
    "barcode",
    "category",
    "type",
    "qty",
    "employee_id",
    "reason",
    "location",
    "created_at"
]

for col in transaction_cols:
    if col not in transactions.columns:
        transactions[col] = 0

# =========================
# SIDEBAR MENU
# =========================
menu = st.sidebar.radio(
    "📂 เมนู",
    [
        "🏠 Home",
        "➕ เพิ่มรายการ",
        "📤 เบิกรายการ",
        "📦 รายการอะไหล่ทั้งหมด",
        "🤖 Chatbot"
    ]
)

# =========================
# HOME
# =========================
if menu == "🏠 Home":

    st.title("🏠 Dashboard")

    total_parts = len(parts)

    low_stock = len(
        parts[
            (parts["stock"] <= parts["min_stock"]) &
            (parts["stock"] > 0)
        ]
    )

    out_stock = len(
        parts[parts["stock"] == 0]
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("จำนวนอะไหล่ทั้งหมด", total_parts)
    col2.metric("ใกล้หมด", low_stock)
    col3.metric("หมด", out_stock)

    st.divider()

    st.subheader("📊 Dashboard การเบิกวันนี้")

    if not transactions.empty:

        today = datetime.now().strftime("%Y-%m-%d")

        transactions["created_at"] = pd.to_datetime(
            transactions["created_at"]
        )

        today_trans = transactions[
            transactions["created_at"].dt.strftime("%Y-%m-%d") == today
        ]

        electrical_qty = today_trans[
            today_trans["category"] == "Electrical"
        ]["qty"].sum()

        mechanical_qty = today_trans[
            today_trans["category"] == "Mechanical"
        ]["qty"].sum()

        c1, c2 = st.columns(2)

        c1.metric("Electrical", int(electrical_qty))
        c2.metric("Mechanical", int(mechanical_qty))

        st.divider()

        category_usage = (
            today_trans.groupby("category")["qty"]
            .sum()
            .sort_values(ascending=False)
        )

        if not category_usage.empty:

            st.bar_chart(category_usage)

            top_category = category_usage.index[0]

            st.success(
                f"Category ที่ถูกเบิกมากที่สุดวันนี้คือ: {top_category}"
            )

# =========================
# ADD PARTS
# =========================
elif menu == "➕ เพิ่มรายการ":

    st.title("➕ เพิ่มรายการอะไหล่")

    if "scan_list" not in st.session_state:
        st.session_state.scan_list = []

    with st.form("scan_form"):

        barcode = st.text_input(
            "📷 สแกนบาร์โค้ด",
            placeholder="ยิง Barcode Scanner ได้เลย"
        )

        category = st.selectbox(
            "Category",
            ["Electrical", "Mechanical"]
        )

        location = st.text_input(
            "Location / ชั้น / ล็อค / แถว",
            placeholder="A-01 ชั้น 2"
        )

        imported_by = st.text_input(
            "ผู้นำเข้ารายการ"
        )

        min_stock = st.number_input(
            "Min Stock",
            min_value=0,
            step=1
        )

        max_stock = st.number_input(
            "Max Stock",
            min_value=0,
            step=1
        )

        add_btn = st.form_submit_button("➕ เพิ่มเข้ารายการ")

        if add_btn:

            if barcode == "":
                st.error("กรุณาสแกน Barcode")
            else:

                st.session_state.scan_list.append({
                    "barcode": barcode,
                    "category": category,
                    "location": location,
                    "imported_by": imported_by,
                    "min_stock": min_stock,
                    "max_stock": max_stock
                })

                st.success("เพิ่มเข้ารายการแล้ว")

    st.divider()

    st.subheader("📋 รายการก่อน Save")

    remove_index = None

    for i, item in enumerate(st.session_state.scan_list):

        c1, c2, c3, c4, c5 = st.columns([3,2,2,2,1])

        c1.write(item["barcode"])
        c2.write(item["category"])
        c3.write(item["location"])
        c4.write(item["imported_by"])

        if c5.button("❌", key=f"remove_{i}"):
            remove_index = i

    if remove_index is not None:
        st.session_state.scan_list.pop(remove_index)
        st.rerun()

    col_save, col_cancel = st.columns(2)

    if col_save.button("💾 Save"):

        for item in st.session_state.scan_list:

            same_location = parts[
                parts["location"] == item["location"]
            ]

            stock_count = len(same_location) + 1

            payload = {
                "barcode": item["barcode"],
                "category": item["category"],
                "stock": stock_count,
                "min_stock": item["min_stock"],
                "max_stock": item["max_stock"],
                "location": item["location"],
                "imported_by": item["imported_by"]
            }

            insert_data("spare_parts", payload)

        st.session_state.scan_list = []

        st.success("บันทึกข้อมูลเรียบร้อย")
        st.rerun()

    if col_cancel.button("❌ Cancel"):
        st.session_state.scan_list = []
        st.warning("ยกเลิกรายการทั้งหมด")

# =========================
# WITHDRAW
# =========================
elif menu == "📤 เบิกรายการ":

    st.title("📤 เบิกรายการ")

    search = st.text_input(
        "🔍 ค้นหา Barcode / Electrical / Mechanical"
    )

    filtered = parts.copy()

    if search != "":

        filtered = filtered[
            filtered["barcode"].astype(str).str.contains(search, case=False, na=False) |
            filtered["category"].astype(str).str.contains(search, case=False, na=False)
        ]

    if filtered.empty:
        st.warning("ไม่พบรายการ")
    else:

        for _, row in filtered.iterrows():

            with st.expander(
                f'{row["barcode"]} | {row["category"]}'
            ):

                st.write(f'Location: {row["location"]}')
                st.write(f'Stock คงเหลือ: {row["stock"]}')

                employee_id = st.text_input(
                    "รหัสพนักงาน",
                    key=f'emp_{row["id"]}'
                )

                qty = st.number_input(
                    "จำนวนที่ต้องการเบิก",
                    min_value=1,
                    step=1,
                    key=f'qty_{row["id"]}'
                )

                reason = st.text_input(
                    "เหตุผลการเบิก",
                    key=f'reason_{row["id"]}'
                )

                if st.button(
                    "📤 เบิก",
                    key=f'withdraw_{row["id"]}'
                ):

                    current_stock = int(row["stock"])

                    if qty > current_stock:

                        st.error("จำนวนเบิกมากกว่า Stock")

                    else:

                        new_stock = current_stock - qty

                        update_stock(
                            row["id"],
                            new_stock
                        )

                        trans_payload = {
                            "barcode": row["barcode"],
                            "category": row["category"],
                            "type": "OUT",
                            "qty": qty,
                            "employee_id": employee_id,
                            "reason": reason,
                            "location": row["location"]
                        }

                        insert_data(
                            "transactions",
                            trans_payload
                        )

                        st.success("เบิกสำเร็จ")
                        st.rerun()

# =========================
# ALL PARTS
# =========================
elif menu == "📦 รายการอะไหล่ทั้งหมด":

    st.title("📦 รายการอะไหล่ทั้งหมด")

    show = parts[
        [
            "barcode",
            "category",
            "stock",
            "min_stock",
            "max_stock",
            "location"
        ]
    ]

    show.columns = [
        "Bar Code",
        "Category",
        "Stock",
        "Min Stock",
        "Max Stock",
        "Location"
    ]

    st.dataframe(
        show,
        use_container_width=True,
        hide_index=True
    )

# =========================
# CHATBOT
# =========================
elif menu == "🤖 Chatbot":

    st.title("🤖 Spare Part Chatbot")

    chat = st.text_input(
        "ค้นหาอะไหล่ / Barcode / Location"
    )

    if chat != "":

        result = parts[
            parts["barcode"].astype(str).str.contains(chat, case=False, na=False) |
            parts["category"].astype(str).str.contains(chat, case=False, na=False) |
            parts["location"].astype(str).str.contains(chat, case=False, na=False)
        ]

        if result.empty:

            st.warning("ไม่พบอะไหล่ที่ค้นหา")

        else:

            for _, row in result.iterrows():

                st.success(
                    f"""
                    Barcode: {row['barcode']}
                    
                    Category: {row['category']}
                    
                    Location: {row['location']}
                    
                    Stock: {row['stock']}
                    """
                )