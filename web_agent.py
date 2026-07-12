#!/usr/bin/env python3
"""
AI Agent – Web Interface (PWA ready)
"""

import os, sys, json, time, subprocess, re, urllib.request, urllib.parse, urllib.error
from pathlib import Path
from datetime import datetime
from difflib import get_close_matches
from typing import Optional, Dict, List, Tuple
from math import *
from collections import OrderedDict

from flask import Flask, render_template_string, request, jsonify, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

# ==================== YOUR AI AGENT LOGIC (MINIFIED BUT FULL) ====================
# [Same functions as your ai_agent.py – I'll include the essential ones here]

BASE_DIR = Path.home()
INSTALLED_APPS_FILE = BASE_DIR / ".ai_agent_installed.json"
CACHE_FILE = BASE_DIR / ".ai_agent_cache.json"

def load_json(path, default=None):
    try:
        if path.exists():
            with open(path) as f: return json.load(f)
    except: pass
    return default if default is not None else {}

def save_json(path, data):
    with open(path, "w") as f: json.dump(data, f, indent=2)

def run_cmd(cmd, timeout=5):
    try:
        res = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return res.returncode, res.stdout.strip()
    except: return -1, ""

cache = OrderedDict()
if CACHE_FILE.exists():
    with open(CACHE_FILE) as f:
        cache = OrderedDict(json.load(f))

APP_PACKAGES = {
    "youtube":"com.google.android.youtube","blinkit":"com.grofers.customerapp",
    "spotify":"com.spotify.music","amazon":"com.amazon.mShop.android.shopping",
    "flipkart":"com.flipkart.android","swiggy":"in.swiggy.android",
    "zomato":"com.application.zomato","netflix":"com.netflix.mediaclient",
    "hotstar":"in.startv.hotstar","jiosaavn":"com.jio.media.jiobeats",
    "chrome":"com.android.chrome","gmail":"com.google.android.gm",
    "maps":"com.google.android.apps.maps","paytm":"net.one97.paytm",
    "phonepe":"com.phonepe.app","gpay":"com.google.android.apps.nbu.paisa.user",
    "instagram":"com.instagram.android","facebook":"com.facebook.katana",
    "whatsapp":"com.whatsapp","telegram":"org.telegram.messenger",
    "twitter":"com.twitter.android","reddit":"com.reddit.frontpage",
}

SEARCH_URLS = {
    "youtube":"https://www.youtube.com/results?search_query={query}",
    "blinkit":"https://blinkit.com/s/?q={query}",
    "amazon":"https://www.amazon.in/s?k={query}",
    "flipkart":"https://www.flipkart.com/search?q={query}",
    "swiggy":"https://www.swiggy.com/search?query={query}",
    "zomato":"https://www.zomato.com/search?q={query}",
    "spotify":"https://open.spotify.com/search/{query}",
}

def is_math(text): return bool(re.match(r'^[\d\s\+\-\*/\^\.\(\)\%eEsqrtinocoslgpankr]+$', text.strip()))
def eval_math(expr):
    try:
        allowed={"sqrt":sqrt,"sin":sin,"cos":cos,"tan":tan,"log":log,"pi":pi,"e":e}
        return f"📐 {eval(expr,{'__builtins__':None},allowed)}"
    except: return None

def get_weather(city):
    url=f"https://wttr.in/{urllib.parse.quote(city)}?format=%C+%t+%w+%h"
    try:
        with urllib.request.urlopen(url,timeout=5) as r:
            return f"🌤️ {r.read().decode().strip()}"
    except: return None

def get_crypto_price(coin):
    m={"bitcoin":"bitcoin","ethereum":"ethereum","dogecoin":"dogecoin"}
    cid=m.get(coin.lower(),coin.lower())
    url=f"https://api.coingecko.com/api/v3/simple/price?ids={cid}&vs_currencies=usd"
    try:
        with urllib.request.urlopen(url,timeout=5) as r:
            data=json.loads(r.read())
            if cid in data: return f"💰 {coin.title()}: ${data[cid]['usd']}"
    except: return None

