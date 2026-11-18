import streamlit as st
import subprocess
import time
import pandas as pd
import os
import base64
from datetime import datetime
from cryptography.fernet import Fernet

# --- ENCRYPTION KEY SETUP ---
# Key ENV theke nei (MONITOR_FERNET_KEY), na thakle local 'secret.key' banay.
# secret.key .gitignore e ache -- KOKHONO commit hobe na.
import hashlib, hmac as _hmac
KEY_FILE = "secret.key"

def load_key():
    env_key = os.environ.get("MONITOR_FERNET_KEY")
    if env_key:
        return env_key.encode()
    if not os.path.exists(KEY_FILE):
        key = Fernet.generate_key()
        with open(KEY_FILE, "wb") as kf:
            kf.write(key)
    return open(KEY_FILE, "rb").read()

cipher = Fernet(load_key())

# --- HELPER FUNCTIONS FOR ENCRYPTION ---
def encrypt_data(data):
    return cipher.encrypt(data.encode()).decode()

def decrypt_data(data):
    try:
        if not data: return ""
        return cipher.decrypt(data.encode()).decode()
    except:
        return ""

# --- CONFIGURATION ---
DB_FILE = "ip_list.txt"
USER_FILE = "users.txt"
# Master key ENV theke: `export MONITOR_MASTER_KEY=...` (source e rakha jabe na)
MASTER_SECRET_KEY = os.environ.get("MONITOR_MASTER_KEY", "")
LOCAL_IMAGE_PATH = "bg.jpg"

# --- FUNCTION TO LOAD LOCAL IMAGE ---
def get_base64_image(image_path):
    if os.path.exists(image_path):
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode()
    return ""

img_base64 = get_base64_image(LOCAL_IMAGE_PATH)

# --- USER MANAGEMENT (PASSWORD HASHING, not reversible encryption) ---
# Password gula pbkdf2-sha256 diye hash kora hoy -> file faash holeo password ber hoy na.
def hash_pw(password, salt=None):
    if salt is None:
        salt = os.urandom(16).hex()
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()
    return f"{salt}${h}"

def verify_pw(password, stored):
    try:
        salt, h = stored.split("$", 1)
        calc = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()
        return _hmac.compare_digest(calc, h)
    except Exception:
        return False

def load_users():
    # returns {username: stored_hash}
    users = {}
    if os.path.exists(USER_FILE):
        with open(USER_FILE, "r") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = line.split(":", 1)
                if len(parts) == 2:
                    users[parts[0]] = parts[1]
    if not users:
        users = {"admin": hash_pw("admin123")}  # default; prothom login er por bodlao
    return users

def save_all_users(users_dict):
    with open(USER_FILE, "w") as f:
        for u, stored in users_dict.items():
            f.write(f"{u}:{stored}\n")

def append_user(username, password):
    with open(USER_FILE, "a") as f:
        f.write(f"{username}:{hash_pw(password)}\n")

# --- HACKER THEME UI STYLING ---
st.set_page_config(page_title="Terminal | Network Monitor", layout="wide")

st.markdown(f"""
    <style>
    .stApp {{
        background: linear-gradient(rgba(0, 0, 0, 0.85), rgba(0, 0, 0, 0.85)), 
                    url("data:image/jpg;base64,{img_base64}");
        background-size: cover;
        background-position: center;
        background-attachment: fixed;
        color: #00FF41;
        font-family: 'Courier New', Courier, monospace;
    }}
    input {{
        background-color: rgba(10, 10, 10, 0.7) !important;
        color: #00FF41 !important;
        border: 1px solid #00FF41 !important;
        box-shadow: 0 0 5px #00FF41;
    }}
    div[data-testid="stMetricValue"] {{
        color: #00FF41 !important;
        text-shadow: 0 0 10px #00FF41;
    }}
    .stButton>button {{
        background-color: rgba(0, 0, 0, 0.6) !important;
        color: #00FF41 !important;
        border: 1px solid #00FF41 !important;
        transition: 0.3s;
    }}
    .stButton>button:hover {{
        background-color: #00FF41 !important;
        color: #000000 !important;
        box-shadow: 0 0 20px #00FF41;
    }}
    .terminal-box {{
        background-color: rgba(5, 5, 5, 0.8);
        color: #00FF41;
        padding: 12px;
        border-radius: 5px;
        height: 180px;
        overflow-y: hidden;
        border: 1px solid #00FF41;
    }}
    section[data-testid="stSidebar"] {{
        background-color: rgba(0, 0, 0, 0.9) !important;
        border-right: 1px solid #00FF41;
    }}
    </style>
""", unsafe_allow_html=True)

