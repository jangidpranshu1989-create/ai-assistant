#!/usr/bin/env python3
"""
AI Agent – Premium Web Interface with Modern UI
"""

import os, sys, json, time, subprocess, re, urllib.request, urllib.parse, urllib.error
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Tuple
from math import *
from collections import OrderedDict

from flask import Flask, render_template_string, request, jsonify, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

# ==================== AGENT CORE ====================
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

def get_knowledge(query):
    url = f"https://api.duckduckgo.com/?q={urllib.parse.quote(query)}&format=json&no_html=1&skip_disambig=1"
    try:
        with urllib.request.urlopen(url,timeout=5) as r:
            d = json.loads(r.read())
            ab = d.get("AbstractText","")
            if ab:
                return f"{d.get('Heading','')}\n{ab}"
    except: pass
    
    try:
        from groq import Groq
        client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        resp = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role":"user","content":query}],
            temperature=0.3, max_tokens=300)
        return resp.choices[0].message.content.strip()
    except:
        return "I'm here to help! What would you like to know?"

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
    if "open" in lq or "launch" in lq:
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
            
            pkg = APP_PACKAGES.get(app)
            if pkg:
                run_cmd(f"am start -a android.intent.action.MAIN -c android.intent.category.LAUNCHER {pkg}")
                time.sleep(2)
            
            if query:
                template = SEARCH_URLS.get(app)
                if template:
                    search_url = template.format(query=urllib.parse.quote(query))
                else:
                    search_url = f"https://www.{app}.com/search?q={urllib.parse.quote(query)}"
                run_cmd(f"am start -a android.intent.action.VIEW -d '{search_url}'")
                return f"✅ Opened {app} and searched for '{query}'"
            return f"✅ Opened {app}"
    
    # Knowledge
    return get_knowledge(user_input)

