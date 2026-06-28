from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO
from urllib.parse import urlparse
from dotenv import load_dotenv
import requests
import random
import os

load_dotenv()

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")
PRODUCTHUNT_CLIENT_ID = os.getenv("PRODUCTHUNT_CLIENT_ID")
PRODUCTHUNT_CLIENT_SECRET = os.getenv("PRODUCTHUNT_CLIENT_SECRET")

PLATFORM_PATTERNS = {
    "github": {
        "domains": ["github.com"],
        "extract": lambda path: path.strip("/").split("/")[0] if path.strip("/") else None,
        "label": "GitHub", "icon": "🔥", "live": True
    },
    "devto": {
        "domains": ["dev.to"],
        "extract": lambda path: path.strip("/").split("/")[0] if path.strip("/") else None,
        "label": "Dev.to", "icon": "👩‍💻", "live": True
    },
    "linkedin": {
        "domains": ["linkedin.com"],
        "extract": lambda path: path.strip("/").split("/")[1] if len(path.strip("/").split("/")) > 1 else None,
        "label": "LinkedIn", "icon": "💼", "live": False
    },
    "youtube": {
    "domains": ["youtube.com"],
    "extract": lambda path: path.strip("/").split("/")[-1].lstrip("@") if path.strip("/") else None,
    "label": "YouTube", "icon": "▶️", "live": True

    },
    "reddit": {
        "domains": ["reddit.com"],
        "extract": lambda path: path.strip("/").split("/")[1] if len(path.strip("/").split("/")) > 1 else None,
        "label": "Reddit", "icon": "🤖", "live": False
    },
    "hashnode": {
        "domains": ["hashnode.com", "hashnode.dev"],
        "extract": lambda path: path.strip("/").split("/")[0] if path.strip("/") else None,
        "label": "Hashnode", "icon": "📝", "live": True
    },
    "stackoverflow": {
        "domains": ["stackoverflow.com"],
        "extract": lambda path: path.strip("/").split("/")[2] if len(path.strip("/").split("/")) > 2 else None,
        "label": "Stack Overflow", "icon": "📚", "live": True
    },
    "producthunt": {
        "domains": ["producthunt.com"],
        "extract": lambda path: path.strip("/").split("/")[1] if len(path.strip("/").split("/")) > 1 else None,
        "label": "Product Hunt", "icon": "🚀", "live": True
    },
    "dailydev": {
        "domains": ["daily.dev", "app.daily.dev"],
        "extract": lambda path: path.strip("/").split("/")[0] if path.strip("/") else None,
        "label": "Daily Dev", "icon": "📰", "live": False
    }
}

def detect_platform(url):
    try:
        parsed = urlparse(url if url.startswith("http") else "https://" + url)
        domain = parsed.netloc.lower().replace("www.", "")
        path = parsed.path
        for platform_key, config in PLATFORM_PATTERNS.items():
            for d in config["domains"]:
                if domain == d or domain.endswith("." + d):
                    username = config["extract"](path)
                    if username and username not in ["", "in", "u", "user", "@"]:
                        return platform_key, username.lstrip("@")
        return None, None
    except:
        return None, None

def fetch_github(username):
    try:
        u = requests.get(f"https://api.github.com/users/{username}", timeout=8).json()
        if u.get("message") == "Not Found":
            return None, "GitHub user not found."
        repos_r = requests.get(f"https://api.github.com/users/{username}/repos?per_page=100&sort=stars", timeout=8).json()
        total_stars = sum(r.get("stargazers_count", 0) for r in repos_r) if isinstance(repos_r, list) else 0
        languages = list({r["language"] for r in repos_r if isinstance(repos_r, list) and r.get("language")})[:4]
        pinned = repos_r[0]["name"] if isinstance(repos_r, list) and repos_r else "N/A"
        return {
            "username": username,
            "platform": "GitHub",
            "icon": "🔥",
            "platform_key": "github",
            "live": True,
            "bio": u.get("bio") or f"Developer on GitHub as {username}.",
            "location": u.get("location") or "",
            "joined": u.get("created_at", "")[:4],
            "verified": u.get("site_admin", False),
            "repos": u.get("public_repos", 0),
            "stars": total_stars,
            "followers": u.get("followers", 0),
            "following": u.get("following", 0),
            "top_languages": languages,
            "pinned_repo": pinned,
            "summary": f"{username} has {u.get('public_repos', 0)} public repos, {u.get('followers', 0)} followers, and {total_stars} total stars on GitHub."
        }, None
    except Exception as e:
        return None, f"GitHub API error: {str(e)}"

