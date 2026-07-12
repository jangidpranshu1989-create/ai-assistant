#!/usr/bin/env python3
"""
AI Assistant – Multi-Screen Premium Interface
Complete with Welcome, Search, and Chat States
"""

import os, sys, json, time, subprocess, re, urllib.request, urllib.parse, urllib.error
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Tuple
from math import *
from collections import OrderedDict

from flask import Flask, render_template_string, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

# ==================== AI AGENT CORE ====================
BASE_DIR = Path.home()
INSTALLED_APPS_FILE = BASE_DIR / ".ai_agent_installed.json"
CACHE_FILE = BASE_DIR / ".ai_agent_cache.json"
HISTORY_FILE = BASE_DIR / ".ai_agent_history.json"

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

RECENT_SEARCHES = load_json(HISTORY_FILE, [])[-5:]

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
            return f"🌤️ Weather in {city}: {r.read().decode().strip()}"
    except: return None

def get_crypto_price(coin):
    m={"bitcoin":"bitcoin","ethereum":"ethereum","dogecoin":"dogecoin","solana":"solana"}
    cid=m.get(coin.lower(),coin.lower())
    url=f"https://api.coingecko.com/api/v3/simple/price?ids={cid}&vs_currencies=usd"
    try:
        with urllib.request.urlopen(url,timeout=5) as r:
            data=json.loads(r.read())
            if cid in data: return f"💰 {coin.title()}: ${data[cid]['usd']:,}"
    except: return None

def get_knowledge(query):
    url = f"https://api.duckduckgo.com/?q={urllib.parse.quote(query)}&format=json&no_html=1&skip_disambig=1"
    try:
        with urllib.request.urlopen(url,timeout=5) as r:
            d = json.loads(r.read())
            ab = d.get("AbstractText","")
            if ab:
                return f"{d.get('Heading','')}\n\n{ab[:300]}..."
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
        return "I'm here to help! Let me assist you with that."

def process_command(user_input):
    lq = user_input.lower().strip()
    
    # Save to recent
    RECENT_SEARCHES.append({"query": user_input[:50], "time": datetime.now().isoformat(), "icon": "💬"})
    if len(RECENT_SEARCHES) > 10: RECENT_SEARCHES.pop(0)
    save_json(HISTORY_FILE, RECENT_SEARCHES)
    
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
                time.sleep(1.5)
            
            if query:
                template = SEARCH_URLS.get(app)
                if template:
                    search_url = template.format(query=urllib.parse.quote(query))
                else:
                    search_url = f"https://www.{app}.com/search?q={urllib.parse.quote(query)}"
                run_cmd(f"am start -a android.intent.action.VIEW -d '{search_url}'")
                return f"✅ Opened **{app.title()}** and searched for *{query}*"
            return f"✅ Opened **{app.title()}** app"
    
    return get_knowledge(user_input)

# ==================== FLASK ROUTES ====================
@app.route('/')
def home():
    return render_template_string(HTML_TEMPLATE)

@app.route('/ask', methods=['POST'])
def ask():
    data = request.get_json()
    cmd = data.get('command', '')
    try:
        response = process_command(cmd)
    except Exception as e:
        response = f"I had trouble with that. Can you rephrase? (Error: {str(e)[:50]})"
    return jsonify({'response': response, 'timestamp': datetime.now().strftime('%I:%M %p')})

@app.route('/history')
def history():
    return jsonify(RECENT_SEARCHES[-10:])

