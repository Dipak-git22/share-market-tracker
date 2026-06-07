import os
import random
import time
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, session
import database

# Initialize database
database.init_db()

app = Flask(__name__, static_folder='static', static_url_path='')
app.secret_key = os.urandom(24)

# Global in-memory stock simulation state
STOCKS = {
    "AAPL": {"name": "Apple Inc.", "price": 178.50, "prev_close": 177.20, "history_1d": []},
    "MSFT": {"name": "Microsoft Corp.", "price": 415.20, "prev_close": 412.00, "history_1d": []},
    "NVDA": {"name": "NVIDIA Corp.", "price": 875.10, "prev_close": 860.00, "history_1d": []},
    "TSLA": {"name": "Tesla Inc.", "price": 175.40, "prev_close": 179.80, "history_1d": []},
    "AMZN": {"name": "Amazon.com Inc.", "price": 180.10, "prev_close": 178.90, "history_1d": []},
    "GOOGL": {"name": "Alphabet Inc.", "price": 155.30, "prev_close": 154.20, "history_1d": []},
    "INDFL": {"name": "MarketFlash Index", "price": 22450.70, "prev_close": 22310.50, "history_1d": []},
}

# Pre-populate historical data for stocks (random walk starting from 3 hours ago)
def pre_populate_history():
    now = datetime.now()
    for symbol, stock in STOCKS.items():
        base_price = stock["price"]
        history = []
        for i in range(60, 0, -1):
            t = now - timedelta(minutes=i * 3)
            # Create a small fluctuation
            change = random.uniform(-0.003, 0.0032)
            base_price = base_price * (1 + change)
            history.append({
                "time": t.strftime("%H:%M:%S"),
                "price": round(base_price, 2)
            })
        stock["history_1d"] = history
        stock["price"] = round(base_price, 2)

pre_populate_history()
last_update_time = time.time()

# Update stock prices in real-time based on elapsed time (random walk)
def update_stock_prices():
    global last_update_time
    now_time = time.time()
    elapsed = now_time - last_update_time
    
    # Update every 2 seconds roughly
    if elapsed >= 2.0:
        now_dt = datetime.now()
        for symbol, stock in STOCKS.items():
            # Add a small drift upwards on average (0.0002) for market health
            change = random.uniform(-0.0015, 0.0018)
            stock["price"] = round(stock["price"] * (1 + change), 2)
            
            # Keep history to 100 entries
            stock["history_1d"].append({
                "time": now_dt.strftime("%H:%M:%S"),
                "price": stock["price"]
            })
            if len(stock["history_1d"]) > 100:
                stock["history_1d"].pop(0)
                
        last_update_time = now_time

# Simulated active OTP codes in memory: {phone_number: {otp: code, expires_at: timestamp}}
ACTIVE_OTPS = {}

@app.route('/')
def index():
    # Log visitor
    ip = request.remote_addr
    # Behind proxy (like Glitch/Render/etc) fallback
    if request.headers.getlist("X-Forwarded-For"):
        ip = request.headers.getlist("X-Forwarded-For")[0]
        
    user_agent = request.headers.get('User-Agent', 'Unknown')
    referrer = request.referrer
    
    database.log_visitor(ip, user_agent, referrer, "Dashboard")
    return app.send_static_file('index.html')

# Log visitor from SPA client navigation
@app.route('/api/visitors/log', methods=['POST'])
def log_visitor_api():
    data = request.json or {}
    page = data.get('page', 'Unknown')
    
    ip = request.remote_addr
    if request.headers.getlist("X-Forwarded-For"):
        ip = request.headers.getlist("X-Forwarded-For")[0]
        
    user_agent = request.headers.get('User-Agent', 'Unknown')
    referrer = request.referrer
    
    database.log_visitor(ip, user_agent, referrer, page)
    return jsonify({"success": True})

# Get visitor logs (Admin)
@app.route('/api/visitors/logs', methods=['GET'])
def get_visitor_logs_api():
    logs = database.get_visitor_logs()
    return jsonify(logs)

# Get live stocks
@app.route('/api/stocks', methods=['GET'])
def get_stocks():
    update_stock_prices()
    response_data = []
    for symbol, stock in STOCKS.items():
        change = round(stock["price"] - stock["prev_close"], 2)
        change_pct = round((change / stock["prev_close"]) * 100, 2)
        response_data.append({
            "symbol": symbol,
            "name": stock["name"],
            "price": stock["price"],
            "prev_close": stock["prev_close"],
            "change": change,
            "change_pct": change_pct,
            # Sparkline needs just last 10 points
            "sparkline": [p["price"] for p in stock["history_1d"][-12:]]
        })
    return jsonify(response_data)

# Get stock history for chart
@app.route('/api/stocks/<symbol>/history', methods=['GET'])
def get_stock_history(symbol):
    update_stock_prices()
    stock = STOCKS.get(symbol)
    if not stock:
        return jsonify({"error": "Stock not found"}), 404
        
    timeframe = request.args.get('range', '1D')
    
    # 1D is live data from memory
    if timeframe == '1D':
        return jsonify(stock["history_1d"])
        
    # Generate mock history for longer periods based on the seed symbol price
    points = 30
    delta_days = 1
    date_format = "%b %d"
    
    if timeframe == '1W':
        points = 7
        delta_days = 1
        date_format = "%A"
    elif timeframe == '1M':
        points = 30
        delta_days = 1
        date_format = "%b %d"
    elif timeframe == '1Y':
        points = 12
        delta_days = 30
        date_format = "%b %Y"
        
    now = datetime.now()
    history = []
    current_price = stock["price"]
    
    for i in range(points, 0, -1):
        t = now - timedelta(days=i * delta_days)
        change = random.uniform(-0.02, 0.022) # high volatility for longer range
        current_price = current_price * (1 + change)
        history.append({
            "time": t.strftime(date_format),
            "price": round(current_price, 2)
        })
        
    # Make sure last point is exact current price
    history.append({
        "time": now.strftime(date_format),
        "price": stock["price"]
    })
    
    return jsonify(history)