def fetch_devto(username):
    try:
        u = requests.get(f"https://dev.to/api/users/by_username?url={username}", timeout=8).json()
        if "error" in u:
            return None, "Dev.to user not found."
        articles_r = requests.get(f"https://dev.to/api/articles?username={username}&per_page=100", timeout=8).json()
        posts = len(articles_r) if isinstance(articles_r, list) else 0
        reactions = sum(a.get("positive_reactions_count", 0) for a in articles_r) if isinstance(articles_r, list) else 0
        comments = sum(a.get("comments_count", 0) for a in articles_r) if isinstance(articles_r, list) else 0
        tags = []
        if isinstance(articles_r, list):
            for a in articles_r:
                tags += a.get("tag_list", [])
            tags = list(dict.fromkeys(tags))[:4]
        return {
            "username": username,
            "platform": "Dev.to",
            "icon": "👩‍💻",
            "platform_key": "devto",
            "live": True,
            "bio": u.get("summary") or f"Developer writing on Dev.to as {username}.",
            "location": u.get("location") or "",
            "joined": u.get("joined_at", "")[:4],
            "verified": False,
            "posts": posts,
            "followers": u.get("followers_count", 0),
            "reactions": reactions,
            "comments": comments,
            "top_tags": tags,
            "summary": f"{username} has written {posts} articles on Dev.to with {reactions} total reactions."
        }, None
    except Exception as e:
        return None, f"Dev.to API error: {str(e)}"

def fetch_stackoverflow(username):
    try:
        r = requests.get(f"https://api.stackexchange.com/2.3/users/{username}?site=stackoverflow", timeout=8).json()
        if not r.get("items"):
            return None, "Stack Overflow user not found."
        u = r["items"][0]
        badges = u.get("badge_counts", {})
        top_tags_r = requests.get(f"https://api.stackexchange.com/2.3/users/{username}/tags?site=stackoverflow&pagesize=5", timeout=8).json()
        top_tags = [t["name"] for t in top_tags_r.get("items", [])][:3]
        return {
            "username": u.get("display_name", username),
            "platform": "Stack Overflow",
            "icon": "📚",
            "platform_key": "stackoverflow",
            "live": True,
            "bio": f"Stack Overflow member since {str(u.get('creation_date', ''))[:4]}.",
            "location": u.get("location") or "",
            "joined": str(u.get("creation_date", ""))[:4],
            "verified": u.get("is_moderator", False),
            "reputation": u.get("reputation", 0),
            "answers": u.get("answer_count", 0),
            "questions": u.get("question_count", 0),
            "badges": {"gold": badges.get("gold", 0), "silver": badges.get("silver", 0), "bronze": badges.get("bronze", 0)},
            "top_tags": top_tags,
            "summary": f"{u.get('display_name', username)} has {u.get('reputation', 0)} reputation with {u.get('answer_count', 0)} answers on Stack Overflow."
        }, None
    except Exception as e:
        return None, f"Stack Overflow API error: {str(e)}"

def fetch_hashnode(username):
    try:
        query = """
        query GetUser($username: String!) {
          user(username: $username) {
            name username bio { text }
            location dateJoined
            followersCount
            numPosts numReactions
            publications(first: 1) { edges { node { title followersCount } } }
          }
        }
        """
        r = requests.post("https://gql.hashnode.com", json={"query": query, "variables": {"username": username}}, timeout=8).json()
        u = r.get("data", {}).get("user")
        if not u:
            return None, "Hashnode user not found."
        pub = u.get("publications", {}).get("edges", [])
        newsletter_subs = pub[0]["node"]["followersCount"] if pub else 0
        return {
            "username": username,
            "platform": "Hashnode",
            "icon": "📝",
            "platform_key": "hashnode",
            "live": True,
            "bio": (u.get("bio") or {}).get("text") or f"Writing on Hashnode as {username}.",
            "location": u.get("location") or "",
            "joined": str(u.get("dateJoined") or "")[:4],
            "verified": False,
            "articles": u.get("numPosts", 0),
            "followers": u.get("followersCount", 0),
            "reactions": u.get("numReactions", 0),
            "newsletter_subs": newsletter_subs,
            "summary": f"{username} has published {u.get('numPosts', 0)} articles on Hashnode with {u.get('numReactions', 0)} reactions."
        }, None
    except Exception as e:
        return None, f"Hashnode API error: {str(e)}"