# --- LOGIN & REGISTRATION ---
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False

def auth_page():
    st.title("📟 ACCESS_SYSTEM: - : _")
    _, center_col, _ = st.columns([1, 2, 1])
    with center_col:
        st.markdown("<div style='background:rgba(0,0,0,0.7); padding:20px; border-radius:10px; border:1px solid #00FF41;'>", unsafe_allow_html=True)
        tab1, tab2 = st.tabs(["[ AUTH_LOGIN ]", "[ NEW_AGENT ]"])
        
        with tab1:
            u_name = st.text_input("AGENT_ID")
            u_pass = st.text_input("PASS_KEY", type="password")
            if st.button("CONNECT_TO_GRID"):
                all_users = load_users()
                if u_name in all_users and verify_pw(u_pass, all_users[u_name]):
                    st.session_state.logged_in = True
                    st.session_state.current_user = u_name
                    st.rerun()
                else: st.error("!! IDENTITY_MISMATCH !!")

        with tab2:
            new_u = st.text_input("SET_AGENT_ID")
            new_p = st.text_input("SET_PASS_KEY", type="password")
            secret = st.text_input("MASTER_KEY", type="password")
            if st.button("EXECUTE_REGISTRATION"):
                if MASTER_SECRET_KEY and secret == MASTER_SECRET_KEY:
                    if new_u and new_p:
                        append_user(new_u, new_p)
                        st.success("> DATA_ENCRYPTED_SUCCESSFULLY")
                    else: st.warning("> DATA_MISSING")
                else: st.error("!! INVALID_MASTER_KEY !!")
        st.markdown("</div>", unsafe_allow_html=True)

# --- MAIN DASHBOARD ---
if not st.session_state.logged_in:
    auth_page()
