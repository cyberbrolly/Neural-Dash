from flask import Flask, render_template, jsonify
from flask_socketio import SocketIO, emit
import threading
import time
import random
from datetime import datetime, timedelta

app = Flask(__name__)
app.config['SECRET_KEY'] = 'neuraldash-secret'
socketio = SocketIO(app, cors_allowed_origins="*")

# --- Mock Data Generators ---

PLATFORMS = {
    "github": {
        "name": "GitHub",
        "icon": "🐙",
        "color": "#6e40c9",
        "metrics": ["commits", "stars", "followers", "pull_requests", "issues"],
    },
    "twitter": {
        "name": "Twitter / X",
        "icon": "🐦",
        "color": "#1d9bf0",
        "metrics": ["followers", "impressions", "mentions", "retweets", "likes"],
    },
    "devto": {
        "name": "Dev.to",
        "icon": "👩‍💻",
        "color": "#3b49df",
        "metrics": ["views", "reactions", "comments", "followers", "posts"],
    },
    "linkedin": {
        "name": "LinkedIn",
        "icon": "💼",
        "color": "#0a66c2",
        "metrics": ["connections", "profile_views", "post_impressions", "reactions", "comments"],
    },
    "youtube": {
        "name": "YouTube",
        "icon": "▶️",
        "color": "#ff0000",
        "metrics": ["subscribers", "views", "watch_time", "likes", "comments"],
    },
    "reddit": {
        "name": "Reddit",
        "icon": "🔴",
        "color": "#ff4500",
        "metrics": ["karma", "posts", "comments", "upvotes", "awards"],
    },
    "hashnode": {
        "name": "Hashnode",
        "icon": "📝",
        "color": "#2962ff",
        "metrics": ["followers", "views", "reactions", "posts", "comments"],
    },
    "stackoverflow": {
        "name": "Stack Overflow",
        "icon": "📚",
        "color": "#f48024",
        "metrics": ["reputation", "answers", "questions", "votes", "badges"],
    },
    "producthunt": {
        "name": "Product Hunt",
        "icon": "🚀",
        "color": "#da552f",
        "metrics": ["upvotes", "followers", "products", "reviews", "collections"],
    },
}

def generate_base_metrics(platform_key):
    bases = {
        "github":       {"commits": 342, "stars": 1280, "followers": 512, "pull_requests": 47, "issues": 23},
        "twitter":      {"followers": 8400, "impressions": 52000, "mentions": 180, "retweets": 430, "likes": 2100},
        "devto":        {"views": 31000, "reactions": 940, "comments": 310, "followers": 1250, "posts": 28},
        "linkedin":     {"connections": 1600, "profile_views": 870, "post_impressions": 12000, "reactions": 540, "comments": 190},
        "youtube":      {"subscribers": 4200, "views": 89000, "watch_time": 3400, "likes": 6700, "comments": 870},
        "reddit":       {"karma": 24300, "posts": 118, "comments": 890, "upvotes": 7600, "awards": 34},
        "hashnode":     {"followers": 720, "views": 18000, "reactions": 640, "posts": 42, "comments": 280},
        "stackoverflow":{"reputation": 5620, "answers": 234, "questions": 58, "votes": 1800, "badges": 47},
        "producthunt":  {"upvotes": 890, "followers": 320, "products": 4, "reviews": 67, "collections": 28},
    }
    return bases.get(platform_key, {})

def fluctuate(value, pct=0.02):
    delta = int(value * pct * random.uniform(-1, 1))
    return max(0, value + delta)

def get_live_metrics(platform_key):
    base = generate_base_metrics(platform_key)
    return {k: fluctuate(v) for k, v in base.items()}

def get_history(platform_key, metric, points=20):
    base = generate_base_metrics(platform_key).get(metric, 1000)
    history = []
    val = base * 0.85
    for i in range(points):
        val += val * random.uniform(-0.01, 0.025)
        ts = (datetime.now() - timedelta(minutes=(points - i) * 3)).strftime("%H:%M")
        history.append({"time": ts, "value": round(val)})
    return history

def get_activity_feed(platform_key):
    feeds = {
        "github": [
            "Pushed 3 commits to main",
            "Opened PR #48: Add websocket support",
            "Starred torvalds/linux",
            "Merged PR #46: Fix auth bug",
            "Created new repo: ml-experiments",
        ],
        "twitter": [
            "Your tweet got 240 impressions",
            "@devuser retweeted your post",
            "New mention from @techblog",
            "Your thread got 89 likes",
            "Gained 12 new followers today",
        ],
        "devto": [
            "Your article reached 1,200 views",
            "New comment on 'Building APIs with Flask'",
            "Reaction on 'Python Tips for 2024'",
            "2 new followers today",
            "Your post was featured",
        ],
        "linkedin": [
            "Your post reached 3,400 people",
            "Sarah M. viewed your profile",
            "New connection request from @devlead",
            "Your article got 48 reactions",
            "Endorsed for Python by John D.",
        ],
        "youtube": [
            "New subscriber milestone: 4,200!",
            "Comment on 'Flask Tutorial #3'",
            "Your video got 320 new views",
            "Liked: 'Build a REST API'",
            "Community post got 87 likes",
        ],
        "reddit": [
            "Post upvoted 140 times",
            "Reply in r/Python got gold",
            "Your comment got 220 upvotes",
            "New DM from u/pythondev",
            "Post reached r/programming front page",
        ],
        "hashnode": [
            "Article: 'Flask + SocketIO' trending",
            "New follower: @webdevpro",
            "Comment on 'My Dev Journey'",
            "Your post got 95 reactions",
            "Featured in Hashnode digest",
        ],
        "stackoverflow": [
            "Your answer was accepted ✓",
            "Earned 'Nice Answer' badge",
            "Question upvoted 12 times",
            "+75 reputation today",
            "Answer on Flask routing got 8 votes",
        ],
        "producthunt": [
            "NeuralDash got 34 new upvotes",
            "Review posted by @techreviewer",
            "Featured in 'Dev Tools' collection",
            "New follower: @startup_hunter",
            "Product reached #5 of the day",
        ],
    }
    items = feeds.get(platform_key, ["No recent activity"])
    random.shuffle(items)
    now = datetime.now()
    return [
        {"text": items[i], "time": (now - timedelta(minutes=i * 7)).strftime("%H:%M")}
        for i in range(min(5, len(items)))
    ]

# --- Routes ---

@app.route("/")
def index():
    return render_template("index.html", platforms=PLATFORMS)

@app.route("/api/platforms")
def api_platforms():
    return jsonify(PLATFORMS)

@app.route("/api/metrics/<platform_key>")
def api_metrics(platform_key):
    if platform_key not in PLATFORMS:
        return jsonify({"error": "Unknown platform"}), 404
    metrics = get_live_metrics(platform_key)
    history = {m: get_history(platform_key, m) for m in list(metrics.keys())[:2]}
    feed = get_activity_feed(platform_key)
    return jsonify({"metrics": metrics, "history": history, "feed": feed})

# --- SocketIO ---

@socketio.on("connect")
def on_connect():
    emit("status", {"msg": "Connected to NeuralDash"})

@socketio.on("subscribe")
def on_subscribe(data):
    platforms = data.get("platforms", [])
    def push_loop():
        while True:
            for pk in platforms:
                if pk in PLATFORMS:
                    metrics = get_live_metrics(pk)
                    socketio.emit("metrics_update", {"platform": pk, "metrics": metrics})
            time.sleep(4)
    t = threading.Thread(target=push_loop, daemon=True)
    t.start()

if __name__ == "__main__":
    socketio.run(app, debug=True, port=5000)