def fetch_youtube(username):
    try:
        if not YOUTUBE_API_KEY:
            return None, "YouTube API key not configured."
        handle = username.lstrip("@")
        r = requests.get(f"https://www.googleapis.com/youtube/v3/channels?part=snippet,statistics&forHandle={handle}&key={YOUTUBE_API_KEY}", timeout=8).json()
        if not r.get("items"):
            r2 = requests.get(f"https://www.googleapis.com/youtube/v3/search?part=snippet&type=channel&q={handle}&key={YOUTUBE_API_KEY}", timeout=8).json()
            if not r2.get("items"):
                return None, "YouTube channel not found."
            channel_id = r2["items"][0]["id"]["channelId"]
            r = requests.get(f"https://www.googleapis.com/youtube/v3/channels?part=snippet,statistics&id={channel_id}&key={YOUTUBE_API_KEY}", timeout=8).json()
            if not r.get("items"):
                return None, "YouTube channel not found."
        ch = r["items"][0]
        stats = ch.get("statistics", {})
        snippet = ch.get("snippet", {})
        return {
            "username": snippet.get("title", username),
            "platform": "YouTube",
            "icon": "▶️",
            "platform_key": "youtube",
            "live": True,
            "bio": snippet.get("description", "")[:120] or f"YouTube channel by {username}.",
            "location": snippet.get("country") or "",
            "joined": snippet.get("publishedAt", "")[:4],
            "verified": False,
            "subscribers": int(stats.get("subscriberCount", 0)),
            "videos": int(stats.get("videoCount", 0)),
            "total_views": int(stats.get("viewCount", 0)),
            "avg_views": int(stats.get("viewCount", 0)) // max(int(stats.get("videoCount", 1)), 1),
            "summary": f"{snippet.get('title', username)} has {stats.get('subscriberCount', 0)} subscribers and {stats.get('videoCount', 0)} videos on YouTube."
        }, None
    except Exception as e:
        return None, f"YouTube API error: {str(e)}"

def fetch_producthunt(username):
    try:
        if not PRODUCTHUNT_CLIENT_ID or not PRODUCTHUNT_CLIENT_SECRET:
            return None, "Product Hunt API keys not configured."
        token_r = requests.post(
            "https://api.producthunt.com/v2/oauth/token",
            json={"client_id": PRODUCTHUNT_CLIENT_ID, "client_secret": PRODUCTHUNT_CLIENT_SECRET, "grant_type": "client_credentials"},
            timeout=8
        ).json()
        token = token_r.get("access_token")
        if not token:
            return None, "Product Hunt authentication failed."
        query = """
        query GetUser($username: String!) {
          user(username: $username) {
            name username headline votesCount followersCount followingCount productsCount createdAt
          }
        }
        """
        r = requests.post(
            "https://api.producthunt.com/v2/api/graphql",
            json={"query": query, "variables": {"username": username}},
            headers={"Authorization": f"Bearer {token}"},
            timeout=8
        ).json()
        u = r.get("data", {}).get("user")
        if not u:
            return None, "Product Hunt user not found."
        return {
            "username": username,
            "platform": "Product Hunt",
            "icon": "🚀",
            "platform_key": "producthunt",
            "live": True,
            "bio": u.get("headline") or f"Maker on Product Hunt as {username}.",
            "location": "",
            "joined": str(u.get("createdAt") or "")[:4],
            "verified": False,
            "products": u.get("productsCount", 0),
            "upvotes_received": u.get("votesCount", 0),
            "followers": u.get("followersCount", 0),
            "following": u.get("followingCount", 0),
            "maker": u.get("productsCount", 0) > 0,
            "summary": f"{username} has launched {u.get('productsCount', 0)} products and received {u.get('votesCount', 0)} upvotes on Product Hunt."
        }, None
    except Exception as e:
        return None, f"Product Hunt API error: {str(e)}"