# ==================== PREMIUM UI TEMPLATE ====================
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no, viewport-fit=cover">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
    <meta name="theme-color" content="#6366F1">
    <link rel="manifest" href="/manifest.json">
    <title>AI Agent – Your Smart Assistant</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        :root {
            --primary: #6366F1;
            --primary-light: #818CF8;
            --primary-dark: #4F46E5;
            --bg: #F8FAFC;
            --card: #FFFFFF;
            --text: #1E293B;
            --text-secondary: #64748B;
            --border: #E2E8F0;
            --success: #10B981;
            --warning: #F59E0B;
            --danger: #EF4444;
            --purple: #8B5CF6;
            --pink: #EC4899;
            --orange: #F97316;
            --teal: #14B8A6;
            --blue: #3B82F6;
            --indigo: #6366F1;
            --shadow-sm: 0 1px 3px rgba(0,0,0,0.1);
            --shadow: 0 4px 6px rgba(0,0,0,0.07);
            --shadow-lg: 0 10px 25px rgba(0,0,0,0.1);
            --radius-sm: 8px;
            --radius: 12px;
            --radius-lg: 16px;
            --radius-xl: 20px;
        }

        * { margin: 0; padding: 0; box-sizing: border-box; }

        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: var(--bg);
            color: var(--text);
            max-width: 430px;
            margin: 0 auto;
            min-height: 100vh;
            position: relative;
            overflow-x: hidden;
        }

        /* Status Bar */
        .status-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 14px 20px 8px;
            font-size: 14px;
            font-weight: 600;
            color: var(--text);
        }
        .status-icons { display: flex; gap: 6px; align-items: center; }
        .status-icons i { font-size: 12px; }

        /* Header */
        .header {
            padding: 8px 20px 16px;
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
        }
        .header-text h1 {
            font-size: 26px;
            font-weight: 700;
            line-height: 1.3;
            color: var(--text);
        }
        .header-text p {
            font-size: 15px;
            color: var(--text-secondary);
            margin-top: 4px;
        }
        .avatar {
            width: 48px;
            height: 48px;
            border-radius: 50%;
            background: linear-gradient(135deg, var(--primary), var(--purple));
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-size: 20px;
            box-shadow: 0 4px 12px rgba(99,102,241,0.3);
        }

        /* Quick Actions Cards */
        .section-title {
            padding: 0 20px;
            font-size: 17px;
            font-weight: 600;
            margin-bottom: 12px;
            color: var(--text);
        }
        .cards-scroll {
            display: flex;
            gap: 12px;
            padding: 0 20px 20px;
            overflow-x: auto;
            scroll-snap-type: x mandatory;
            -webkit-overflow-scrolling: touch;
            scrollbar-width: none;
        }
        .cards-scroll::-webkit-scrollbar { display: none; }

        .card {
            min-width: 140px;
            padding: 16px;
            border-radius: var(--radius-lg);
            color: white;
            cursor: pointer;
            scroll-snap-align: start;
            transition: transform 0.2s, box-shadow 0.2s;
            position: relative;
            overflow: hidden;
        }
        .card:active { transform: scale(0.96); }
        .card::before {
            content: '';
            position: absolute;
            top: -20px;
            right: -20px;
            width: 80px;
            height: 80px;
            border-radius: 50%;
            background: rgba(255,255,255,0.15);
        }
        .card-icon {
            font-size: 28px;
            margin-bottom: 10px;
            position: relative;
        }
        .card-title {
            font-size: 14px;
            font-weight: 600;
            position: relative;
        }
        .card-subtitle {
            font-size: 11px;
            opacity: 0.85;
            margin-top: 4px;
            position: relative;
        }

        .card-study { background: linear-gradient(135deg, #667eea, #764ba2); }
        .card-inspire { background: linear-gradient(135deg, #f093fb, #f5576c); }
        .card-apiex { background: linear-gradient(135deg, #4facfe, #00f2fe); }
        .card-code { background: linear-gradient(135deg, #667eea, #4f46e5); }
        .card-facts { background: linear-gradient(135deg, #43e97b, #38f9d7); }
        .card-quiz { background: linear-gradient(135deg, #fa709a, #fee140); }

        /* Chat Area */
        .chat-container {
            padding: 0 20px;
            display: flex;
            flex-direction: column;
            gap: 12px;
            margin-bottom: 20px;
            max-height: 400px;
            overflow-y: auto;
        }
        .chat-bubble {
            max-width: 85%;
            padding: 12px 16px;
            border-radius: var(--radius-lg);
            font-size: 14px;
            line-height: 1.5;
            animation: fadeIn 0.3s ease;
            word-wrap: break-word;
        }
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .chat-user {
            background: #F1F5F9;
            color: var(--text);
            align-self: flex-start;
            border-bottom-left-radius: 4px;
        }
        .chat-agent {
            background: linear-gradient(135deg, var(--primary), var(--purple));
            color: white;
            align-self: flex-end;
            border-bottom-right-radius: 4px;
        }
        .chat-time {
            font-size: 10px;
            opacity: 0.6;
            margin-top: 4px;
        }

        /* Action Buttons */
        .action-buttons {
            display: flex;
            gap: 10px;
            padding: 0 20px 12px;
        }
        .btn {
            padding: 14px 20px;
            border-radius: var(--radius-xl);
            border: none;
            font-family: 'Inter', sans-serif;
            font-weight: 600;
            font-size: 14px;
            cursor: pointer;
            transition: all 0.2s;
            display: flex;
            align-items: center;
            gap: 8px;
            justify-content: center;
        }
        .btn:active { transform: scale(0.97); }
        .btn-primary {
            flex: 1;
            background: linear-gradient(135deg, var(--primary), var(--primary-dark));
            color: white;
            box-shadow: 0 4px 15px rgba(99,102,241,0.3);
        }
        .btn-secondary {
            background: var(--card);
            color: var(--primary);
            border: 2px solid var(--border);
            box-shadow: var(--shadow-sm);
        }

        /* Try Now */
        .try-now {
            margin: 0 20px 16px;
            padding: 14px;
            background: linear-gradient(135deg, #1E293B, #334155);
            color: white;
            border-radius: var(--radius-lg);
            text-align: center;
            font-weight: 600;
            cursor: pointer;
            box-shadow: var(--shadow-lg);
            transition: transform 0.2s;
        }
        .try-now:active { transform: scale(0.98); }
        .try-now i { margin-left: 8px; }

        /* Bottom Nav */
        .bottom-nav {
            display: flex;
            justify-content: space-around;
            align-items: center;
            padding: 12px 20px 24px;
            background: var(--card);
            border-top: 1px solid var(--border);
            position: sticky;
            bottom: 0;
        }
        .nav-item {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 4px;
            font-size: 11px;
            color: var(--text-secondary);
            cursor: pointer;
            transition: color 0.2s;
        }
        .nav-item.active { color: var(--primary); font-weight: 600; }
        .nav-item i { font-size: 20px; }

        /* Input Bar */
        .input-container {
            padding: 12px 20px;
            background: var(--card);
            border-top: 1px solid var(--border);
            display: flex;
            gap: 10px;
            align-items: center;
        }
        .input-container input {
            flex: 1;
            padding: 12px 16px;
            border-radius: var(--radius-xl);
            border: 2px solid var(--border);
            font-family: 'Inter', sans-serif;
            font-size: 14px;
            background: var(--bg);
            color: var(--text);
            outline: none;
            transition: border-color 0.2s;
        }
        .input-container input:focus { border-color: var(--primary); }
        .btn-send {
            width: 44px;
            height: 44px;
            border-radius: 50%;
            background: linear-gradient(135deg, var(--primary), var(--primary-dark));
            color: white;
            border: none;
            font-size: 18px;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 4px 12px rgba(99,102,241,0.3);
        }
        .btn-mic {
            width: 44px;
            height: 44px;
            border-radius: 50%;
            background: var(--card);
            color: var(--primary);
            border: 2px solid var(--border);
            font-size: 18px;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .btn-send:active, .btn-mic:active { transform: scale(0.92); }

        /* Quick command chips */
        .chips {
            display: flex;
            gap: 8px;
            padding: 0 20px 12px;
            overflow-x: auto;
            scrollbar-width: none;
        }
        .chips::-webkit-scrollbar { display: none; }
        .chip {
            padding: 8px 14px;
            border-radius: 20px;
            background: var(--card);
            border: 1px solid var(--border);
            font-size: 12px;
            font-weight: 500;
            white-space: nowrap;
            cursor: pointer;
            color: var(--text);
            transition: all 0.2s;
        }
        .chip:active { background: var(--primary); color: white; border-color: var(--primary); }

        /* Listening indicator */
        .listening {
            animation: pulse 1.5s infinite;
        }
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
    </style>
</head>
<body>

    <!-- Status Bar -->
    <div class="status-bar">
        <span id="time">9:41</span>
        <div class="status-icons">
            <i class="fas fa-signal"></i>
            <i class="fas fa-wifi"></i>
            <i class="fas fa-battery-full"></i>
        </div>
    </div>

    <!-- Header -->
    <div class="header">
        <div class="header-text">
            <h1>Hi Alice! 👋<br>How can I help you today?</h1>
            <p>Your Smart Assistant for everything</p>
        </div>
        <div class="avatar">🤖</div>
    </div>

    <!-- Quick Actions -->
    <div class="section-title">Daily Tasks</div>
    <div class="cards-scroll" id="quickCards">
        <div class="card card-study" onclick="quickCommand('Help me study')">
            <div class="card-icon">📚</div>
            <div class="card-title">Study Planner</div>
            <div class="card-subtitle">Plan your study</div>
        </div>
        <div class="card card-inspire" onclick="quickCommand('Give me inspiration')">
            <div class="card-icon">💡</div>
            <div class="card-title">Daily Inspiration</div>
            <div class="card-subtitle">Get motivated</div>
        </div>
        <div class="card card-apiex" onclick="quickCommand('What is APIEx')">
            <div class="card-icon">⚡</div>
            <div class="card-title">APIEx</div>
            <div class="card-subtitle">API Explorer</div>
        </div>
        <div class="card card-code" onclick="quickCommand('Help me code')">
            <div class="card-icon">💻</div>
            <div class="card-title">Code Helper</div>
            <div class="card-subtitle">Debug & learn</div>
        </div>
        <div class="card card-facts" onclick="quickCommand('Tell me a fact')">
            <div class="card-icon">🎯</div>
            <div class="card-title">Quick Facts</div>
            <div class="card-subtitle">Learn something</div>
        </div>
        <div class="card card-quiz" onclick="quickCommand('Quiz me')">
            <div class="card-icon">🎮</div>
            <div class="card-title">Fun Quizzes</div>
            <div class="card-subtitle">Test yourself</div>
        </div>
    </div>

    <!-- Chat Display -->
    <div class="section-title">Recent Chat</div>
    <div class="chat-container" id="chatContainer">
        <div class="chat-bubble chat-user">
            Preparing for my biology exam tomorrow. There's just too much to remember!
            <div class="chat-time">10:30 AM</div>
        </div>
        <div class="chat-bubble chat-agent">
            I can help! Let's break down cell organelles: mitochondria (energy), nucleus (control center), ribosomes (protein synthesis), and ER (transport). Which one would you like to dive deeper into? 🧬
            <div class="chat-time">10:31 AM</div>
        </div>
    </div>

    <!-- Quick Command Chips -->
    <div class="chips">
        <div class="chip" onclick="quickCommand('Weather today')">🌤️ Weather</div>
        <div class="chip" onclick="quickCommand('Open YouTube')">▶️ YouTube</div>
        <div class="chip" onclick="quickCommand('Price of Bitcoin')">₿ Bitcoin</div>
        <div class="chip" onclick="quickCommand('Tell me a joke')">😂 Joke</div>
        <div class="chip" onclick="quickCommand('Latest news')">📰 News</div>
    </div>

    <!-- Action Buttons -->
    <div class="action-buttons">
        <button class="btn btn-primary" onclick="startVoice()">
            <i class="fas fa-microphone"></i> Talk with Bot
        </button>
        <button class="btn btn-secondary" onclick="focusInput()">
            <i class="fas fa-comment"></i> Chat
        </button>
    </div>

    <!-- Try Now CTA -->
    <div class="try-now" onclick="quickCommand('What can you do?')">
        Try it now – ask me anything! <i class="fas fa-arrow-right"></i>
    </div>

    <!-- Input Bar -->
    <div class="input-container">
        <input type="text" id="cmdInput" placeholder="Type your message..." autofocus>
        <button class="btn-mic" onclick="startVoice()" id="micBtn">
            <i class="fas fa-microphone"></i>
        </button>
        <button class="btn-send" onclick="sendMessage()">
            <i class="fas fa-paper-plane"></i>
        </button>
    </div>

    <!-- Bottom Navigation -->
    <div class="bottom-nav">
        <div class="nav-item active">
            <i class="fas fa-home"></i>
            <span>Home</span>
        </div>
        <div class="nav-item" onclick="showQuickCards()">
            <i class="fas fa-compass"></i>
            <span>Explore</span>
        </div>
        <div class="nav-item">
            <i class="fas fa-user"></i>
            <span>Profile</span>
        </div>
    </div>

    <script>
        // Update time
        function updateTime() {
            const now = new Date();
            const hours = now.getHours().toString().padStart(2, '0');
            const minutes = now.getMinutes().toString().padStart(2, '0');
            document.getElementById('time').textContent = hours + ':' + minutes;
        }
        updateTime();
        setInterval(updateTime, 60000);

        // Add message to chat
        function addMessage(role, text) {
            const container = document.getElementById('chatContainer');
            const div = document.createElement('div');
            div.className = 'chat-bubble chat-' + role;
            
            const time = new Date();
            const timeStr = time.getHours().toString().padStart(2,'0') + ':' + 
                           time.getMinutes().toString().padStart(2,'0');
            
            div.innerHTML = text + '<div class="chat-time">' + timeStr + '</div>';
            container.appendChild(div);
            container.scrollTop = container.scrollHeight;
        }

        // Send message to agent
        function sendMessage() {
            const input = document.getElementById('cmdInput');
            const text = input.value.trim();
            if (!text) return;
            
            addMessage('user', text);
            input.value = '';
            
            // Show typing indicator
            const typingDiv = document.createElement('div');
            typingDiv.className = 'chat-bubble chat-agent';
            typingDiv.textContent = 'Thinking...';
            typingDiv.id = 'typingIndicator';
            document.getElementById('chatContainer').appendChild(typingDiv);
            
            fetch('/ask', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({command: text})
            })
            .then(r => r.json())
            .then(data => {
                const typing = document.getElementById('typingIndicator');
                if (typing) typing.remove();
                addMessage('agent', data.response);
            })
            .catch(err => {
                const typing = document.getElementById('typingIndicator');
                if (typing) typing.remove();
                addMessage('agent', 'Sorry, I encountered an error. Please try again.');
            });
        }

        // Quick command
        function quickCommand(cmd) {
            document.getElementById('cmdInput').value = cmd;
            sendMessage();
        }

        // Voice input
        function startVoice() {
            const micBtn = document.getElementById('micBtn');
            micBtn.classList.add('listening');
            
            if ('webkitSpeechRecognition' in window) {
                var recognition = new webkitSpeechRecognition();
                recognition.lang = 'en-US';
                recognition.interimResults = false;
                recognition.maxAlternatives = 1;
                
                recognition.onresult = function(event) {
                    const text = event.results[0][0].transcript;
                    document.getElementById('cmdInput').value = text;
                    micBtn.classList.remove('listening');
                    sendMessage();
                };
                
                recognition.onerror = function() {
                    micBtn.classList.remove('listening');
                    document.getElementById('cmdInput').placeholder = 'Voice not supported. Type instead.';
                };
                
                recognition.onend = function() {
                    micBtn.classList.remove('listening');
                };
                
                recognition.start();
            } else {
                micBtn.classList.remove('listening');
                document.getElementById('cmdInput').placeholder = 'Use Gboard microphone for voice';
                document.getElementById('cmdInput').focus();
            }
        }

        // Focus input
        function focusInput() {
            document.getElementById('cmdInput').focus();
        }

        // Scroll to quick cards
        function showQuickCards() {
            document.getElementById('quickCards').scrollIntoView({behavior: 'smooth'});
        }

        // Enter key to send
        document.getElementById('cmdInput').addEventListener('keypress', function(e) {
            if (e.key === 'Enter') sendMessage();
        });

        // Nav active states
        document.querySelectorAll('.nav-item').forEach(item => {
            item.addEventListener('click', function() {
                document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
                this.classList.add('active');
            });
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
        "background_color": "#F8FAFC",
        "theme_color": "#6366F1",
        "icons": []
    })

@app.route('/ask', methods=['POST'])
def ask():
    data = request.get_json()
    cmd = data.get('command', '')
    try:
        response = process_command(cmd)
    except Exception as e:
        response = f"I had trouble with that. Can you rephrase?"
    return jsonify({'response': response})

if __name__ == '__main__':
    print("🌐 AI Agent running at http://localhost:5000")
    print("📱 Open Chrome and 'Add to Home Screen' for app experience")
    app.run(host='0.0.0.0', port=5000, debug=False)
