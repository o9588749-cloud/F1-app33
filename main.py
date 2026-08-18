import os
import re
import requests
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

class F1TVClient:
    def __init__(self):
        self.base_url = "https://api.formula1.com"
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Content-Type": "application/json",
            "apikey": "fCUCYGAepLYB8S99Z0v06U2vB0S62S9i"
        })
        self.auth_token = None

    def login(self, username, password):
        login_url = f"{self.base_url}/v2/account/subscriber/authenticate/by-password"
        payload = {"login": username, "password": password}
        try:
            res = self.session.post(login_url, json=payload, timeout=10)
            if res.status_code == 200:
                data = res.json()
                self.auth_token = data.get("subscriberToken") or data.get("sessionId")
                return True, "تم تسجيل الدخول بنجاح!"
            return False, f"فشل تسجيل الدخول: {res.status_code}"
        except Exception as e:
            return False, str(e)

    def get_seasons(self):
        # يجيب المجموعات والمواسم المتاحة
        url = f"{self.base_url}/v2/content/videogallery/seasons"
        headers = {"asc-auth-token": self.auth_token} if self.auth_token else {}
        try:
            res = self.session.get(url, headers=headers, timeout=10)
            return res.json() if res.status_code == 200 else []
        except:
            return []

f1_client = F1TVClient()

# واجهة المستخدم الرسومية (HTML/JS)
HTML_LAYOUT = """
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>F1 TV Stream Extractor</title>
    <style>
        body { font-family: system-ui, sans-serif; background: #121212; color: #fff; padding: 20px; max-width: 600px; margin: auto; }
        .card { background: #1e1e1e; padding: 20px; border-radius: 12px; margin-bottom: 20px; border: 1px solid #333; }
        h2 { color: #e10600; margin-top: 0; }
        input, select, button { width: 100%; padding: 12px; margin: 8px 0; border-radius: 6px; border: 1px solid #444; background: #2a2a2a; color: #fff; box-sizing: border-box; }
        button { background: #e10600; color: white; font-weight: bold; border: none; cursor: pointer; }
        button:hover { background: #b30500; }
        pre { background: #000; padding: 12px; border-radius: 6px; overflow-x: auto; font-size: 12px; color: #00ff66; white-space: pre-wrap; }
    </style>
</head>
<body>

    <div class="card">
        <h2>تسجيل الدخول إلى F1 TV</h2>
        <input type="email" id="email" placeholder="البريد الإلكتروني">
        <input type="password" id="pass" placeholder="كلمة السر">
        <button onclick="login()">دخول</button>
        <p id="auth-status"></p>
    </div>

    <div class="card" id="browser-card" style="display:none;">
        <h2>اختيار السباق والبث</h2>
        <label>حدد الموسم:</label>
        <select id="season-select" onchange="loadEvents()">
            <option value="2026">2026</option>
            <option value="2025">2025</option>
            <option value="2024">2024</option>
        </select>

        <label>حدد الجائزة الكبرى (Grand Prix):</label>
        <select id="event-select" onchange="loadSessions()">
            <option value="">اختر السباق...</option>
        </select>

        <label>نوع الحصة / الكاميرا:</label>
        <select id="stream-select">
            <option value="">Main Feed (البث الرئيسي)</option>
            <option value="driver">Driver Onboard (كاميرات السائقين)</option>
        </select>

        <label>تحديد وقت القص (من - إلى):</label>
        <div style="display:flex; gap:10px;">
            <input type="text" id="start-time" placeholder="00:10:00" value="00:00:00">
            <input type="text" id="end-time" placeholder="00:20:00" value="00:10:00">
        </div>

        <button onclick="generateCommand()">استخراج أمر التحميل</button>
    </div>

    <div class="card" id="result-card" style="display:none;">
        <h2>أمر التحميل الجاهز (N_m3u8DL-RE)</h2>
        <pre id="command-output"></pre>
        <button onclick="copyCommand()">نسخ الأمر</button>
    </div>

<script>
async function login() {
    const email = document.getElementById('email').value;
    const pass = document.getElementById('pass').value;
    const status = document.getElementById('auth-status');
    status.innerText = "جاري الاتصال...";

    const res = await fetch('/api/login', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON-Stringify({email, pass})
    });
    const data = await res.json();
    status.innerText = data.message;
    
    if(data.success) {
        document.getElementById('browser-card').style.display = 'block';
    }
}

async function generateCommand() {
    const start = document.getElementById('start-time').value;
    const end = document.getElementById('end-time').value;

    const res = await fetch('/api/get-command', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON-Stringify({start, end})
    });
    const data = await res.json();
    
    document.getElementById('result-card').style.display = 'block';
    document.getElementById('command-output').innerText = data.command;
}

function copyCommand() {
    const text = document.getElementById('command-output').innerText;
    navigator.clipboard.writeText(text);
    alert("تم نسخ الأمر بنجاح!");
}
</script>
</body>
</html>
"""

@app.route('/')
def home():
    return render_template_string(HTML_LAYOUT)

@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.json
    success, msg = f1_client.login(data.get('email'), data.get('pass'))
    return jsonify({"success": success, "message": msg})

@app.route('/api/get-command', methods=['POST'])
def api_get_command():
    data = request.json
    token = f1_client.auth_token or "YOUR_TOKEN"
    start = data.get('start', '00:00:00')
    end = data.get('end', '00:10:00')
    
    # بناء أمر التحميل تلقائياً
    cmd = f'N_m3u8DL-RE "STREAM_URL" --header "Authorization: Bearer {token}" --time-range {start}-{end} -M format=mp4 -o "F1_Session"'
    return jsonify({"command": cmd})

if __name__ == '__main__':
    app.run(debug=True)
