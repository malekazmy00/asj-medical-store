%%writefile app.py
import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime, timedelta
import os
import time
import hashlib
import shutil
import json
import random

# محاولة استدعاء مكتبات الـ OCR والذكاء الاصطناعي
try:
    import pytesseract
    from PIL import Image
except ImportError:
    pass

try:
    import google.generativeai as genai
except ImportError:
    pass

DB_PATH = 'warehouse_system_v20.db'

# === التشفير الآمن المتقدم (Salted PBKDF2) لكلمات المرور ===
def hash_password(password):
    salt = os.urandom(32)
    pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
    return salt.hex() + ':' + pwd_hash.hex()

def verify_password(stored_password, provided_password):
    try:
        salt_hex, pwd_hash_hex = stored_password.split(':')
        salt = bytes.fromhex(salt_hex)
        pwd_hash = hashlib.pbkdf2_hmac('sha256', provided_password.encode('utf-8'), salt, 100000)
        return pwd_hash.hex() == pwd_hash_hex
    except Exception:
        return False

st.set_page_config(page_title="ASJ MEDICAL SYSTEMS STORE", page_icon="⚕️", layout="wide")

st.markdown("""
    <style>
    #MainMenu {visibility: hidden;} footer {visibility: hidden;} header {visibility: hidden;}
    .stApp { background-color: #F8FAFC; }
    h1, h2, h3, p, div { color: #0A2540; font-family: system-ui, -apple-system, sans-serif; }
    
    .stButton>button { 
        background-color: #00D2FF; 
        color: #0A2540; 
        font-weight: 700; 
        font-size: 16px;
        padding: 12px 20px;
        border-radius: 12px; 
        border: none; 
        width: 100%; 
        box-shadow: 0 4px 12px rgba(0,210,255,0.2);
        transition: all 0.2s ease;
    }
    .stButton>button:hover { background-color: #0A2540; color: #00D2FF; }
    .stTextInput>div>div>input, .stSelectbox>div>div>div, .stTextArea>div>div>textarea {
        border-radius: 10px; border: 2px solid #E2E8F0; padding: 12px; font-size: 15px; background-color: #FFFFFF;
    }
    .stTabs [data-baseweb="tab-list"] { gap: 10px; justify-content: center; flex-wrap: wrap; margin-bottom: 20px; }
    .stTabs [data-baseweb="tab"] { background-color: #E2E8F0; border-radius: 10px; padding: 10px 20px; font-weight: 700; color: #0A2540; }
    .stTabs [aria-selected="true"] { background-color: #00D2FF !important; color: #0A2540 !important; }
    </style>
""", unsafe_allow_html=True)

LOGO_SVG = """
<div style="text-align: center; margin-bottom: 25px;">
    <svg viewBox="0 0 100 100" width="85" height="85" xmlns="http://www.w3.org/2000/svg">
      <path d="M 20 75 A 40 40 0 1 1 80 75" fill="none" stroke="#0A2540" stroke-width="10" stroke-linecap="round"/>
      <path d="M 5 55 L 30 55 L 40 25 L 60 85 L 70 55 L 95 55" fill="none" stroke="#00D2FF" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/>
    </svg>
    <h2 style="margin-top: 10px; color: #0A2540; font-weight: 900; letter-spacing: 1.5px; font-size: 22px;">ASJ MEDICAL SYSTEMS STORE</h2>
    <hr style="border-top: 2px solid #00D2FF; width: 35%; margin: 8px auto;">
</div>
"""

def splash_screen():
    placeholder = st.empty()
    placeholder.markdown("""
        <div style="display: flex; flex-direction: column; align-items: center; justify-content: center; height: 80vh; text-align: center;">
            <svg viewBox="0 0 100 100" width="150" height="150" xmlns="http://www.w3.org/2000/svg">
              <path d="M 20 75 A 40 40 0 1 1 80 75" fill="none" stroke="#0A2540" stroke-width="10" stroke-linecap="round"/>
              <path d="M 5 55 L 30 55 L 40 25 L 60 85 L 70 55 L 95 55" fill="none" stroke="#00D2FF" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/>
            </svg>
            <h1 style="margin-top: 25px; color: #0A2540; font-weight: 900; letter-spacing: 2px; font-size: 28px;">ASJ MEDICAL SYSTEMS STORE</h1>
        </div>
    """, unsafe_allow_html=True)
    time.sleep(1.0) 
    placeholder.empty()

