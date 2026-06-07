# Market Flash - Realtime Share Market Hub

A premium, interactive real-time share market application built with a **Python (Flask)** backend and a high-fidelity **Vanilla JS & Vanilla CSS** frontend.

## Features
- **Real-time Stock Dashboard**: Dynamic ticker tape, index widgets, interactive charts (1D, 1W, 1M, 1Y) using Chart.js, and canvas-based sparklines.
- **AI Smart Wealth Advisor**: Scanning module giving long-term growth stock recommendations.
- **Market Magazine Feed**: Dedicated news board with a built-in **Editor Panel** to post new updates in real-time.
- **OTP & Google Authentication**: Phone OTP request flow (logs OTP directly to console) and instant Google API login simulation.
- **Visitor Analytics Logs**: SQLite analytics engine tracking page views, IP logs, geo-distribution, and user devices.
- **Developer Redirect**: Direct link to the developer's Instagram profile `@ig.dipakk`.

---

## Local Setup & Run Instructions

### Prerequisites
Make sure you have **Python 3.8+** installed.

### 1. Install Dependencies
Run the following command in your terminal to install Flask and requests:
```bash
pip install -r requirements.txt
```

### 2. Run the Application
Start the Flask backend web server:
```bash
python app.py
```

### 3. Open in Browser
Open your browser and navigate to:
**[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## Editor & Admin Credentials

- **Editor Lounge Passcode**: Use `editor123` to authorize and publish articles to the magazine.
- **OTP Testing**: Enter any 10-digit number. The server will output the OTP code inside the terminal window running `app.py`. (For developer ease, the code is also auto-filled in the verification input box).
- **Visitor Logs**: Every page view is immediately written to the local SQLite database. Navigate to the **Visitors Log** tab to see your analytic statistics in real-time.

---

## GitHub Upload & Cloud Deployment

### Uploading to GitHub
1. Initialize git in the project root:
   ```bash
   git init
   git add .
   git commit -m "Initial commit for Market Flash"
   ```
2. Create a repository on GitHub, copy the remote link, and run:
   ```bash
   git remote add origin <your-github-repo-link>
   git branch -M main
   git push -u origin main
   ```

### Free Deployment
This application is fully compatible with free hosting services that support Python/Flask, such as:
1. **Render.com**: Create a web service, link your GitHub repository, choose Python as the environment, and set the build command to `pip install -r requirements.txt` and start command to `gunicorn app:app` (you will need to install `gunicorn` on production by adding it to requirements.txt).
2. **Railway.app**: Auto-detects Python projects and builds them out-of-the-box.
3. **PythonAnywhere**: Upload files, configure a Web App pointing to `app.py` as a WSGI application.
