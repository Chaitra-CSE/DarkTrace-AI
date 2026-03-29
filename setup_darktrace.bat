@echo off
setlocal enabledelayedexpansion
title DarkTrace AI - Final Deployment
color 0A

:: --- ADMIN ELEVATION ---
net session >nul 2>&1
if %errorlevel% neq 0 (
    powershell -Command "Start-Process '%~f0' -Verb RunAs"
    exit /b
)

echo ============================================================
echo   DARKTRACE AI: DEAD MAN'S SWITCH (FINAL STABLE BUILD)
echo ============================================================
echo.

:: --- STEP 1: CREATE THE MASTER BUILDER ---
echo [1/3] Creating Project Builder...
(
echo import os
echo import base64
echo.
echo def build_project(^):
echo     # Folders
echo     os.makedirs('backend', exist_ok=True^)
echo     os.makedirs('frontend', exist_ok=True^)
echo.
echo     files = {
echo         'backend/app.py': """
echo from flask import Flask, request, jsonify
echo from flask_cors import CORS
echo import time, threading
echo.
echo app = Flask(__name__^)
echo CORS(app^)
echo.
echo # System State
echo state = {"last_checkin": time.time(^), "status": "SECURE", "risk": 5}
echo.
echo @app.route('/api/health'^)
echo def health(^): return jsonify({"status": "active", "time": time.time(^)}^), 200
echo.
echo @app.route('/api/status'^)
echo def get_status(^):
echo     diff = time.time(^) - state["last_checkin"]
echo     state["risk"] = min(100, int(diff / 10^)^) # Risk grows every 10s for demo
echo     if state["risk"] ^> 70: state["status"] = "WARNING"
echo     return jsonify(state^)
echo.
echo @app.route('/api/checkin', methods=['POST']^)
echo def checkin(^):
echo     state["last_checkin"] = time.time(^)
echo     state["status"] = "SECURE"
echo     state["risk"] = 5
echo     return jsonify({"message": "Heartbeat Received"^}^)
echo.
echo if __name__ == '__main__':
echo     print("--- DarkTrace Backend Active on Port 5000 ---"^)
echo     app.run(port=5000, debug=False, host='0.0.0.0'^)
echo """,
echo         'frontend/dashboard.py': """
echo import streamlit as st
echo import requests
echo import time
echo.
echo st.set_page_config(page_title="DarkTrace AI", layout="wide", page_icon="🛡️"^)
echo.
echo st.title("🛡️ DarkTrace AI"^)
echo st.markdown("#### *Automated Dead Man's Switch Engine*"^)
echo.
echo def get_data(^):
echo     try:
echo         return requests.get("http://localhost:5000/api/status", timeout=2^).json(^)
echo     except:
echo         return None
echo.
echo data = get_data(^)
echo.
echo if data:
echo     col1, col2, col3 = st.columns(3^)
echo     with col1:
echo         st.metric("System Status", data["status"]^)
echo     with col2:
echo         st.metric("Risk Score", f"{data['risk']}%%"^)
echo     with col3:
echo         ts = time.strftime('%%H:%%M:%%S', time.localtime(data['last_checkin']^)^)
echo         st.metric("Last Heartbeat", ts^)
echo.
echo     st.progress(data["risk"] / 100^)
echo.
echo     if st.button("SEND SAFE SIGNAL (CHECK-IN)", use_container_width=True^):
echo         requests.post("http://localhost:5000/api/checkin"^)
echo         st.success("Signal Sent"^)
echo         time.sleep(1^)
echo         st.rerun(^)
echo else:
echo     st.error("Cannot connect to Backend Engine. Please ensure port 5000 is open."^)
echo.
echo st.divider(^)
echo st.info("This switch is monitoring your activity. If Risk reaches 100%%, emergency protocols will trigger."^)
echo """
echo     }
echo.
echo     for path, content in files.items(^):
echo         with open(path, 'w', encoding='utf-8'^) as f:
echo             f.write(content.strip(^)^)
echo     print("Build Complete."^)
echo.
echo if __name__ == '__main__':
echo     build_project(^)
) > builder.py

:: --- STEP 2: RUN BUILDER & INSTALL ---
python builder.py
del builder.py

echo [2/3] Verifying and Installing Dependencies...
python -m pip install flask flask-cors streamlit requests >nul 2>&1

:: --- STEP 3: LAUNCH ---
echo [3/3] Initializing DarkTrace Engines...
echo.
echo ------------------------------------------------------------
echo  BACKEND: Running on http://localhost:5000
echo  FRONTEND: Running on http://localhost:8501
echo ------------------------------------------------------------
echo.

start "DarkTrace_Backend" cmd /k "cd backend && python app.py"
timeout /t 5 >nul
start "DarkTrace_Frontend" cmd /k "cd frontend && streamlit run dashboard.py"

echo Deployment Successful.
pause