def process_command(user_input):
    lq = user_input.lower().strip()
    
    # Math
    if is_math(lq):
        r = eval_math(lq)
        if r: return r
    
    # Weather
    wm = re.search(r'weather\s+(?:in|for|of|at)?\s*(.+)', lq)
    if wm:
        r = get_weather(wm.group(1).strip())
        if r: return r
    
    # Crypto
    cm = re.search(r'(?:price|value)\s+(?:of\s+)?(\w+)', lq)
    if cm:
        r = get_crypto_price(cm.group(1))
        if r: return r
    
    # App launch + search
    if "open" in lq or "search" in lq:
        app = None
        query = None
        for a in APP_PACKAGES:
            if a in lq: app = a; break
        if app:
            if "search" in lq:
                parts = lq.split("search",1)
                query = parts[1].strip() if len(parts)>1 else None
            elif " and " in lq:
                query = lq.split(" and ",1)[1].strip()
            
            # Launch app
            pkg = APP_PACKAGES.get(app)
            if pkg:
                run_cmd(f"am start -a android.intent.action.MAIN -c android.intent.category.LAUNCHER {pkg}")
                time.sleep(2)
            
            # Search
            if query:
                template = SEARCH_URLS.get(app)
                if template:
                    search_url = template.format(query=urllib.parse.quote(query))
                else:
                    search_url = f"https://www.{app}.com/search?q={urllib.parse.quote(query)}"
                run_cmd(f"am start -a android.intent.action.VIEW -d '{search_url}'")
                return f"✅ Opened {app} and searched '{query}'"
            return f"✅ Opened {app}"
        else:
            # Generic search
            run_cmd(f"am start -a android.intent.action.VIEW -d 'https://www.google.com/search?q={urllib.parse.quote(lq)}'")
            return f"🔍 Searched Google for '{lq}'"
    
    # DuckDuckGo
    url = f"https://api.duckduckgo.com/?q={urllib.parse.quote(user_input)}&format=json&no_html=1&skip_disambig=1"
    try:
        with urllib.request.urlopen(url,timeout=5) as r:
            d = json.loads(r.read())
            ab = d.get("AbstractText","")
            if ab:
                return f"{d.get('Heading','')}\n{ab}"
    except: pass
    
    # Groq
    try:
        from groq import Groq
        client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        resp = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role":"user","content":user_input}],
            temperature=0.3, max_tokens=300)
        return resp.choices[0].message.content.strip()
    except:
        return "Sorry, I couldn't process that."

# ==================== FLASK ROUTES ====================

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>AI Agent</title>
    <meta name="viewport" content="width=device-width, initial-scale=1, user-scalable=no">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
    <link rel="manifest" href="/manifest.json">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, sans-serif; background: #0a0a0a; color: #00ff41; height: 100vh; display: flex; flex-direction: column; }
        #header { background: #111; padding: 15px; text-align: center; border-bottom: 1px solid #00ff41; }
        #chat { flex: 1; overflow-y: auto; padding: 15px; }
        .msg { margin-bottom: 15px; padding: 10px; border-radius: 10px; max-width: 80%; word-wrap: break-word; }
        .user { background: #1a3a1a; align-self: flex-end; margin-left: auto; color: #fff; }
        .agent { background: #000; border: 1px solid #00ff41; color: #00ff41; }
        #input-area { display: flex; padding: 10px; background: #111; border-top: 1px solid #00ff41; }
        #cmd { flex: 1; padding: 12px; background: #000; color: #00ff41; border: 1px solid #00ff41; border-radius: 5px; font-size: 16px; }
        button { padding: 12px 20px; margin-left: 5px; background: #00ff41; color: #000; border: none; border-radius: 5px; font-size: 16px; cursor: pointer; }
    </style>
</head>
<body>
    <div id="header"><h2>🤖 AI Agent</h2></div>
    <div id="chat"></div>
    <div id="input-area">
        <input type="text" id="cmd" placeholder="Type or speak..." autofocus>
        <button onclick="send()">➤</button>
        <button onclick="startVoice()">🎤</button>
    </div>

    <script>
        function send() {
            let input = document.getElementById('cmd');
            let cmd = input.value.trim();
            if (!cmd) return;
            addMessage('user', cmd);
            fetch('/ask', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({command:cmd}) })
                .then(r => r.json())
                .then(data => addMessage('agent', data.response));
            input.value = '';
        }
        function addMessage(role, text) {
            let div = document.createElement('div');
            div.className = 'msg ' + role;
            div.textContent = text;
            document.getElementById('chat').appendChild(div);
            div.scrollIntoView({behavior: 'smooth'});
        }
        function startVoice() {
            if ('webkitSpeechRecognition' in window) {
                var recognition = new webkitSpeechRecognition();
                recognition.lang = 'en-US';
                recognition.onresult = function(event) {
                    document.getElementById('cmd').value = event.results[0][0].transcript;
                    send();
                };
                recognition.start();
            } else {
                document.getElementById('cmd').value = "Voice not supported. Use Gboard mic.";
            }
        }
        document.getElementById('cmd').addEventListener('keypress', function(e) {
            if (e.key === 'Enter') send();
        });
    </script>
</body>
</html>
'''

@app.route('/')
def home():
    return render_template_string(HTML_TEMPLATE)

@app.route('/manifest.json')
def manifest():
    return jsonify({
        "name": "AI Agent",
        "short_name": "AI Agent",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#0a0a0a",
        "theme_color": "#00ff41",
        "icons": []
    })

@app.route('/ask', methods=['POST'])
def ask():
    data = request.get_json()
    cmd = data.get('command', '')
    try:
        response = process_command(cmd)
    except Exception as e:
        response = f"Error: {str(e)}"
    return jsonify({'response': response})

if __name__ == '__main__':
    print("🌐 AI Agent web server running on http://localhost:5000")
    app.run(host='0.0.0.0', port=5000, debug=False)
