import streamlit as st
import requests
import time
import json
from datetime import datetime
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

# Page configuration
st.set_page_config(
    page_title="DarkTrace - Dead Man's Switch",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load custom CSS
with open('assets/style.css') as f:
    st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)

# API configuration
API_BASE_URL = "http://localhost:5000/api"

# Initialize session state
if 'token' not in st.session_state:
    st.session_state.token = None
if 'username' not in st.session_state:
    st.session_state.username = None
if 'auto_refresh' not in st.session_state:
    st.session_state.auto_refresh = False

def make_request(endpoint, method='GET', data=None, require_auth=True):
    """Make API request"""
    url = f"{API_BASE_URL}/{endpoint}"
    headers = {}
    
    if require_auth and st.session_state.token:
        headers['Authorization'] = f'Bearer {st.session_state.token}'
    
    try:
        if method == 'GET':
            response = requests.get(url, headers=headers, timeout=5)
        elif method == 'POST':
            response = requests.post(url, json=data, headers=headers, timeout=5)
        else:
            return None
        
        return response.json() if response.status_code in [200, 201] else None
    except Exception as e:
        st.error(f"🔌 Connection Error: Make sure backend is running on port 5000")
        return None

def login_page():
    """Premium Login Page"""
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("""
        <div style="text-align: center; padding: 40px 0;">
            <h1 style="font-size: 3rem;">🛡️ DarkTrace</h1>
            <p style="color: #888; margin-bottom: 40px;">AI-Enhanced Dead Man's Switch</p>
        </div>
        """, unsafe_allow_html=True)
        
        tab1, tab2 = st.tabs(["🔐 Login", "📝 Sign Up"])
        
        with tab1:
            with st.form("login_form"):
                username = st.text_input("Username", placeholder="Enter your username")
                password = st.text_input("Password", type="password", placeholder="Enter your password")
                location = st.text_input("📍 Current Location", placeholder="e.g., Home, Office, Cafe")
                device = st.text_input("💻 Device Info", placeholder="e.g., Chrome on Windows")
                
                if st.form_submit_button("Login", use_container_width=True):
                    if username and password:
                        with st.spinner("Authenticating..."):
                            response = make_request(
                                "login",
                                method='POST',
                                data={
                                    'username': username,
                                    'password': password,
                                    'location': location or "Unknown",
                                    'device': device or "Unknown"
                                },
                                require_auth=False
                            )
                            
                            if response and 'access_token' in response:
                                st.session_state.token = response['access_token']
                                st.session_state.username = response['username']
                                st.success("✅ Login successful!")
                                time.sleep(1)
                                st.rerun()
                            else:
                                st.error("❌ Invalid credentials. Please try again.")
                    else:
                        st.warning("Please enter username and password")
        
        with tab2:
            with st.form("signup_form"):
                username = st.text_input("Username", placeholder="Choose a username")
                email = st.text_input("Email", placeholder="your@email.com")
                password = st.text_input("Password", type="password", placeholder="Create a strong password")
                confirm_password = st.text_input("Confirm Password", type="password", placeholder="Confirm your password")
                
                if st.form_submit_button("Create Account", use_container_width=True):
                    if password != confirm_password:
                        st.error("❌ Passwords don't match!")
                    elif len(password) < 6:
                        st.error("❌ Password must be at least 6 characters!")
                    else:
                        with st.spinner("Creating account..."):
                            response = make_request(
                                "signup",
                                method='POST',
                                data={
                                    'username': username,
                                    'email': email,
                                    'password': password
                                },
                                require_auth=False
                            )
                            
                            if response:
                                st.success("✅ Account created successfully! Please login.")
                            else:
                                st.error("❌ Username already exists or invalid data.")

