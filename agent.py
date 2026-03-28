import os
import requests
import json
from groq import Groq
from dotenv import load_dotenv
from datetime import datetime

# Load your secret API key
load_dotenv()
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

# ── SETTINGS ──────────────────────────────────────────────
SUBREDDITS = [
    "Insurance",
    "Medicare",
    "personalfinance",
    "homeowners",
    "Texas"
]

HEADERS = {"User-Agent": "BaseyInsuranceBot/1.0"}

# ── STEP 1: FETCH REDDIT POSTS ─────────────────────────────
def fetch_reddit_posts(subreddit, limit=5):
    url = f"https://www.reddit.com/r/{subreddit}/top.json?limit={limit}&t=day"
    try:
        response = requests.get(url, headers=HEADERS)
        data = response.json()
        posts = []
        for post in data["data"]["children"]:
            p = post["data"]
            posts.append({
                "title": p["title"],
                "upvotes": p["ups"],
                "comments": p["num_comments"],
                "subreddit": subreddit,
                "url": f"https://reddit.com{p['permalink']}"
            })
        return posts
    except Exception as e:
        print(f"Error fetching r/{subreddit}: {e}")
        return []

# ── STEP 2: FILTER RELEVANT POSTS ─────────────────────────
def filter_relevant_posts(posts):
    keywords = [
        "insurance", "medicare", "coverage", "claim", "premium",
        "deductible", "policy", "rate", "quote", "agent",
        "homeowners", "auto", "life insurance", "flood", "texas"
    ]
    relevant = []
    for post in posts:
        title_lower = post["title"].lower()
        if any(keyword in title_lower for keyword in keywords):
            if post["upvotes"] >= 10:
                relevant.append(post)
    return relevant

# ── STEP 3: GENERATE DRAFT WITH GROQ AI ───────────────────
def generate_draft(post, platform):
    platform_instructions = {
        "Facebook": "Write in a warm, friendly, community tone. Keep it under 150 words. End with a soft call to action.",
        "LinkedIn": "Write in a professional, educational tone. Keep it under 120 words. Position Basey Insurance as an expert.",
        "Instagram": "Write in a casual, engaging tone. Keep it under 80 words. Add 5 relevant hashtags at the end."
    }

    prompt = f"""
You are a social media manager for Basey Insurance, a local insurance agency in Arlington, Texas.
Phone: (972) 891-9567
Website: Basey-Insurance.com

A Reddit user posted this in r/{post['subreddit']}:
"{post['title']}"

This post has {post['upvotes']} upvotes and {post['comments']} comments — meaning many people have this question.

Write a {platform} post that:
1. Addresses this exact concern
2. Provides genuinely helpful insurance advice
3. Mentions Basey Insurance naturally
4. Includes the phone number or website

{platform_instructions[platform]}

Write only the post text. No explanations, no labels.
"""

    chat_completion = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model="llama-3.3-70b-versatile",
    )
    return chat_completion.choices[0].message.content

# ── STEP 4: SAVE RESULTS TO FILE ──────────────────────────
def save_results(results):
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
    filename = f"drafts_{timestamp}.json"
    with open(filename, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\n✅ Drafts saved to: {filename}")

# ── MAIN: RUN THE AGENT ───────────────────────────────────
def run_agent():
    print("🤖 Basey Insurance Agent Starting...")
    print("=" * 50)

    all_posts = []

    # Fetch from all subreddits
    for subreddit in SUBREDDITS:
        print(f"📡 Fetching r/{subreddit}...")
        posts = fetch_reddit_posts(subreddit, limit=5)
        all_posts.extend(posts)
        print(f"   Found {len(posts)} posts")

    # Filter relevant ones
    relevant = filter_relevant_posts(all_posts)
    print(f"\n🎯 Found {len(relevant)} relevant posts out of {len(all_posts)} total")

    if not relevant:
        print("❌ No relevant posts found today. Try again tomorrow!")
        return

    # Generate drafts for top 3 posts
    results = []
    top_posts = sorted(relevant, key=lambda x: x["upvotes"], reverse=True)[:3]

    for i, post in enumerate(top_posts, 1):
        print(f"\n✍️  Generating drafts for post {i}/{len(top_posts)}...")
        print(f"   Reddit: \"{post['title'][:60]}...\"")

        drafts = {}
        for platform in ["Facebook", "LinkedIn", "Instagram"]:
            print(f"   → Writing {platform} draft...")
            drafts[platform] = generate_draft(post, platform)

        results.append({
            "reddit_post": post,
            "drafts": drafts
        })

    # Print results to screen
    print("\n" + "=" * 50)
    print("📋 TODAY'S CONTENT DRAFTS FOR BASEY INSURANCE")
    print("=" * 50)

    for item in results:
        post = item["reddit_post"]
        print(f"\n🔴 REDDIT SOURCE: r/{post['subreddit']}")
        print(f"   \"{post['title']}\"")
        print(f"   ⬆️  {post['upvotes']} upvotes | 💬 {post['comments']} comments")
        print(f"   🔗 {post['url']}")

        for platform, draft in item["drafts"].items():
            print(f"\n   📱 {platform.upper()} DRAFT:")
            print(f"   {'-'*40}")
            print(f"   {draft}")

    # Save to file
    save_results(results)

# Run it!
if __name__ == "__main__":
    run_agent()