# News APIs
@app.route('/api/news', methods=['GET', 'POST'])
def handle_news():
    if request.method == 'GET':
        articles = database.get_news_articles()
        return jsonify(articles)
        
    elif request.method == 'POST':
        data = request.json or {}
        passcode = data.get('passcode')
        
        # Simple password authentication for the Editor
        if passcode != "editor123":
            return jsonify({"error": "Unauthorized Editor Passcode"}), 401
            
        title = data.get('title')
        summary = data.get('summary')
        content = data.get('content')
        category = data.get('category', 'Market News')
        author = data.get('author', 'Guest Editor')
        image_url = data.get('image_url') or "https://images.unsplash.com/photo-1590283603385-17ffb3a7f29f?w=800&auto=format&fit=crop&q=60"
        
        if not title or not summary or not content:
            return jsonify({"error": "Title, summary, and content are required"}), 400
            
        article_id = database.add_news_article(title, summary, content, category, author, image_url)
        return jsonify({"success": True, "article_id": article_id})

# AI suggestions
@app.route('/api/ai/suggestions', methods=['GET'])
def ai_suggestions():
    # Return 3 secure stock picks based on a dynamic "AI scan"
    suggestions = [
        {
            "symbol": "NVDA",
            "name": "NVIDIA Corporation",
            "rating": "Strong Buy",
            "sector": "Semiconductors / AI hardware",
            "target_price": "$1,100.00",
            "potential": "+25.7%",
            "risk": "Medium",
            "rationale": "Unrivaled leadership in AI infrastructure chips. Demand for GPU accelerators continues to outstrip supply, cementing high double-digit earnings growth for the foreseeable future."
        },
        {
            "symbol": "MSFT",
            "name": "Microsoft Corporation",
            "rating": "Buy",
            "sector": "Cloud & AI Software",
            "target_price": "$480.00",
            "potential": "+15.6%",
            "risk": "Low",
            "rationale": "Enterprise integration of OpenAI models across Azure cloud and Copilot ecosystems is driving massive productivity subscriptions. Strong recurring revenue streams provide excellent long-term security."
        },
        {
            "symbol": "AAPL",
            "name": "Apple Inc.",
            "rating": "Hold / Long Term Accumulate",
            "sector": "Consumer Tech",
            "target_price": "$210.00",
            "potential": "+17.6%",
            "risk": "Low",
            "rationale": "Huge ecosystem lock-in, robust cash flows, and upcoming on-device localized AI ('Apple Intelligence') will spark a significant hardware upgrade cycle. Ideal safe haven for wealth preservation."
        }
    ]
    return jsonify(suggestions)

# Auth APIs
@app.route('/api/auth/google-login', methods=['POST'])
def google_login():
    data = request.json or {}
    email = data.get('email', 'dipak@example.com')
    name = data.get('name', 'Dipak')
    
    user = database.create_or_get_user(email, name)
    session["user"] = email
    
    profile_complete = bool(user.get("phone_number") and user.get("phone_number").strip())
    
    return jsonify({
        "success": True, 
        "user": {
            "email": user["email"],
            "name": user["name"],
            "phone_number": user["phone_number"],
            "profile_complete": profile_complete,
            "type": "Google User"
        }
    })

@app.route('/api/auth/update-profile', methods=['POST'])
def update_profile():
    if "user" not in session:
        return jsonify({"error": "Unauthorized"}), 401
        
    data = request.json or {}
    name = data.get('name')
    phone_number = data.get('phone_number')
    
    if not name or not phone_number or len(phone_number) < 10:
        return jsonify({"error": "Please enter a valid name and 10-digit mobile number"}), 400
        
    email = session["user"]
    database.update_user_profile(email, name, phone_number)
    
    user = database.get_user(email)
    profile_complete = bool(user.get("phone_number") and user.get("phone_number").strip())
    
    return jsonify({
        "success": True,
        "user": {
            "email": user["email"],
            "name": user["name"],
            "phone_number": user["phone_number"],
            "profile_complete": profile_complete,
            "type": "Google User"
        }
    })

@app.route('/api/auth/logout', methods=['POST'])
def logout():
    session.pop("user", None)
    return jsonify({"success": True})

@app.route('/api/auth/current', methods=['GET'])
def get_current_user():
    if "user" in session:
        user = database.get_user(session["user"])
        if user:
            profile_complete = bool(user.get("phone_number") and user.get("phone_number").strip())
            return jsonify({
                "logged_in": True, 
                "user": {
                    "email": user["email"],
                    "name": user["name"],
                    "phone_number": user["phone_number"],
                    "profile_complete": profile_complete,
                    "type": "Google User"
                }
            })
        else:
            session.pop("user", None)
    return jsonify({"logged_in": False})

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)