def create_risk_gauge(risk_score):
    """Create premium risk gauge chart"""
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=risk_score,
        title={'text': "Risk Score", 'font': {'size': 24, 'color': 'white'}},
        domain={'x': [0, 1], 'y': [0, 1]},
        number={'font': {'size': 50, 'color': 'white'}, 'suffix': "%"},
        gauge={
            'axis': {'range': [0, 100], 'tickwidth': 1, 'tickcolor': "white"},
            'bar': {'color': "#00d4ff", 'thickness': 0.3},
            'bgcolor': "rgba(0,0,0,0)",
            'borderwidth': 2,
            'bordercolor': "rgba(0,212,255,0.3)",
            'steps': [
                {'range': [0, 30], 'color': "rgba(0,255,0,0.2)"},
                {'range': [30, 70], 'color': "rgba(255,255,0,0.2)"},
                {'range': [70, 100], 'color': "rgba(255,0,0,0.2)"}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': risk_score
            }
        }
    ))
    
    fig.update_layout(
        height=300,
        paper_bgcolor='rgba(0,0,0,0)',
        font={'color': "white"},
        margin=dict(l=20, r=20, t=50, b=20)
    )
    
    return fig

def create_timeline_chart(checkin_history):
    """Create timeline of check-ins"""
    if checkin_history:
        df = pd.DataFrame(checkin_history)
        fig = px.line(df, x='timestamp', y='risk_score', 
                      title='Risk Score Timeline',
                      line_shape='spline')
        fig.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font={'color': 'white'},
            xaxis_title="Time",
            yaxis_title="Risk Score"
        )
        return fig
    return None