def generate_mock_data(platform, username):
    seed = sum(ord(c) for c in username)
    random.seed(seed)
    base = {
        "username": username,
        "platform": PLATFORM_PATTERNS[platform]["label"],
        "icon": PLATFORM_PATTERNS[platform]["icon"],
        "platform_key": platform,
        "live": False,
        "joined": f"20{random.randint(15,23)}",
        "bio": f"Developer & builder sharing ideas about code and tech.",
        "location": random.choice(["San Francisco, CA", "Lagos, NG", "Berlin, DE", "London, UK", "Remote"]),
        "verified": random.choice([True, False])
    }
    extras = {
        "linkedin": {
            "connections": f"{random.randint(100, 900)}+",
            "followers": random.randint(200, 5000),
            "posts": random.randint(10, 200),
            "endorsements": random.randint(10, 80),
            "open_to_work": random.choice([True, False]),
            "summary": f"{username} has a professional LinkedIn presence with endorsements in software development."
        },
        "reddit": {
            "karma": random.randint(100, 50000),
            "post_karma": random.randint(50, 20000),
            "comment_karma": random.randint(50, 30000),
            "awards": random.randint(0, 20),
            "active_subs": random.sample(["r/programming", "r/webdev", "r/python", "r/learnprogramming", "r/javascript"], 3),
            "summary": f"{username} is an active Reddit contributor with strong presence in developer communities."
        },
        "dailydev": {
            "reputation": random.randint(50, 5000),
            "articles_read": random.randint(50, 2000),
            "upvotes": random.randint(10, 500),
            "streak_days": random.randint(1, 365),
            "top_tags": random.sample(["JavaScript", "Python", "DevOps", "AI", "Open Source"], 3),
            "summary": f"{username} is a consistent Daily Dev reader with a strong learning streak."
        }
    }
    return {**base, **extras.get(platform, {})}

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/lookup", methods=["POST"])
def lookup():
    data = request.get_json()
    url = data.get("url", "").strip()
    if not url:
        return jsonify({"error": "No URL provided"}), 400
    platform, username = detect_platform(url)
    if not platform:
        return jsonify({"error": "Could not detect platform or extract username from this URL."}), 400

    is_live = PLATFORM_PATTERNS[platform]["live"]
    if is_live:
        fetchers = {
            "github": fetch_github,
            "devto": fetch_devto,
            "stackoverflow": fetch_stackoverflow,
            "hashnode": fetch_hashnode,
            "youtube": fetch_youtube,
            "producthunt": fetch_producthunt,
        }
        fetcher = fetchers.get(platform)
        if fetcher:
            result, error = fetcher(username)
            if error:
                return jsonify({"error": error}), 400
            return jsonify({"success": True, "data": result})

    mock = generate_mock_data(platform, username)
    return jsonify({"success": True, "data": mock})


@app.route("/compare", methods=["POST"])
def compare():
    data = request.get_json() or {}
    profile = data.get("profile", {})
    requirements = data.get("requirements", {})
    
    results = []
    matched = 0
    total = 0
    
    # Skills / languages check
    required_skills = [s.strip().lower() for s in requirements.get("skills", "").split(",") if s.strip()]
    if required_skills:
        profile_langs = [l.lower() for l in (profile.get("top_languages") or profile.get("top_tags") or [])]
        for skill in required_skills:
            total += 1
            found = any(skill in lang for lang in profile_langs)
            results.append({
                "label": f"Skill: {skill.title()}",
                "matched": found,
                "detail": "Found in profile" if found else "Not found in profile"
            })
            if found:
                matched += 1
    
    # Min repos
    min_repos = requirements.get("min_repos")
    if min_repos and profile.get("repos") is not None:
        total += 1
        actual = profile.get("repos", 0)
        ok = actual >= int(min_repos)
        results.append({
            "label": f"Min Repos ({min_repos})",
            "matched": ok,
            "detail": f"Has {actual} repos"
        })
        if ok:
            matched += 1
    
    # Min stars
    min_stars = requirements.get("min_stars")
    if min_stars and profile.get("stars") is not None:
        total += 1
        actual = profile.get("stars", 0)
        ok = actual >= int(min_stars)
        results.append({
            "label": f"Min Stars ({min_stars})",
            "matched": ok,
            "detail": f"Has {actual} stars"
        })
        if ok:
            matched += 1
    
    # Min followers
    min_followers = requirements.get("min_followers")
    if min_followers and profile.get("followers") is not None:
        total += 1
        actual = profile.get("followers", 0)
        ok = actual >= int(min_followers)
        results.append({
            "label": f"Min Followers ({min_followers})",
            "matched": ok,
            "detail": f"Has {actual} followers"
        })
        if ok:
            matched += 1
    
    # Keywords in bio/summary
    keywords = [k.strip().lower() for k in requirements.get("keywords", "").split(",") if k.strip()]
    if keywords:
        haystack = f"{profile.get('bio', '')} {profile.get('summary', '')}".lower()
        for kw in keywords:
            total += 1
            found = kw in haystack
            results.append({
                "label": f"Keyword: {kw.title()}",
                "matched": found,
                "detail": "Mentioned in profile" if found else "Not mentioned in profile"
            })
            if found:
                matched += 1
    
    if total == 0:
        return jsonify({"error": "No requirements provided."}), 400
    
    score = round((matched / total) * 100)
    if score >= 80:
        verdict = "Strong Fit"
        verdict_color = "#00c896"
    elif score >= 50:
        verdict = "Partial Fit"
        verdict_color = "#f5a623"
    else:
        verdict = "Not a Fit"
        verdict_color = "#e05c5c"
    
    return jsonify({
        "success": True,
        "score": score,
        "matched": matched,
        "total": total,
        "verdict": verdict,
        "verdict_color": verdict_color,
        "results": results
    })


if __name__ == "__main__":
    socketio.run(app, debug=True)