else:
    # --- SIDEBAR: LOGOUT & AGENT REMOVAL ---
    st.sidebar.markdown(f"**ACTIVE_SESSION:** `{st.session_state.current_user}`")
    
    with st.sidebar.expander("🛠️ AGENT_TERMINATION_PROTOCOL"):
        all_current_users = load_users()
        user_to_del = st.selectbox("SELECT_AGENT", list(all_current_users.keys()))
        del_secret = st.text_input("ENTER_MASTER_KEY", type="password", key="del_sec")
        
        if st.button("TERMINATE_AGENT", use_container_width=True):
            if MASTER_SECRET_KEY and del_secret == MASTER_SECRET_KEY:
                if len(all_current_users) > 1:
                    if user_to_del in all_current_users:
                        del all_current_users[user_to_del]
                        save_all_users(all_current_users)
                        st.sidebar.success(f"> AGENT_{user_to_del}_WIPED")
                        if user_to_del == st.session_state.current_user:
                            st.session_state.logged_in = False
                        st.rerun()
                else:
                    st.sidebar.error("!! CANNOT_REMOVE_LAST_AGENT !!")
            else:
                st.sidebar.error("!! INVALID_MASTER_KEY !!")

    if st.sidebar.button("DISCONNECT_SESSION", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()

    # IP Database Functions (ENCRYPTED)
    def load_ips():
        if os.path.exists(DB_FILE):
            with open(DB_FILE, "r") as f: 
                return [decrypt_data(line.strip()) for line in f.readlines() if decrypt_data(line.strip())]
        return []

    def save_ips(ips):
        with open(DB_FILE, "w") as f:
            for ip in ips: 
                f.write(encrypt_data(ip) + "\n")

    if 'ip_list' not in st.session_state: st.session_state.ip_list = load_ips()
    if 'logs' not in st.session_state: st.session_state.logs = {ip: [] for ip in st.session_state.ip_list}
    if 'history' not in st.session_state: st.session_state.history = []

    st.title("🌐 TECHNONEXT_NETWORK_MONITORING_V3.0")
    col_add, col_exp = st.columns([2, 2])
    with col_add:
        new_ip = st.text_input("TARGET_NODE:", placeholder="IP_ADDR", label_visibility="collapsed")
        if st.button("APPEND_NODE"):
            if new_ip and new_ip not in st.session_state.ip_list:
                st.session_state.ip_list.append(new_ip)
                st.session_state.logs[new_ip] = []
                save_ips(st.session_state.ip_list)
                st.rerun()

    with col_exp:
        if st.session_state.history:
            df_log = pd.DataFrame(st.session_state.history)
            csv = df_log.to_csv(index=False).encode('utf-8')
            st.download_button("EXTRACT_LOGS (CSV)", data=csv, file_name="net_logs.csv", use_container_width=True)

    st.divider()

    # Metrics
    c1, c2, c3 = st.columns(3)
    total_m, online_m, offline_m = c1.empty(), c2.empty(), c3.empty()

    import re as _re, platform as _pf
    _HOST_RE = _re.compile(r"^[A-Za-z0-9._:-]{1,255}$")  # shudhu boidho char -> command injection bondho

    def get_ping_line(ip):
        ts = datetime.now().strftime('%H:%M:%S')
        if not _HOST_RE.match(ip):          # input validation
            return f"[{ts}] INVALID_TARGET", False
        count_flag = "-n" if _pf.system().lower() == "windows" else "-c"
        try:
            # shell=False + list args -> user input kokhono shell e jay na
            output = subprocess.check_output(
                ["ping", count_flag, "1", ip],
                stderr=subprocess.STDOUT, universal_newlines=True, timeout=3)
            if ("Reply from" in output) or (" bytes from " in output):
                line = next((l for l in output.split('\n') if ("Reply from" in l or "bytes from" in l)), "UP")
                return f"[{ts}] RECV < {line.strip()}", True
            return f"[{ts}] PKT_LOSS", False
        except Exception:
            return f"[{ts}] NO_ROUTE", False

    @st.fragment(run_every=2)
    def run_monitoring():
        on, off = 0, 0
        cols = st.columns(3)
        for idx, ip in enumerate(st.session_state.ip_list):
            with cols[idx % 3]:
                st.markdown("<div style='background:rgba(0,0,0,0.5); padding:10px; border-radius:5px;'>", unsafe_allow_html=True)
                h, b = st.columns([5, 1])
                h.markdown(f"**NODE: {ip}**")
                if b.button("X", key=f"del_{ip}"):
                    st.session_state.ip_list.remove(ip)
                    save_ips(st.session_state.ip_list)
                    st.rerun()
                
                log_entry, success = get_ping_line(ip)
                st.session_state.history.append({"Time": datetime.now(), "IP": ip, "Status": "On" if success else "Off"})
                if len(st.session_state.history) > 500: st.session_state.history.pop(0)
                
                if success: on += 1
                else: off += 1
                
                if ip not in st.session_state.logs: st.session_state.logs[ip] = []
                st.session_state.logs[ip].insert(0, log_entry)
                st.session_state.logs[ip] = st.session_state.logs[ip][:7]
                st.markdown(f"<div class='terminal-box'>{'<br>'.join(st.session_state.logs[ip])}</div>", unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)
        
        total_m.metric("NODES_TOTAL", len(st.session_state.ip_list))
        online_m.metric("NODES_ONLINE", on)
        offline_m.metric("NODES_OFFLINE", off)

    run_monitoring()