def main_dashboard():
    """Premium Main Dashboard"""
    # Sidebar
    with st.sidebar:
        st.markdown(f"""
        <div style="text-align: center; padding: 20px 0;">
            <h2>🛡️ DarkTrace</h2>
            <p style="color: #00d4ff;">Welcome, {st.session_state.username}!</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.divider()
        
        # Quick Actions
        st.markdown("### ⚡ Quick Actions")
        if st.button("✅ I Am Safe", use_container_width=True):
            with st.spinner("Recording check-in..."):
                response = make_request(
                    "checkin",
                    method='POST',
                    data={
                        'location': 'Current Location',
                        'device_info': 'Current Device'
                    }
                )
                if response:
                    st.success("✅ Check-in recorded!")
                    st.balloons()
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error("❌ Check-in failed!")
        
        st.divider()
        
        # Statistics
        st.markdown("### 📊 Statistics")
        status = make_request("status", method='GET')
        if status:
            st.metric("Trusted Contacts", status.get('contacts_count', 0))
            st.metric("Blockchain Status", "Valid" if status.get('blockchain_valid') else "Invalid")
        
        st.divider()
        
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.token = None
            st.session_state.username = None
            st.rerun()
    
    # Main content
    # Header
    st.markdown("""
    <div style="background: linear-gradient(135deg, #00d4ff20 0%, #7c4dff20 100%); 
                padding: 30px; 
                border-radius: 20px; 
                margin-bottom: 30px;">
        <h1 style="margin: 0;">AI-Enhanced Dead Man's Switch</h1>
        <p style="margin: 10px 0 0 0; color: #888;">Secure data release with automated risk detection</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Get current status
    status = make_request("status", method='GET')
    
    if status:
        # Top metrics row
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            last_checkin = status.get('last_checkin')
            if last_checkin:
                checkin_time = datetime.fromtimestamp(last_checkin).strftime('%Y-%m-%d %H:%M:%S')
                st.metric("🕐 Last Check-in", checkin_time)
            else:
                st.metric("🕐 Last Check-in", "Never")
        
        with col2:
            risk_score = status.get('risk_score', 0)
            risk_level = status.get('risk_level', 'LOW')
            risk_icon = status.get('risk_icon', '🟢')
            st.metric("⚠️ Risk Score", f"{risk_score}% {risk_icon}", delta=risk_level)
        
        with col3:
            if status.get('trigger_active', False):
                stage = status.get('trigger_stage', 0)
                st.warning(f"🚨 TRIGGER ACTIVE - Stage {stage}")
                countdown = status.get('countdown', 0)
                if countdown > 0:
                    st.metric("⏰ Countdown", f"{countdown:.1f}s")
            else:
                st.success("✅ System Nominal")
                st.metric("⏰ Countdown", "Inactive")
        
        with col4:
            st.metric("🔗 Blockchain", "Valid" if status.get('blockchain_valid') else "Invalid")
        
        # Risk gauge and trigger status
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.plotly_chart(create_risk_gauge(risk_score), use_container_width=True)
        
        with col2:
            if status.get('trigger_active', False):
                st.markdown(f"""
                <div class="emergency-alert" style="background: linear-gradient(135deg, #ff3366 0%, #ff6b3d 100%); 
                            padding: 20px; 
                            border-radius: 15px; 
                            text-align: center;">
                    <h2>🚨 EMERGENCY PROTOCOL ACTIVE</h2>
                    <p style="font-size: 48px; font-weight: bold; margin: 20px 0;">Stage {status.get('trigger_stage', 0)}/3</p>
                    <p>Countdown: {status.get('countdown', 0):.1f} seconds</p>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div style="background: linear-gradient(135deg, #00ff8820 0%, #00d4ff20 100%); 
                            padding: 20px; 
                            border-radius: 15px; 
                            text-align: center;">
                    <h2>✅ System Secure</h2>
                    <p style="font-size: 24px; margin: 20px 0;">No active threats detected</p>
                    <p>Risk Level: {risk_level} {risk_icon}</p>
                </div>
                """, unsafe_allow_html=True)
    
    # Main tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📦 Data Vault", "👥 Trusted Contacts", "📋 Blockchain Audit", "⚙️ Settings"])
    
    # Tab 1: Data Vault
    with tab1:
        st.markdown("### 🔐 Secure Data Vault")
        st.info("All data is encrypted using AES-256 before storage. Only you can decrypt with your password.")
        
        col1, col2 = st.columns(2)
        
        with col1:
            with st.expander("📤 Store New Data", expanded=True):
                with st.form("store_data"):
                    sensitive_text = st.text_area(
                        "Sensitive Information",
                        height=150,
                        placeholder="Enter any sensitive data you want to protect..."
                    )
                    encrypt_password = st.text_input(
                        "Encryption Password",
                        type="password",
                        help="Remember this password! You'll need it to decrypt the data."
                    )
                    
                    if st.form_submit_button("🔒 Encrypt & Store", use_container_width=True):
                        if sensitive_text and encrypt_password:
                            with st.spinner("Encrypting and storing..."):
                                response = make_request(
                                    "store-data",
                                    method='POST',
                                    data={
                                        'sensitive_text': sensitive_text,
                                        'password': encrypt_password
                                    }
                                )
                                if response:
                                    st.success("✅ Data encrypted and stored securely!")
                                    st.balloons()
                                else:
                                    st.error("❌ Failed to store data")
                        else:
                            st.warning("Please enter both data and password")
        
        with col2:
            with st.expander("📥 Retrieve Data", expanded=True):
                with st.form("retrieve_data"):
                    decrypt_password = st.text_input(
                        "Decryption Password",
                        type="password",
                        placeholder="Enter your encryption password"
                    )
                    
                    if st.form_submit_button("🔓 Decrypt & Retrieve", use_container_width=True):
                        if decrypt_password:
                            with st.spinner("Decrypting..."):
                                response = make_request(
                                    "retrieve-data",
                                    method='POST',
                                    data={'password': decrypt_password}
                                )
                                if response and 'data' in response:
                                    st.success("✅ Data decrypted successfully!")
                                    st.text_area(
                                        "Decrypted Data",
                                        response['data'],
                                        height=200,
                                        disabled=True
                                    )
                                else:
                                    st.error("❌ Decryption failed! Wrong password or no data found.")
                        else:
                            st.warning("Please enter decryption password")
    
    # Tab 2: Trusted Contacts
    with tab2:
        st.markdown("### 👥 Trusted Emergency Contacts")
        st.info("These contacts will receive alerts if the dead man's switch is triggered.")
        
        col1, col2 = st.columns(2)
        
        with col1:
            with st.form("add_contact"):
                contact_name = st.text_input("Contact Name", placeholder="John Doe")
                contact_email = st.text_input("Email Address", placeholder="john@example.com")
                
                if st.form_submit_button("➕ Add Contact", use_container_width=True):
                    if contact_name and contact_email:
                        response = make_request(
                            "add-contact",
                            method='POST',
                            data={
                                'name': contact_name,
                                'email': contact_email
                            }
                        )
                        if response:
                            st.success(f"✅ Added {contact_name} to trusted contacts!")
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error("❌ Failed to add contact")
                    else:
                        st.warning("Please fill all fields")
        
        with col2:
            st.markdown("#### Current Contacts")
            contacts_response = make_request("contacts", method='GET')
            
            if contacts_response and 'contacts' in contacts_response:
                for contact in contacts_response['contacts']:
                    st.markdown(f"""
                    <div style="background: rgba(0,212,255,0.1); 
                                padding: 15px; 
                                border-radius: 12px; 
                                margin-bottom: 10px;
                                border-left: 3px solid #00d4ff;">
                        <strong>{contact.get('name', 'Unknown')}</strong><br>
                        📧 {contact['email']}
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("No trusted contacts added yet. Add your emergency contacts above.")
    
    # Tab 3: Blockchain Audit
    with tab3:
        st.markdown("### 🔗 Immutable Blockchain Audit Log")
        st.info("All critical actions are logged to an immutable blockchain for forensic analysis.")
        
        logs_response = make_request("blockchain-logs", method='GET')
        
        if logs_response:
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Blockchain Length", logs_response.get('chain_length', 0))
            with col2:
                st.metric("Status", "✅ Valid" if logs_response.get('chain_valid') else "❌ Tampered")
            with col3:
                st.metric("User Logs", len(logs_response.get('logs', [])))
            
            st.divider()
            
            for log in logs_response.get('logs', [])[-10:]:
                with st.expander(f"📦 Block #{log['index']} - {log['timestamp']}"):
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.json(log['data'])
                    with col2:
                        st.text(f"Hash: {log['hash'][:20]}...")
                        st.text(f"Prev: {log['previous_hash'][:20]}...")
    
    # Tab 4: Settings
    with tab4:
        st.markdown("### ⚙️ System Settings")
        
        st.subheader("🔄 Check-in Configuration")
        st.info("Regular check-ins keep your data safe. Missed check-ins trigger the dead man's switch.")
        
        if st.button("✅ Perform Check-in Now", use_container_width=True):
            with st.spinner("Recording check-in..."):
                response = make_request(
                    "checkin",
                    method='POST',
                    data={
                        'location': 'Manual Check-in',
                        'device_info': 'Dashboard'
                    }
                )
                if response:
                    st.success("✅ Check-in recorded successfully!")
                    st.balloons()
                else:
                    st.error("❌ Check-in failed!")
        
        st.divider()
        
        st.subheader("🎮 Manual Trigger Test")
        st.warning("⚠️ This will simulate trigger conditions for testing purposes.")
        
        if st.button("🚨 Test Trigger System", use_container_width=True):
            with st.spinner("Evaluating trigger conditions..."):
                response = make_request("evaluate-trigger", method='POST')
                if response:
                    st.warning("Trigger evaluation completed! Check dashboard for status changes.")
                    st.info(f"Trigger Active: {response.get('trigger_active')}, Stage: {response.get('stage')}")
                else:
                    st.error("Failed to evaluate trigger")

def main():
    if not st.session_state.token:
        login_page()
    else:
        main_dashboard()

if __name__ == "__main__":
    main()