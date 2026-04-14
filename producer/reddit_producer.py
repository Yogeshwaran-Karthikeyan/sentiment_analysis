"""
Reddit Real-Time Producer — fetches live posts from public subreddits.
Uses Reddit's public JSON API (no API key required).
Returns real social media text for sentiment analysis.
"""

import uuid
import time
import random
import requests
from datetime import datetime, timezone


# Subreddits to monitor (tech, finance, general sentiment-rich topics)
SUBREDDITS = [
    "technology", "artificial", "MachineLearning",
    "cryptocurrency", "CryptoMarkets",
    "wallstreetbets", "stocks", "investing",
    "worldnews", "news",
    "gadgets", "programming",
]

# Rotate User-Agent to avoid rate limiting
USER_AGENTS = [
    "SentimentStream/1.0 (Educational Project)",
    "SentimentAnalyzer/1.0 (Academic Research)",
    "DataPipeline/1.0 (Student Project)",
]

# Track already-seen post IDs to avoid duplicates
_seen_ids = set()
_MAX_SEEN = 5000  # cap memory usage


def fetch_reddit_posts(subreddit: str, limit: int = 25, sort: str = "new") -> list:
    """
    Fetch recent posts from a subreddit using Reddit's public JSON API.
    No authentication required for public subreddits.
    
    Args:
        subreddit: Subreddit name (without r/)
        limit: Number of posts to fetch (max 100)
        sort: Sort order — 'new', 'hot', 'rising'
    
    Returns:
        List of message dicts ready for the sentiment pipeline.
    """
    global _seen_ids

    url = f"https://www.reddit.com/r/{subreddit}/{sort}.json"
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "application/json",
    }
    params = {"limit": min(limit, 100), "raw_json": 1}

    try:
        resp = requests.get(url, headers=headers, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"  ⚠️  Reddit fetch failed for r/{subreddit}: {e}")
        return []

    posts = []
    children = data.get("data", {}).get("children", [])

    for child in children:
        post = child.get("data", {})
        reddit_id = post.get("id", "")

        # Skip already-seen posts
        if reddit_id in _seen_ids:
            continue
        _seen_ids.add(reddit_id)

        # Cap the seen set
        if len(_seen_ids) > _MAX_SEEN:
            _seen_ids = set(list(_seen_ids)[-(_MAX_SEEN // 2):])

        # Get text content — combine title + selftext
        title = post.get("title", "").strip()
        selftext = post.get("selftext", "").strip()
        text = title
        if selftext and len(selftext) > 10:
            # Append first 200 chars of body for richer text
            text += ". " + selftext[:200]

        # Skip very short or empty posts
        if len(text) < 15:
            continue

        # Skip media-only posts, mod posts, etc.
        if post.get("stickied") or post.get("distinguished"):
            continue

        # Build message in same format as mock_producer
        created_utc = post.get("created_utc", time.time())
        posts.append({
            "id": str(uuid.uuid4()),
            "text": text[:512],  # Limit text length for model
            "platform": "reddit",
            "timestamp": datetime.fromtimestamp(created_utc, tz=timezone.utc).isoformat(),
            "user": f"u/{post.get('author', 'unknown')}",
            "subreddit": f"r/{subreddit}",
            "score": post.get("score", 0),
            "num_comments": post.get("num_comments", 0),
            "reddit_id": reddit_id,
        })

    return posts


def fetch_from_multiple_subreddits(
    subreddits: list = None,
    posts_per_sub: int = 10,
    sort: str = "new",
) -> list:
    """
    Fetch recent posts from multiple subreddits.
    Randomly selects a subset of subreddits each call to spread requests.
    
    Returns combined list of message dicts.
    """
    if subreddits is None:
        subreddits = SUBREDDITS

    # Pick 3-4 random subreddits each cycle to avoid rate limiting
    selected = random.sample(subreddits, min(4, len(subreddits)))
    all_posts = []

    for sub in selected:
        posts = fetch_reddit_posts(sub, limit=posts_per_sub, sort=sort)
        all_posts.extend(posts)
        # Small delay between requests to respect rate limits
        time.sleep(0.5)

    random.shuffle(all_posts)
    return all_posts


if __name__ == "__main__":
    """Quick test — fetch and display some real Reddit posts."""
    print("🔍 Fetching live Reddit posts...\n")
    posts = fetch_from_multiple_subreddits(posts_per_sub=5, sort="hot")
    
    print(f"📊 Fetched {len(posts)} real posts:\n")
    for i, p in enumerate(posts[:10], 1):
        print(f"  {i}. [{p.get('subreddit', 'reddit')}] {p['text'][:80]}...")
        print(f"     Score: {p.get('score', 0)} | Comments: {p.get('num_comments', 0)}")
        print()
    
    if not posts:
        print("  No posts fetched. Check internet connection.")