# ==================== PREMIUM HTML/CSS/JS ====================
HTML_TEMPLATE = r'''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-status-bar-style" content="default">
    <meta name="theme-color" content="#6366F1">
    <link rel="manifest" href="/manifest.json">
    <title>AI Assistant</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        :root {
            --primary: #6366F1;
            --primary-light: #818CF8;
            --primary-dark: #4F46E5;
            --secondary: #8B5CF6;
            --accent: #F59E0B;
            --success: #10B981;
            --bg: #F8FAFC;
            --card: #FFFFFF;
            --text: #0F172A;
            --text-secondary: #64748B;
            --text-light: #94A3B8;
            --border: #E2E8F0;
            --shadow-xs: 0 1px 2px rgba(0,0,0,0.05);
            --shadow: 0 4px 6px rgba(0,0,0,0.05);
            --shadow-lg: 0 10px 25px rgba(0,0,0,0.08);
            --shadow-xl: 0 20px 50px rgba(0,0,0,0.12);
            --radius-xs: 8px;
            --radius-sm: 12px;
            --radius: 16px;
            --radius-lg: 20px;
            --radius-xl: 24px;
            --radius-full: 9999px;
            --spacing-xs: 4px;
            --spacing-sm: 8px;
            --spacing-md: 16px;
            --spacing-lg: 24px;
            --spacing-xl: 32px;
            --spacing-2xl: 48px;
        }

        * { margin: 0; padding: 0; box-sizing: border-box; }

        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: linear-gradient(180deg, #EEF2FF 0%, #F8FAFC 30%, #F8FAFC 100%);
            color: var(--text);
            max-width: 390px;
            margin: 0 auto;
            min-height: 100vh;
            min-height: 100dvh;
            position: relative;
            overflow-x: hidden;
            -webkit-font-smoothing: antialiased;
            -moz-osx-font-smoothing: grayscale;
        }

        /* ==================== STATUS BAR ==================== */
        .status-bar {
            height: 44px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0 var(--spacing-lg);
            font-size: 14px;
            font-weight: 600;
            color: var(--text);
        }
        .status-icons { display: flex; gap: 6px; align-items: center; }
        .status-icons i { font-size: 11px; color: var(--text-secondary); }

        /* ==================== SCREENS ==================== */
        .screen {
            display: none;
            flex-direction: column;
            min-height: calc(100vh - 44px);
            min-height: calc(100dvh - 44px);
            animation: fadeSlideIn 0.4s cubic-bezier(0.16, 1, 0.3, 1);
        }
        .screen.active { display: flex; }

        @keyframes fadeSlideIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }

        /* ==================== SCREEN 1: WELCOME ==================== */
        .welcome-header {
            padding: var(--spacing-lg) var(--spacing-lg) var(--spacing-md);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .app-brand {
            display: flex;
            align-items: center;
            gap: var(--spacing-sm);
        }
        .app-brand h2 {
            font-size: 20px;
            font-weight: 700;
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .version-badge {
            padding: 3px 8px;
            background: var(--primary-light);
            color: white;
            border-radius: var(--radius-full);
            font-size: 10px;
            font-weight: 600;
        }
        .mascot {
            font-size: 24px;
            animation: float 3s ease-in-out infinite;
        }
        @keyframes float {
            0%, 100% { transform: translateY(0px); }
            50% { transform: translateY(-8px); }
        }

        .welcome-content {
            flex: 1;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            padding: var(--spacing-lg);
            text-align: center;
        }
        .welcome-illustration {
            width: 200px;
            height: 200px;
            background: linear-gradient(135deg, #EEF2FF, #E0E7FF);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            margin-bottom: var(--spacing-xl);
            box-shadow: 0 20px 60px rgba(99,102,241,0.15);
        }
        .welcome-illustration .emoji {
            font-size: 80px;
            animation: float 4s ease-in-out infinite;
        }
        .welcome-content h1 {
            font-size: 24px;
            font-weight: 700;
            line-height: 1.3;
            margin-bottom: var(--spacing-sm);
        }
        .welcome-content p {
            font-size: 15px;
            color: var(--text-secondary);
            line-height: 1.5;
            margin-bottom: var(--spacing-xl);
        }
        .btn-start {
            padding: 14px 32px;
            background: linear-gradient(135deg, var(--primary), var(--primary-dark));
            color: white;
            border: none;
            border-radius: var(--radius-full);
            font-family: 'Inter', sans-serif;
            font-size: 15px;
            font-weight: 600;
            cursor: pointer;
            box-shadow: 0 8px 25px rgba(99,102,241,0.3);
            transition: all 0.2s;
        }
        .btn-start:active { transform: scale(0.96); box-shadow: 0 4px 15px rgba(99,102,241,0.2); }

        /* ==================== SCREEN 2: DISCOVER ==================== */
        .discover-header {
            padding: var(--spacing-lg);
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
        }
        .greeting h2 {
            font-size: 22px;
            font-weight: 700;
        }
        .greeting p {
            font-size: 14px;
            color: var(--text-secondary);
            margin-top: 2px;
        }
        .avatar {
            width: 44px;
            height: 44px;
            border-radius: 50%;
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-size: 18px;
            box-shadow: 0 4px 12px rgba(99,102,241,0.3);
        }

        .feature-cards {
            display: flex;
            gap: var(--spacing-sm);
            padding: 0 var(--spacing-lg) var(--spacing-md);
            overflow-x: auto;
            scroll-snap-type: x mandatory;
            scrollbar-width: none;
            -webkit-overflow-scrolling: touch;
        }
        .feature-cards::-webkit-scrollbar { display: none; }
        .feature-card {
            min-width: 260px;
            padding: var(--spacing-md);
            border-radius: var(--radius);
            cursor: pointer;
            scroll-snap-align: start;
            transition: transform 0.2s;
        }
        .feature-card:active { transform: scale(0.97); }
        .feature-card.voice-card {
            background: linear-gradient(135deg, #EEF2FF, #E0E7FF);
            border: 1px solid #C7D2FE;
        }
        .feature-card.chat-card {
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            color: white;
        }
        .feature-card.image-card {
            background: linear-gradient(135deg, #FEF3C7, #FDE68A);
            border: 1px solid #FCD34D;
        }
        .feature-card .card-icon {
            font-size: 28px;
            margin-bottom: var(--spacing-sm);
        }
        .feature-card .card-title {
            font-size: 15px;
            font-weight: 600;
            margin-bottom: 4px;
        }
        .feature-card .card-desc {
            font-size: 12px;
            opacity: 0.8;
        }
        .feature-card.chat-card .card-desc { color: rgba(255,255,255,0.9); }

        .recent-section {
            padding: 0 var(--spacing-lg);
        }
        .recent-section h3 {
            font-size: 16px;
            font-weight: 600;
            margin-bottom: var(--spacing-sm);
        }
        .recent-list {
            display: flex;
            flex-direction: column;
            gap: var(--spacing-xs);
        }
        .recent-item {
            display: flex;
            align-items: center;
            gap: var(--spacing-sm);
            padding: var(--spacing-sm) var(--spacing-md);
            background: var(--card);
            border-radius: var(--radius-sm);
            cursor: pointer;
            transition: all 0.2s;
            border: 1px solid transparent;
        }
        .recent-item:active { border-color: var(--primary); transform: scale(0.98); }
        .recent-icon {
            width: 36px;
            height: 36px;
            border-radius: var(--radius-xs);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 16px;
        }
        .recent-text {
            flex: 1;
            font-size: 13px;
            color: var(--text-secondary);
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }

        .input-bar {
            display: flex;
            gap: var(--spacing-sm);
            padding: var(--spacing-md) var(--spacing-lg);
            background: var(--card);
            align-items: center;
            position: sticky;
            bottom: 0;
            border-top: 1px solid var(--border);
        }
        .input-bar input {
            flex: 1;
            padding: 12px 16px;
            border-radius: var(--radius-full);
            border: 2px solid var(--border);
            font-family: 'Inter', sans-serif;
            font-size: 14px;
            background: var(--bg);
            outline: none;
            transition: border-color 0.2s;
        }
        .input-bar input:focus { border-color: var(--primary); }
        .btn-icon {
            width: 44px;
            height: 44px;
            border-radius: 50%;
            border: none;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 18px;
            transition: all 0.2s;
        }
        .btn-icon:active { transform: scale(0.92); }
        .btn-attach {
            background: var(--bg);
            color: var(--text-secondary);
        }
        .btn-send {
            background: linear-gradient(135deg, var(--primary), var(--primary-dark));
            color: white;
            box-shadow: 0 4px 12px rgba(99,102,241,0.3);
        }

        /* ==================== SCREEN 3: CHAT ==================== */
        .chat-header {
            padding: var(--spacing-md) var(--spacing-lg);
            display: flex;
            align-items: center;
            gap: var(--spacing-sm);
            border-bottom: 1px solid var(--border);
            background: var(--card);
        }
        .btn-back {
            width: 36px;
            height: 36px;
            border-radius: 50%;
            background: var(--bg);
            border: none;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 16px;
            color: var(--text);
        }
        .bot-info {
            flex: 1;
            display: flex;
            align-items: center;
            gap: var(--spacing-sm);
        }
        .bot-avatar {
            width: 40px;
            height: 40px;
            border-radius: 50%;
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-size: 18px;
            position: relative;
        }
        .online-dot {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            background: var(--success);
            position: absolute;
            bottom: 0;
            right: 0;
            border: 2px solid white;
        }
        .bot-name {
            font-size: 16px;
            font-weight: 600;
        }
        .bot-status {
            font-size: 12px;
            color: var(--success);
        }

        .chat-messages {
            flex: 1;
            padding: var(--spacing-md) var(--spacing-lg);
            display: flex;
            flex-direction: column;
            gap: var(--spacing-md);
            overflow-y: auto;
            max-height: calc(100vh - 200px);
        }
        .chat-bubble {
            max-width: 80%;
            padding: 12px 16px;
            font-size: 14px;
            line-height: 1.5;
            animation: bubbleIn 0.3s cubic-bezier(0.16, 1, 0.3, 1);
            word-wrap: break-word;
            position: relative;
        }
        @keyframes bubbleIn {
            from { opacity: 0; transform: translateY(8px) scale(0.95); }
            to { opacity: 1; transform: translateY(0) scale(1); }
        }
        .chat-ai {
            background: #F1F5F9;
            color: var(--text);
            align-self: flex-start;
            border-radius: 20px 20px 20px 4px;
        }
        .chat-user {
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            color: white;
            align-self: flex-end;
            border-radius: 20px 20px 4px 20px;
        }
        .chat-time {
            font-size: 10px;
            opacity: 0.5;
            margin-top: 6px;
            text-align: right;
        }
        .chat-ai .chat-time { color: var(--text-light); }
        .chat-user .chat-time { color: rgba(255,255,255,0.7); }

        .inline-link {
            display: inline-block;
            margin-top: 8px;
            padding: 6px 12px;
            background: var(--primary-light);
            color: white;
            border-radius: var(--radius-full);
            font-size: 12px;
            font-weight: 500;
            cursor: pointer;
            text-decoration: none;
        }
        .chat-user .inline-link {
            background: rgba(255,255,255,0.2);
        }

        .typing-indicator {
            display: flex;
            gap: 4px;
            padding: 12px 16px;
            align-self: flex-start;
        }
        .typing-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: var(--text-light);
            animation: bounce 1.4s infinite;
        }
        .typing-dot:nth-child(2) { animation-delay: 0.2s; }
        .typing-dot:nth-child(3) { animation-delay: 0.4s; }
        @keyframes bounce {
            0%, 60%, 100% { transform: translateY(0); }
            30% { transform: translateY(-8px); }
        }

        /* Bottom nav */
        .bottom-nav {
            display: flex;
            justify-content: space-around;
            padding: 12px var(--spacing-lg) 20px;
            background: var(--card);
            border-top: 1px solid var(--border);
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

        /* Listening pulse */
        .listening { animation: pulse 1.2s infinite; }
        @keyframes pulse {
            0%, 100% { box-shadow: 0 0 0 0 rgba(99,102,241,0.4); }
            50% { box-shadow: 0 0 0 12px rgba(99,102,241,0); }
        }
    </style>
</head>
<body>

    <!-- Status Bar -->
    <div class="status-bar">
        <span id="statusTime">9:41</span>
        <div class="status-icons">
            <i class="fas fa-signal"></i>
            <i class="fas fa-wifi"></i>
            <i class="fas fa-battery-full"></i>
        </div>
    </div>

    <!-- ==================== SCREEN 1: WELCOME ==================== -->
    <div class="screen active" id="welcomeScreen">
        <div class="welcome-header">
            <div class="app-brand">
                <h2>AI Assistant</h2>
                <span class="version-badge">V1.23</span>
            </div>
            <div class="mascot">(·-·)</div>
        </div>
        <div class="welcome-content">
            <div class="welcome-illustration">
                <div class="emoji">🤖</div>
            </div>
            <h1>Nice to meet you!<br>How can I help you?</h1>
            <p>Your all-in-one AI assistant ready to answer questions, open apps, search, and more.</p>
            <button class="btn-start" onclick="switchScreen('discoverScreen')">
                Let's start chatting ✨
            </button>
        </div>
    </div>

    <!-- ==================== SCREEN 2: DISCOVER ==================== -->
    <div class="screen" id="discoverScreen">
        <div class="discover-header">
            <div class="greeting">
                <h2>Hey Jackson 👋</h2>
                <p>Let's see what I can do for you?</p>
            </div>
            <div class="avatar">🤖</div>
        </div>

        <!-- Feature Cards -->
        <div class="feature-cards">
            <div class="feature-card voice-card" onclick="startVoice()">
                <div class="card-icon">🎙️</div>
                <div class="card-title">Voice Recordings</div>
                <div class="card-desc">Uncover new things via voice</div>
            </div>
            <div class="feature-card chat-card" onclick="switchScreen('chatScreen')">
                <div class="card-icon">💬</div>
                <div class="card-title">Let's Talk</div>
                <div class="card-desc">Start a conversation now</div>
            </div>
            <div class="feature-card image-card" onclick="quickCommand('Search by image features')">
                <div class="card-icon">🖼️</div>
                <div class="card-title">Search by Image</div>
                <div class="card-desc">Find visually similar content</div>
            </div>
        </div>

        <!-- Recent Searches -->
        <div class="recent-section">
            <h3>📋 Recent Searches</h3>
            <div class="recent-list" id="recentList">
                <div class="recent-item" onclick="quickCommand('Writing skills recommendation')">
                    <div class="recent-icon" style="background:#EEF2FF;">✍️</div>
                    <div class="recent-text">Writing skills recommendation</div>
                </div>
                <div class="recent-item" onclick="quickCommand('UX/UI project ideas')">
                    <div class="recent-icon" style="background:#FEF3C7;">🎨</div>
                    <div class="recent-text">UX/UI project ideas</div>
                </div>
                <div class="recent-item" onclick="quickCommand('Programming language popularity 2023')">
                    <div class="recent-icon" style="background:#D1FAE5;">💻</div>
                    <div class="recent-text">Programming language popularity 2023</div>
                </div>
            </div>
        </div>

        <!-- Input Bar -->
        <div class="input-bar">
            <button class="btn-icon btn-attach" onclick="document.getElementById('discInput').focus()">
                <i class="fas fa-plus"></i>
            </button>
            <input type="text" id="discInput" placeholder="Ask me something..." onkeypress="if(event.key==='Enter')discoverAsk()">
            <button class="btn-icon btn-send" onclick="discoverAsk()">
                <i class="fas fa-arrow-up"></i>
            </button>
        </div>
    </div>

    <!-- ==================== SCREEN 3: CHAT ==================== -->
    <div class="screen" id="chatScreen">
        <div class="chat-header">
            <button class="btn-back" onclick="switchScreen('discoverScreen')">
                <i class="fas fa-arrow-left"></i>
            </button>
            <div class="bot-info">
                <div class="bot-avatar">
                    🤖
                    <div class="online-dot"></div>
                </div>
                <div>
                    <div class="bot-name">Twinkle Bot</div>
                    <div class="bot-status">Online</div>
                </div>
            </div>
            <i class="fas fa-ellipsis-v" style="color:var(--text-secondary); cursor:pointer;"></i>
        </div>

        <div class="chat-messages" id="chatMessages">
            <!-- Initial bot message -->
            <div class="chat-bubble chat-ai">
                <strong>UI Design Trends in 2023</strong><br><br>
                Discover the latest trends shaping user interface design, from neumorphism to glass morphism and beyond.
                <a class="inline-link" href="#" onclick="quickCommand('Tell me more about UI design trends')">📖 Read Article</a>
                <div class="chat-time">11:32 AM</div>
            </div>
            <div class="chat-bubble chat-user">
                Do you have any tips for designing a great user interface?
                <div class="chat-time">11:32 AM</div>
            </div>
            <div class="chat-bubble chat-ai">
                Absolutely! Here are some key tips:<br><br>
                • <strong>Keep it simple</strong> – less is more<br>
                • <strong>Consistent spacing</strong> – use an 8px grid<br>
                • <strong>Clear hierarchy</strong> – guide users naturally<br>
                • <strong>Fast loading</strong> – optimize performance<br><br>
                Want to dive deeper into any of these?
                <div class="chat-time">11:33 AM</div>
            </div>
        </div>

        <!-- Chat Input -->
        <div class="input-bar">
            <button class="btn-icon btn-attach" onclick="document.getElementById('chatInput').focus()">
                <i class="fas fa-plus"></i>
            </button>
            <input type="text" id="chatInput" placeholder="Type a message..." onkeypress="if(event.key==='Enter')chatSend()">
            <button class="btn-icon btn-send" id="sendBtn" onclick="chatSend()">
                <i class="fas fa-paper-plane"></i>
            </button>
            <button class="btn-icon" id="micBtn" onclick="startVoice()" style="background:var(--bg); color:var(--primary);">
                <i class="fas fa-microphone"></i>
            </button>
        </div>
    </div>

    <script>
        // ==================== SCREEN MANAGEMENT ====================
        function switchScreen(screenId) {
            document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
            document.getElementById(screenId).classList.add('active');
            
            // Focus appropriate input
            setTimeout(() => {
                if (screenId === 'discoverScreen') document.getElementById('discInput')?.focus();
                if (screenId === 'chatScreen') document.getElementById('chatInput')?.focus();
            }, 300);
        }

        // ==================== TIME UPDATE ====================
        function updateStatusTime() {
            const now = new Date();
            document.getElementById('statusTime').textContent = 
                now.getHours().toString().padStart(2,'0') + ':' + 
                now.getMinutes().toString().padStart(2,'0');
        }
        updateStatusTime();
        setInterval(updateStatusTime, 30000);

        // ==================== CHAT FUNCTIONS ====================
        function addChatMessage(role, text) {
            const container = document.getElementById('chatMessages');
            const div = document.createElement('div');
            div.className = 'chat-bubble chat-' + role;
            
            const now = new Date();
            const timeStr = now.getHours().toString().padStart(2,'0') + ':' + 
                           now.getMinutes().toString().padStart(2,'0');
            
            div.innerHTML = text + '<div class="chat-time">' + timeStr + '</div>';
            container.appendChild(div);
            container.scrollTop = container.scrollHeight;
        }

        function showTyping() {
            const container = document.getElementById('chatMessages');
            const typing = document.createElement('div');
            typing.className = 'typing-indicator';
            typing.id = 'typingIndicator';
            typing.innerHTML = '<div class="typing-dot"></div><div class="typing-dot"></div><div class="typing-dot"></div>';
            container.appendChild(typing);
            container.scrollTop = container.scrollHeight;
        }

        function hideTyping() {
            const typing = document.getElementById('typingIndicator');
            if (typing) typing.remove();
        }

        async function sendToAgent(command) {
            try {
                const response = await fetch('/ask', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({command: command})
                });
                const data = await response.json();
                return data.response;
            } catch (e) {
                return "Sorry, I'm having trouble connecting. Please try again.";
            }
        }

        async function chatSend() {
            const input = document.getElementById('chatInput');
            const text = input.value.trim();
            if (!text) return;
            
            addChatMessage('user', text);
            input.value = '';
            
            showTyping();
            const response = await sendToAgent(text);
            hideTyping();
            addChatMessage('ai', response);
        }

        async function discoverAsk() {
            const input = document.getElementById('discInput');
            const text = input.value.trim();
            if (!text) return;
            
            // Switch to chat screen
            switchScreen('chatScreen');
            
            // Add to recent
            const recentList = document.getElementById('recentList');
            const newItem = document.createElement('div');
            newItem.className = 'recent-item';
            newItem.innerHTML = '<div class="recent-icon" style="background:#F1F5F9;">💬</div><div class="recent-text">' + text.substring(0,40) + '</div>';
            newItem.onclick = () => quickCommand(text);
            recentList.insertBefore(newItem, recentList.firstChild);
            
            input.value = '';
            
            addChatMessage('user', text);
            showTyping();
            const response = await sendToAgent(text);
            hideTyping();
            addChatMessage('ai', response);
        }

        function quickCommand(cmd) {
            switchScreen('chatScreen');
            document.getElementById('chatInput').value = cmd;
            chatSend();
        }

        // ==================== VOICE INPUT ====================
        function startVoice() {
            const micBtn = document.getElementById('micBtn');
            if (micBtn) micBtn.classList.add('listening');
            
            if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
                const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
                const recognition = new SpeechRecognition();
                recognition.lang = 'en-US';
                recognition.interimResults = false;
                
                recognition.onresult = function(event) {
                    const text = event.results[0][0].transcript;
                    if (document.getElementById('chatScreen').classList.contains('active')) {
                        document.getElementById('chatInput').value = text;
                        chatSend();
                    } else {
                        document.getElementById('discInput').value = text;
                        discoverAsk();
                    }
                    if (micBtn) micBtn.classList.remove('listening');
                };
                
                recognition.onerror = function() {
                    if (micBtn) micBtn.classList.remove('listening');
                };
                
                recognition.onend = function() {
                    if (micBtn) micBtn.classList.remove('listening');
                };
                
                recognition.start();
            } else {
                if (micBtn) micBtn.classList.remove('listening');
                alert('Voice input uses Google Chrome Web Speech API. Use Gboard microphone for voice input.');
            }
        }

        // ==================== INIT ====================
        // Show welcome screen first, auto-advance after 3 seconds (or user clicks)
        // For demo, we let user click the CTA button
    </script>
</body>
</html>
'''

@app.route('/manifest.json')
def manifest():
    return jsonify({
        "name": "AI Assistant",
        "short_name": "AI Assistant",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#F8FAFC",
        "theme_color": "#6366F1"
    })

if __name__ == '__main__':
    print("🌐 Multi-Screen AI Assistant running at http://localhost:5000")
    print("📱 Open in Chrome → Add to Home Screen for native app experience")
    app.run(host='0.0.0.0', port=5000, debug=False)