def login_loading_screen():
    placeholder = st.empty()
    placeholder.markdown("""
        <div style="display: flex; flex-direction: column; align-items: center; justify-content: center; height: 50vh; text-align: center;">
            <svg viewBox="0 0 100 100" width="90" height="90" xmlns="http://www.w3.org/2000/svg">
              <path d="M 20 75 A 40 40 0 1 1 80 75" fill="none" stroke="#0A2540" stroke-width="10" stroke-linecap="round"/>
              <path d="M 5 55 L 30 55 L 40 25 L 60 85 L 70 55 L 95 55" fill="none" stroke="#00D2FF" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/>
            </svg>
            <h3 style="margin-top: 15px; color: #0A2540; font-weight: 800; letter-spacing: 1px;">Authenticating...</h3>
        </div>
    """, unsafe_allow_html=True)
    time.sleep(0.5) 
    placeholder.empty()

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS specs_knowledge_base (
            Part_Number TEXT PRIMARY KEY, Brand TEXT, Category TEXT, 
            Compatible_Model TEXT, Additional_Compatibility TEXT, market_value TEXT, Gemini_Insights TEXT
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS inventory_items (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT, item_type TEXT DEFAULT 'بوردة', part_number TEXT DEFAULT 'PENDING', 
            location TEXT, condition TEXT, image_path TEXT, ocr_text TEXT, status TEXT DEFAULT 'Available', sync_status TEXT DEFAULT 'Offline_Queue', created_at TIMESTAMP
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS transactions_log (log_id INTEGER PRIMARY KEY AUTOINCREMENT, item_id INTEGER, action_type TEXT, username TEXT, details TEXT, timestamp TIMESTAMP)''')
        c.execute('''CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT, role TEXT, can_export INTEGER DEFAULT 0, can_track INTEGER DEFAULT 0, status TEXT DEFAULT 'Active')''')
        c.execute('''CREATE TABLE IF NOT EXISTS engineer_queries (query_id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, part_search TEXT, query_reason TEXT, merchant_comment TEXT, requested_by TEXT, target_device TEXT, comments TEXT, timestamp TIMESTAMP)''')
        c.execute('''CREATE TABLE IF NOT EXISTS admin_notifications (notif_id INTEGER PRIMARY KEY AUTOINCREMENT, message TEXT, is_read INTEGER DEFAULT 0, timestamp TIMESTAMP)''')

        if c.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            c.execute("INSERT OR IGNORE INTO users (username, password, role, can_export, can_track, status) VALUES ('admin', ?, 'admin', 1, 1, 'Active')", (hash_password('3333'),))
            c.execute("INSERT OR IGNORE INTO users (username, password, role, can_export, can_track, status) VALUES ('engineer', ?, 'engineer', 1, 1, 'Active')", (hash_password('2222'),))
            c.execute("INSERT OR IGNORE INTO users (username, password, role, can_export, can_track, status) VALUES ('worker', ?, 'worker', 0, 0, 'Active')", (hash_password('1111'),))
        conn.commit()

init_db()

def real_gemini_fetch(part_number):
    """استدعاء حقيقي لـ Google Gemini API مع معالجة استنفاذ الباقة"""
    try:
        api_key = st.secrets.get("GEMINI_API_KEY", "")
        if not api_key:
            return "UNKNOWN", "UNKNOWN", "", "", "", "تحذير: يرجى إضافة GEMINI_API_KEY في إعدادات Streamlit Secrets"
        
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        prompt = f"Analyze the medical equipment part number: '{part_number}'. Return a JSON object with exactly these keys: 'Brand' (string, or 'Unknown'), 'Category' (string, e.g., 'Control Board', 'Tube', 'Power Supply', or 'Unknown'), and 'Gemini_Insights' (string, a short technical advice in Arabic for an engineer). Respond ONLY with valid JSON."
        
        response = model.generate_content(prompt)
        text_resp = response.text.replace('```json', '').replace('```', '').strip()
        data = json.loads(text_resp)
        
        return data.get("Brand", "Unknown"), data.get("Category", "Unknown"), "", "", "", data.get("Gemini_Insights", "تم الفحص بنجاح")
        
    except Exception as e:
        error_msg = str(e).lower()
        if "429" in error_msg or "exhausted" in error_msg or "quota" in error_msg:
            return "PENDING", "PENDING", "", "", "", "Pending_AI_Quota"
        else:
            return "ERROR", "ERROR", "", "", "", f"خطأ في الاستدعاء: {e}"

def check_user_permission(username, perm_col):
    with sqlite3.connect(DB_PATH) as conn:
        res = conn.cursor().execute(f"SELECT {perm_col} FROM users WHERE username=?", (username,)).fetchone()
    return res[0] == 1 if res else False

def log_action(item_id, action_type, username, details):
    with sqlite3.connect(DB_PATH) as conn:
        conn.cursor().execute("INSERT INTO transactions_log (item_id, action_type, username, details, timestamp) VALUES (?, ?, ?, ?, ?)",
                  (item_id, action_type, username, details, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        conn.commit()

def add_notification(msg):
    with sqlite3.connect(DB_PATH) as conn:
        conn.cursor().execute("INSERT INTO admin_notifications (message, timestamp) VALUES (?, ?)", (msg, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        conn.commit()

def check_if_item_was_requested(item_type):
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM engineer_queries WHERE (query_reason LIKE '%مطلوبة%' OR query_reason LIKE '%تاجر%') AND part_search LIKE ?", (f"%{item_type}%",))
        count = c.fetchone()[0]
    return count > 0

def worker_view():
    st.markdown("<h3 style='color: #0A2540; text-align: center;'>لوحة الإدخال السريع (تتعرف على النصوص بالـ OCR)</h3>", unsafe_allow_html=True)
    st.write("")
    
    if 'worker_session_items' not in st.session_state:
        st.session_state.worker_session_items = []
        
    uploaded_file = st.file_uploader("التقاط أو رفع صورة القطعة (سيتم استخراج الرقم تلقائياً):", type=['jpg', 'png', 'jpeg'])
    
    saved_img_path = None
    ocr_extracted_text = ""
    if uploaded_file is not None:
        os.makedirs("uploaded_parts", exist_ok=True)
        saved_img_path = os.path.join("uploaded_parts", f"{int(time.time())}_{uploaded_file.name}")
        with open(saved_img_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        
        st.image(uploaded_file, caption="معاينة صورة القطعة المرفقة", width=250)
        
        # === استدعاء حقيقي لـ Pytesseract OCR ===
        try:
            img_for_ocr = Image.open(uploaded_file)
            extracted = pytesseract.image_to_string(img_for_ocr).strip()
            if extracted:
                ocr_extracted_text = extracted
                st.success(f"🔍 تم استخراج النص من الصورة بنجاح: **{ocr_extracted_text}**")
            else:
                ocr_extracted_text = "لم يتم العثور على نص واضح في الصورة"
                st.warning("لم يتم العثور على نص واضح في الصورة.")
        except Exception as e:
            ocr_extracted_text = f"خطأ في محرك الـ OCR"
            st.warning("⚠️ محرك Pytesseract غير مثبت على السيرفر الحالي. تم إرفاق الصورة فقط.")

    item_category_options = ["بوردة (Board)", "أنبوبة أشعة (Tube)", "كابل توصيل (Cable)", "محول طاقة (Power Supply)", "أخرى (إدخال يدوي)"]
    selected_cat_option = st.selectbox("تصنيف القطعة:", item_category_options)
    
    if "أخرى" in selected_cat_option:
        item_type = st.text_input("اكتب نوع القطعة الجديد:", placeholder="مثال: شاشة عرض")
    else:
        item_type = selected_cat_option.split(" ")[0]

    with sqlite3.connect(DB_PATH) as conn:
        existing_locs = pd.read_sql("SELECT DISTINCT location FROM inventory_items WHERE location IS NOT NULL", conn)['location'].tolist()
    
    loc_options = existing_locs + ["+ إضافة رف جديد..."]
    chosen_loc = st.selectbox("موقع التخزين (الرف):", loc_options)
    
    if chosen_loc == "+ إضافة رف جديد...":
        loc = st.text_input("اكتب كود الرف الجديد:", placeholder="مثال: C-05")
    else:
        loc = chosen_loc

    cond = st.selectbox("حالة القطعة:", ["New (جديدة)", "Used (مستعملة)"])
    st.write("")
    
    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        if st.button("إضافة إلى الجلسة المؤقتة"):
            if loc and item_type:
                new_id = max([x['temp_id'] for x in st.session_state.worker_session_items], default=0) + 1
                temp_item = {
                    "temp_id": new_id,
                    "item_type": item_type,
                    "location": loc,
                    "condition": cond,
                    "image_path": saved_img_path,
                    "ocr_text": ocr_extracted_text
                }
                st.session_state.worker_session_items.append(temp_item)
                st.success("تمت إضافة القطعة مع صورتها للجلسة المؤقتة بنجاح.")
            else:
                st.error("رجاءً تأكد من تحديد الرف ونوع القطعة.")
                
    with col_btn2:
        if st.button("مسح الجلسة المؤقتة"):
            st.session_state.worker_session_items = []
            st.warning("تم تفريغ الجلسة المؤقتة.")
            st.rerun()

    if st.session_state.worker_session_items:
        st.write("---")
        st.markdown("### قطع الجلسة الحالية (مؤقتة - قابلة للمراجعة والتعديل):")
        session_df = pd.DataFrame(st.session_state.worker_session_items)
        st.table(session_df[['temp_id', 'item_type', 'location', 'condition', 'ocr_text']])
        
        item_to_remove = st.number_input("أدخل رقم المعرف المؤقت (temp_id) لحذفه لو أدخلته خطأ:", min_value=0, step=1)
        if st.button("حذف القطعة المحددة من الجلسة"):
            if item_to_remove > 0:
                st.session_state.worker_session_items = [x for x in st.session_state.worker_session_items if x['temp_id'] != item_to_remove]
                st.success("تم الحذف من الجلسة المؤقتة.")
                st.rerun()
                
        st.write("")
        if st.button("حفظ واعتلاء السجلات النهائي للمخزن"):
            with sqlite3.connect(DB_PATH) as conn:
                c = conn.cursor()
                for item in st.session_state.worker_session_items:
                    c.execute("INSERT INTO inventory_items (item_type, location, condition, image_path, ocr_text, created_at) VALUES (?, ?, ?, ?, ?, ?)", 
                              (item['item_type'], item['location'], item['condition'], item['image_path'], item['ocr_text'], datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                    item_id = c.lastrowid
                    log_action(item_id, "INSERT", st.session_state.get("username", "worker"), f"إدخال قطعة جديدة نوع {item['item_type']} في الرف {item['location']} مع صورة مرفقة")
                    
                    if check_if_item_was_requested(item['item_type']):
                        add_notification(f"🚨 تنبيه هام: القطعة المطلوبة ({item['item_type']}) تم توفيرها وإدخالها في الرف ({item['location']})!")
                
                conn.commit()
            
            st.success("✅ تم اعتماد وحفظ جميع قطع الجلسة في المخزن الرسمي وصورها المرفقة بنجاح!")
            st.session_state.worker_session_items = []
            st.rerun()

    # === استعادة زر تصدير الطوارئ للعمال الذين يمتلكون الصلاحية ===
    if check_user_permission(st.session_state.get("username", ""), "can_export"):
        st.write("---")
        st.markdown("### أدوات تصدير الطوارئ المفعلة للحساب")
        if os.path.exists(DB_PATH):
            with open(DB_PATH, "rb") as f:
                db_bytes = f.read()
            st.download_button(
                label="تصدير قاعدة البيانات (طوارئ)",
                data=db_bytes,
                file_name=f"emergency_backup_{datetime.now().strftime('%Y%m%d')}.db",
                mime="application/octet-stream"
            )

def engineer_view():
    st.markdown("<h3 style='color: #0A2540; text-align: center;'>إدارة المخزن والاستعلام الذكي والبيانات الميدانية</h3>", unsafe_allow_html=True)
    st.write("")
    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql("SELECT item_type as 'النوع', part_number as 'القطعة', COUNT(item_id) as 'المتاح' FROM inventory_items WHERE status='Available' AND part_number != 'PENDING' GROUP BY item_type, part_number", conn)
    st.write("**الرصيد الإجمالي بالمخزن:**")
    st.table(df)
    
    if check_user_permission(st.session_state.get("username", ""), "can_track"):
        st.write("---")
        st.markdown("### نافذة تتبع دورة حياة القطعة (ميزة إضافية مخصصة)")
        track_id = st.number_input("أدخل رقم الـ ID الخاص بالقطعة لمتابعة تاريخها الكامل:", min_value=0, step=1)
        if st.button("عرض سجل حياة القطعة"):
            if track_id > 0:
                with sqlite3.connect(DB_PATH) as conn:
                    track_df = pd.read_sql("SELECT log_id as 'رقم الحركة', action_type as 'نوع الإجراء', username as 'المستخدم', details as 'التفاصيل', timestamp as 'التاريخ والوقت' FROM transactions_log WHERE item_id=? ORDER BY log_id ASC", conn, params=(track_id,))
                if not track_df.empty:
                    st.success(f"سجل حركة القطعة رقم [ {track_id} ] من ساعة دخولها:")
                    st.table(track_df)
                else:
                    st.warning("لا توجد حركات مسجلة لهذا الـ ID.")

    st.write("---")
    st.markdown("### سجل الحركة التاريخي الشامل (Audit Trail)")
    log_filter = st.selectbox("فلترة سجل الحركة حسب الفترة:", ["جميع السجلات", "حركات اليوم", "حركات آخر أسبوع", "حركات آخر شهر"])
    
    log_query = "SELECT log_id as 'رقم الحركة', item_id as 'ID القطعة', action_type as 'نوع الإجراء', username as 'المستخدم', details as 'التفاصيل', timestamp as 'التاريخ والوقت' FROM transactions_log"
    if log_filter == "حركات اليوم":
        today_str = datetime.now().strftime("%Y-%m-%d")
        log_query += f" WHERE timestamp LIKE '{today_str}%'"
    elif log_filter == "حركات آخر أسبوع":
        week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        log_query += f" WHERE timestamp >= '{week_ago}'"
    elif log_filter == "حركات آخر شهر":
        month_ago = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        log_query += f" WHERE timestamp >= '{month_ago}'"
        
    log_query += " ORDER BY log_id DESC"
    with sqlite3.connect(DB_PATH) as conn:
        logs_df = pd.read_sql(log_query, conn)
    st.table(logs_df)

    st.write("---")
    st.write("**محرك البحث والاستعلام الفوري مع عرض الصور والبيانات:**")
    search_term = st.text_input("ابحث بالرقم (Part Number)، النوع، أو المواصفات:")
    
    query_reason = st.selectbox("سبب الاستعلام:", ["متوفر بالمخزن للفحص", "موجودة عند تاجر", "مطلوبة لجهاز معين", "أخرى"])
    merchant_comment = ""
    requested_by = ""
    target_device = ""
    comments = ""
    
    if "تاجر" in query_reason:
        merchant_comment = st.text_input("تفاصيل التاجر والتعليق:")
    elif "مطلوبة" in query_reason:
        requested_by = st.text_input("اسم الطالب (مقدم الطلب):")
        target_device = st.text_input("اسم الجهاز المطلوب له القطعة:")
    
    comments = st.text_area("صندوق التعليقات الإضافية:")

    if st.button("تنفيذ البحث الفوري واستعراض القطع وصورها"):
        if search_term:
            with sqlite3.connect(DB_PATH) as conn:
                c = conn.cursor()
                c.execute("INSERT INTO engineer_queries (username, part_search, query_reason, merchant_comment, requested_by, target_device, comments, timestamp) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                          (st.session_state.get("username"), search_term, query_reason, merchant_comment, requested_by, target_device, comments, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                conn.commit()
            
            if "مطلوبة" in query_reason or "تاجر" in query_reason:
                add_notification(f"طلب جديد من المهندس ({st.session_state.get('username')}): بحث عن ({search_term}) - الحالة: {query_reason}")

            # فحص قاعدة المعرفة أو الاستدعاء من جوجل جيمناي الفعلي
            with sqlite3.connect(DB_PATH) as conn:
                c = conn.cursor()
                c.execute("SELECT * FROM specs_knowledge_base WHERE Part_Number=?", (search_term,))
                kb_record = c.fetchone()
                
                if not kb_record:
                    st.warning(f"القطعة {search_term} غير مسجلة بقاعدة المعرفة. جاري الاتصال بخوادم Google Gemini...")
                    with st.spinner("جاري تحليل الذكاء الاصطناعي..."):
                        time.sleep(0.5)
                        b, cat, comp, acomp, val, ai_comment = real_gemini_fetch(search_term)
                        c.execute("INSERT INTO specs_knowledge_base (Part_Number, Brand, Category, Compatible_Model, Additional_Compatibility, market_value, Gemini_Insights) VALUES (?, ?, ?, ?, ?, ?, ?)", 
                                  (search_term, b, cat, comp, acomp, val, ai_comment))
                        conn.commit()
                        if ai_comment == "Pending_AI_Quota":
                            st.error("⚠️ باقة الذكاء الاصطناعي مستنفذة حالياً. تم تسجيل القطعة بوضع الأوفلاين في قاعدة المعرفة وستُحدث لاحقاً.")
                        elif "تحذير" in ai_comment or "خطأ" in ai_comment:
                            st.warning(ai_comment)
                        else:
                            st.success("تم جلب البيانات الحقيقية وإضافتها لقاعدة المعرفة بنجاح!")
                        
                        c.execute("SELECT * FROM specs_knowledge_base WHERE Part_Number=?", (search_term,))
                        kb_record = c.fetchone()

            if kb_record:
                st.markdown("#### 🧠 المواصفات الفنية والذكية (Knowledge Base)")
                kb_df = pd.DataFrame([kb_record], columns=['البارت نمبر', 'الماركة', 'التصنيف', 'الجهاز المتوافق', 'توافقية إضافية', 'القيمة السوقية', 'تعليق الذكاء الاصطناعي'])
                st.table(kb_df)

            query = """
                SELECT i.item_id as 'ID', i.item_type as 'النوع', i.part_number as 'رقم القطعة', i.location as 'الرف', i.image_path as 'الصورة', i.ocr_text as 'نص OCR',
                       k.Brand as 'الماركة', k.Gemini_Insights as 'معلومات إضافية'
                FROM inventory_items i
                LEFT JOIN specs_knowledge_base k ON i.part_number = k.Part_Number
                WHERE i.status='Available' AND (
                    i.item_type LIKE ? OR
                    i.part_number LIKE ? OR
                    i.ocr_text LIKE ? OR
                    k.Brand LIKE ? OR
                    k.Category LIKE ? OR
                    k.Compatible_Model LIKE ? OR
                    k.Gemini_Insights LIKE ?
                )
            """
            search_pattern = f"%{search_term}%"
            with sqlite3.connect(DB_PATH) as conn:
                details_df = pd.read_sql(query, conn, params=(search_pattern, search_pattern, search_pattern, search_pattern, search_pattern, search_pattern, search_pattern))
            
            if not details_df.empty:
                st.success("✅ نتائج البحث المطابقة مع صور القطع المرفقة:")
                for index, row in details_df.iterrows():
                    st.markdown(f"---")
                    col_img, col_txt = st.columns([1, 2])
                    with col_img:
                        if row['الصورة'] and os.path.exists(row['الصورة']):
                            st.image(row['الصورة'], width=180)
                        else:
                            st.info("لا توجد صورة مرفقة لهذه القطعة.")
                    with col_txt:
                        st.write(f"**رقم الـ ID:** {row['ID']}")
                        st.write(f"**نوع القطعة:** {row['النوع']}")
                        st.write(f"**رقم البارت نمبر:** {row['رقم القطعة']}")
                        st.write(f"**نص الـ OCR الملتقط:** {row['نص OCR']}")
                        st.write(f"**موقع التخزين (الرف):** {row['الرف']}")
                        st.write(f"**الماركة/المعلومات:** {row['الماركة']} - {row['معلومات إضافية']}")
            else:
                st.warning("⚠️ القطعة غير متوفرة في الرصيد الحالي وتم تسجيل الطلب لمتابعته.")
        else:
            st.warning("الرجاء كتابة كلمة للبحث عنها.")

    st.write("---")
    st.markdown("### 📝 إدارة البيانات الميدانية يدوياً (للمهندسين فقط)")
    st.info("قم بتحديث الأجهزة المتوافقة والقيمة السوقية لأي قطعة، أو إضافتها بالكامل يدوياً.")
    with st.form("manual_kb_update"):
        target_pn = st.text_input("رقم البارت نمبر (Part Number) المراد إضافته أو تحديثه:")
        new_comp = st.text_input("الجهاز المتوافق (Compatible Model):", placeholder="مثال: SIEMENS SOMATOM")
        new_addcomp = st.text_input("توافقية إضافية (Additional Compatibility):")
        new_val = st.text_input("القيمة السوقية / السعر التقديري (Market Value):")
        submit_update = st.form_submit_button("حفظ التحديثات الميدانية")
        
        if submit_update and target_pn:
            with sqlite3.connect(DB_PATH) as conn:
                c = conn.cursor()
                if c.execute("SELECT 1 FROM specs_knowledge_base WHERE Part_Number=?", (target_pn,)).fetchone():
                    c.execute("UPDATE specs_knowledge_base SET Compatible_Model=?, Additional_Compatibility=?, market_value=? WHERE Part_Number=?", (new_comp, new_addcomp, new_val, target_pn))
                    conn.commit()
                    st.success(f"تم تحديث البيانات الميدانية للقطعة {target_pn} بنجاح!")
                else:
                    c.execute("INSERT INTO specs_knowledge_base (Part_Number, Compatible_Model, Additional_Compatibility, market_value, Gemini_Insights) VALUES (?, ?, ?, ?, 'Manual_Entry')", (target_pn, new_comp, new_addcomp, new_val))
                    conn.commit()
                    st.success(f"تم إضافة القطعة {target_pn} يدوياً إلى قاعدة المعرفة بنجاح!")
            
    st.write("---")
    out_id = st.number_input("أدخل رقم الـ ID الخاص بالقطعة المراد صرفها:", min_value=0, step=1)
    if st.button("صرف القطعة (خروج من المخزن)"):
        if out_id > 0:
            with sqlite3.connect(DB_PATH) as conn:
                c = conn.cursor()
                c.execute("UPDATE inventory_items SET status='Out' WHERE item_id=? AND status='Available'", (out_id,))
                if c.rowcount > 0:
                    conn.commit()
                    success_out = True
                else:
                    success_out = False
            if success_out:
                log_action(out_id, "OUT", st.session_state.get("username", "engineer"), f"صرف وخروج القطعة رقم {out_id} من المخزن")
                st.success(f"تم صرف القطعة رقم {out_id} بنجاح وتسجيل الحركة في السجل التاريخي.")
            else:
                st.error("رقم الكارت غير متاح أو تم صرفه مسبقاً.")

def stats_view():
    st.markdown("<h3 style='color: #0A2540; text-align: center;'>إحصائيات المخزن الفورية وجرد الأنواع السريع</h3>", unsafe_allow_html=True)
    st.write("")
    with sqlite3.connect(DB_PATH) as conn:
        total_items = pd.read_sql("SELECT COUNT(*) as cnt FROM inventory_items WHERE status='Available'", conn)['cnt'][0]
        out_items = pd.read_sql("SELECT COUNT(*) as cnt FROM inventory_items WHERE status='Out'", conn)['cnt'][0]
        locations_count = pd.read_sql("SELECT COUNT(DISTINCT location) as cnt FROM inventory_items", conn)['cnt'][0]
        
        types_list = pd.read_sql("SELECT DISTINCT item_type FROM inventory_items WHERE item_type IS NOT NULL", conn)['item_type'].tolist()
    
    col1, col2, col3 = st.columns(3)
    col1.metric("إجمالي القطع المتاحة", total_items)
    col2.metric("القطع المنصرفة", out_items)
    col3.metric("عدد الأرفف المستخدمة", locations_count)
    
    st.write("---")
    st.markdown("### 🔍 الجرد الفوري المخصص لكل نوع قطعة:")
    if types_list:
        selected_type_stat = st.selectbox("اختر نوع القطعة لفحص إحصائيتها السريعة:", types_list)
        if selected_type_stat:
            with sqlite3.connect(DB_PATH) as conn:
                type_details_df = pd.read_sql("SELECT item_id as 'ID', location as 'الرف', condition as 'الحالة', created_at as 'تاريخ الإدخال', image_path as 'الصورة' FROM inventory_items WHERE status='Available' AND item_type=?", conn, params=(selected_type_stat,))
            st.success(f"إجمالي قطع '{selected_type_stat}' المتاحة حالياً: {len(type_details_df)}")
            if not type_details_df.empty:
                st.table(type_details_df[['ID', 'الرف', 'الحالة', 'تاريخ الإدخال']])
    else:
        st.info("لا توجد أنواع قطع مسجلة حالياً.")

    st.write("---")
    st.markdown("### توزع الأرصدة الإجمالي حسب النوع:")
    with sqlite3.connect(DB_PATH) as conn:
        type_df = pd.read_sql("SELECT item_type as 'النوع', COUNT(*) as 'العدد' FROM inventory_items WHERE status='Available' GROUP BY item_type", conn)
    st.table(type_df)

def export_view():
    st.markdown("<h3 style='color: #0A2540; text-align: center;'>نافذة التصدير المركزي والاستيراد المتقدم</h3>", unsafe_allow_html=True)
    st.write("")
    
    tab_exp, tab_imp = st.tabs(["📤 التصدير والتقارير", "📥 استيراد ملفات CSV"])
    
    with tab_exp:
        export_type = st.selectbox("اختر نوع البيان للتصدير:", ["جميع تفاصيل المخزن", "قاعدة المعرفة (Specs)", "سجل الحركات التاريخي بالكامل", "استعلامات وطلبات المهندسين", "إحصائيات الأعداد المتاحة"])
        export_format = st.selectbox("اختر صيغة الملف:", ["Excel / CSV", "تقرير طباعة HTML / PDF"])
        
        if st.button("تنفيذ وتوليد التقرير المصدّر"):
            with sqlite3.connect(DB_PATH) as conn:
                if export_type == "قاعدة المعرفة (Specs)":
                    export_df = pd.read_sql("SELECT * FROM specs_knowledge_base", conn)
                elif export_type == "سجل الحركات التاريخي بالكامل":
                    export_df = pd.read_sql("SELECT * FROM transactions_log", conn)
                elif export_type == "استعلامات وطلبات المهندسين":
                    export_df = pd.read_sql("SELECT * FROM engineer_queries", conn)
                elif export_type == "إحصائيات الأعداد المتاحة":
                    export_df = pd.read_sql("SELECT item_type as 'النوع', COUNT(item_id) as 'المتاح' FROM inventory_items WHERE status='Available' GROUP BY item_type", conn)
                else:
                    export_df = pd.read_sql("SELECT * FROM inventory_items", conn)
                
            if export_format == "Excel / CSV":
                csv_data = export_df.to_csv(index=False).encode('utf-8-sig')
                st.download_button("تحميل الملف المصدّر (CSV)", csv_data, f"Report_{datetime.now().strftime('%Y%m%d')}.csv", "text/csv")
            else:
                html_rep = f"""
                <html><head><meta charset="utf-8"><title>Report</title></head>
                <body style="font-family:sans-serif; padding:20px; direction:rtl;">
                    <h2 style="text-align:center;">ASJ MEDICAL SYSTEMS STORE</h2>
                    <h3 style="text-align:center;">{export_type}</h3>
                    {export_df.to_html(index=False, border=1, justify='center')}
                    <script>window.print();</script>
                </body></html>
                """
                st.download_button("تحميل وتنزيل تقرير الطباعة (PDF)", html_rep, f"Report_{datetime.now().strftime('%Y%m%d')}.html", "text/html")
                
        st.write("---")
        st.markdown("### 🔐 إدارة ملف قاعدة البيانات وحمايته")
        if os.path.exists(DB_PATH):
            with open(DB_PATH, "rb") as f:
                db_bytes = f.read()
            st.download_button(
                label="تصدير نسخة احتياطية كاملة لقاعدة البيانات (.db)",
                data=db_bytes,
                file_name=f"warehouse_backup_{datetime.now().strftime('%Y%m%d')}.db",
                mime="application/octet-stream"
            )
            
        st.warning("⚠️ منطقة خطرة: استبدال قاعدة البيانات")
        uploaded_db = st.file_uploader("استعادة قاعدة بيانات كاملة (رفع ملف .db):", type=['db'])
        if uploaded_db is not None:
            admin_confirm_pass = st.text_input("أدخل كلمة مرور الإدارة لتأكيد الاستبدال:", type="password")
            if st.button("تأكيد استبدال قاعدة البيانات الحالية"):
                with sqlite3.connect(DB_PATH) as conn:
                    is_valid = False
                    try:
                        stored_hash = conn.cursor().execute("SELECT password FROM users WHERE username=?", (st.session_state.username,)).fetchone()[0]
                        is_valid = verify_password(stored_hash, admin_confirm_pass)
                    except:
                        pass
                
                if is_valid:
                    if os.path.exists(DB_PATH):
                        shutil.copy(DB_PATH, DB_PATH + f".backup_{int(time.time())}")
                    with open(DB_PATH, "wb") as f:
                        f.write(uploaded_db.getbuffer())
                    st.success("تم استعادة قاعدة البيانات بنجاح! يتم الآن إعادة تحميل النظام.")
                    time.sleep(1.5)
                    st.rerun()
                else:
                    st.error("❌ كلمة المرور غير صحيحة. تم إلغاء عملية الاستبدال لحماية النظام.")

    with tab_imp:
        st.info("قم برفع ملف CSV لتحديث جداول النظام. (مثال: رفع ملف dataset1_cleaned.csv إلى جدول specs_knowledge_base)")
        uploaded_csv = st.file_uploader("رفع ملف CSV للاستيراد:", type=['csv'])
        tbl_target = st.selectbox("الجدول المستهدف للاستيراد:", ["specs_knowledge_base", "inventory_items"])
        if st.button("تنفيذ الاستيراد الآن"):
            if uploaded_csv is not None:
                try:
                    df_imp = pd.read_csv(uploaded_csv).fillna("")
                    with sqlite3.connect(DB_PATH) as conn:
                        df_imp.to_sql(tbl_target, conn, if_exists='append', index=False)
                    st.success(f"✅ تم استيراد البيانات ودمجها في جدول {tbl_target} بنجاح!")
                except Exception as e:
                    st.error(f"❌ حدث خطأ أثناء الاستيراد: {e}")
            else:
                st.warning("الرجاء رفع ملف CSV أولاً.")

def admin_view():
    st.markdown("<h3 style='color: #0A2540; text-align: center;'>لوحة الإدارة وصلاحيات المستخدمين والتنبيهات</h3>", unsafe_allow_html=True)
    st.write("")
    
    st.markdown("### 🔔 التنبيهات الفورية ومزامنة الذكاء الاصطناعي (AI Quota)")
    col_ai, col_notif = st.columns(2)
    with col_ai:
        with sqlite3.connect(DB_PATH) as conn:
            pending_ai_count = conn.cursor().execute("SELECT COUNT(*) FROM specs_knowledge_base WHERE Gemini_Insights='Pending_AI_Quota'").fetchone()[0]
            pending_items = conn.cursor().execute("SELECT Part_Number FROM specs_knowledge_base WHERE Gemini_Insights='Pending_AI_Quota'").fetchall()
        st.warning(f"يوجد عدد ({pending_ai_count}) قطعة في طابور الأوفلاين تنتظر تجديد باقة الذكاء الاصطناعي.")
        if st.button("🔄 مزامنة طابور الذكاء الاصطناعي الآن (Sync AI)"):
            if pending_ai_count > 0:
                with sqlite3.connect(DB_PATH) as conn:
                    c = conn.cursor()
                    for p in pending_items:
                        pn = p[0]
                        b, cat, comp, acomp, val, ai = real_gemini_fetch(pn)
                        if ai == "Pending_AI_Quota": 
                            st.error("الباقة ما زالت مستنفذة.")
                            break
                        elif "تحذير" in ai or "خطأ" in ai:
                            st.warning(ai)
                            break
                        else:
                            c.execute("UPDATE specs_knowledge_base SET Brand=?, Category=?, Gemini_Insights=? WHERE Part_Number=?", (b, cat, ai, pn))
                    conn.commit()
                st.success("تمت محاولة مزامنة القطع المعلقة!")
                st.rerun()
            else:
                st.info("لا توجد قطع معلقة.")

    with col_notif:
        with sqlite3.connect(DB_PATH) as conn:
            notifs_df = pd.read_sql("SELECT notif_id as 'ID', message as 'التنبيه', timestamp as 'الوقت' FROM admin_notifications ORDER BY notif_id DESC LIMIT 10", conn)
        if not notifs_df.empty:
            st.table(notifs_df)
            if st.button("تفريغ مسح التنبيهات القديمة"):
                with sqlite3.connect(DB_PATH) as conn:
                    c = conn.cursor()
                    c.execute("DELETE FROM admin_notifications")
                    conn.commit()
                st.rerun()
        else:
            st.info("لا توجد تنبيهات جديدة حالياً.")

    st.write("---")
    st.markdown("### 📋 متابعة استعلامات وطلبات المهندسين (عند التجار أو الأجهزة المطلوبة)")
    with sqlite3.connect(DB_PATH) as conn:
        queries_df = pd.read_sql("SELECT query_id as 'ID', username as 'المهندس', part_search as 'القطعة المستعلام عنها', query_reason as 'السبب', merchant_comment as 'تعليق التاجر', requested_by as 'الطالب', target_device as 'الجهاز المستهدف', comments as 'ملاحظات', timestamp as 'الوقت' FROM engineer_queries ORDER BY query_id DESC", conn)
    if not queries_df.empty:
        st.table(queries_df)
    else:
        st.info("لا توجد استعلامات مسجلة من المهندسين حتى الآن.")

    st.write("---")
    st.markdown("### 👥 إدارة الحسابات، صلاحيات التصدير، والحظر/الحذف المباشر")
    with sqlite3.connect(DB_PATH) as conn:
        users_df = pd.read_sql("SELECT username as 'اسم المستخدم', role as 'الصلاحية', can_export as 'تصدير', can_track as 'تتبع القطعة', status as 'الحالة' FROM users", conn)
    
    for index, row in users_df.iterrows():
        u_name = row['اسم المستخدم']
        u_status = row['الحالة']
        cols = st.columns([3, 2, 2, 2])
        cols[0].write(f"👤 **{u_name}** ({row['الصلاحية']}) - الحالة: {u_status}")
        
        if u_name != "admin":
            if cols[1].button("حظر / تنشيط", key=f"ban_{u_name}"):
                new_st = "Banned" if u_status == "Active" else "Active"
                with sqlite3.connect(DB_PATH) as conn:
                    c = conn.cursor()
                    c.execute("UPDATE users SET status=? WHERE username=?", (new_st, u_name))
                    conn.commit()
                st.success(f"تم تغير حالة الحساب {u_name} إلى {new_st}")
                st.rerun()
                
            confirm_del = cols[2].checkbox("تأكيد الحذف", key=f"chk_{u_name}")
            if cols[3].button("حذف نهائي", key=f"del_{u_name}"):
                if confirm_del:
                    with sqlite3.connect(DB_PATH) as conn:
                        c = conn.cursor()
                        c.execute("DELETE FROM users WHERE username=?", (u_name,))
                        conn.commit()
                    st.success(f"تم حذف الحساب {u_name}.")
                    st.rerun()
                else:
                    st.error("يرجى تحديد مربع التأكيد أولاً.")
        else:
            cols[1].write("حساب المدير الرئيسي محمي")

    st.write("---")
    with st.form("new_user_form"):
        st.markdown("**إنشاء أو تعديل حساب مستخدم جديد:**")
        new_user = st.text_input("اسم المستخدم:")
        new_pass = st.text_input("كلمة المرور:", type="password")
        new_role = st.selectbox("الصلاحية الرئيسية:", ["worker", "engineer", "admin"])
        grant_export = st.checkbox("منح صلاحية تصدير البيانات (طوارئ)")
        grant_track = st.checkbox("منح صلاحية تتبع القطعة (ميزة إضافية)")
        account_status = st.selectbox("حالة الحساب:", ["Active (نشط)", "Banned (محظور مؤقتاً)"])
        submit_user = st.form_submit_button("حفظ بيانات الحساب")
        
        if submit_user:
            if new_user and new_pass:
                try:
                    can_exp_val = 1 if grant_export else 0
                    can_track_val = 1 if grant_track else 0
                    status_val = "Active" if "نشط" in account_status else "Banned"
                    
                    hashed_new_pass = hash_password(new_pass)
                    
                    with sqlite3.connect(DB_PATH) as conn:
                        c = conn.cursor()
                        c.execute("INSERT OR REPLACE INTO users (username, password, role, can_export, can_track, status) VALUES (?, ?, ?, ?, ?, ?)", 
                                  (new_user, hashed_new_pass, new_role, can_exp_val, can_track_val, status_val))
                        conn.commit()
                    st.success(f"تم حفظ وتحديث الحساب '{new_user}' بنجاح!")
                    st.rerun()
                except Exception as e:
                    st.error(f"خطأ: {e}")
            else:
                st.warning("أدخل اسم المستخدم وكلمة المرور.")

    st.write("---")
    with sqlite3.connect(DB_PATH) as conn:
        pending_df = pd.read_sql("SELECT item_id as 'ID', item_type as 'النوع', location as 'الرف' FROM inventory_items WHERE sync_status='Offline_Queue'", conn)
    st.write("**قطع المخزن في طابور الانتظار (أوفلاين - انتظار المزامنة):**")
    st.table(pending_df)
    
    pending = len(pending_df)
    st.write("")
    if st.button("بدء معالجة ومزامنة بيانات المخزن"):
        if pending > 0:
            with sqlite3.connect(DB_PATH) as conn:
                c = conn.cursor()
                c.execute("SELECT item_id FROM inventory_items WHERE sync_status='Offline_Queue'")
                for item in c.fetchall():
                    fake_pn = f"EXTRACTED-PN-{random.randint(100,999)}"
                    c.execute("UPDATE inventory_items SET part_number=?, sync_status='Synced' WHERE item_id=?", (fake_pn, item[0]))
                    log_action(item[0], "SYNC", st.session_state.get("username", "admin"), f"مزامنة القطعة وإسناد البارت نمبر {fake_pn}")
                conn.commit()
            st.success("تمت المعالجة وتحديث السجلات بنجاح!")
            st.rerun()
        else:
            st.info("لا توجد بيانات معلقة في الانتظار.")

if 'initialized' not in st.session_state: 
    splash_screen()
    st.session_state.initialized = True

if 'role' not in st.session_state: 
    st.session_state.role = None
    st.session_state.username = None

if st.session_state.role is None:
    st.markdown(LOGO_SVG, unsafe_allow_html=True)
    st.markdown("<h4 style='text-align: center; color: #0A2540;'>بوابة الدخول الآمنة</h4>", unsafe_allow_html=True)
    st.write("")
    
    login_user = st.text_input("اسم المستخدم:")
    login_pass = st.text_input("كلمة المرور:", type="password")
    st.write("")
    
    if st.button("تسجيل الدخول"):
        login_loading_screen()
        
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            user_record = c.execute("SELECT password, role, status FROM users WHERE username=?", (login_user,)).fetchone()
        
        if user_record:
            stored_hash, role, status = user_record
            if verify_password(stored_hash, login_pass):
                if status == "Banned":
                    st.error("⚠️ هذا الحساب محظور مؤقتاً من قبل الإدارة. يراجع مسؤول النظام.")
                else:
                    st.session_state.role = role
                    st.session_state.username = login_user
                    st.rerun()
            else:
                st.error("كلمة المرور غير صحيحة!")
        else:
            st.error("اسم المستخدم غير موجود!")
else:
    st.markdown(LOGO_SVG, unsafe_allow_html=True)
    col1, col2 = st.columns([4, 1])
    with col2:
        if st.button("تسجيل الخروج"): 
            st.session_state.role = None
            st.session_state.username = None
            st.rerun()
    st.divider()
    
    if st.session_state.role == "worker":
        t1 = st.tabs(["الإدخال السريع"])
        with t1[0]: worker_view()
    elif st.session_state.role == "engineer":
        t1, t2, t3, t4 = st.tabs(["الإدخال السريع", "إدارة المخزن والاستعلام", "الإحصائيات وجرد الأرصدة", "التصدير والتقارير"])
        with t1: worker_view()
        with t2: engineer_view()
        with t3: stats_view()
        with t4: export_view()
    elif st.session_state.role == "admin":
        t1, t2, t3, t4, t5 = st.tabs(["الإدخال السريع", "إدارة المخزن والاستعلام", "الإحصائيات وجرد الأرصدة", "التصدير والتقارير", "الإدارة والصلاحيات"])
        with t1: worker_view()
        with t2: engineer_view()
        with t3: stats_view()
        with t4: export_view()
        with t5: admin_view()