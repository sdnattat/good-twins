#!/usr/bin/env python3
"""Fetch every top-level comment of a YouTube video into a CSV file.

Usage:
    python3 fetch_comments.py <youtube-url-or-video-id> [output.csv]

The API key is read from the YT_API_KEY environment variable. In the cloud
session the proxy injects the key into the X-Goog-Api-Key header, so the
variable can stay unset there.
"""
import csv
import os
import re
import sys

import requests

API = "https://www.googleapis.com/youtube/v3/commentThreads"


def video_id(value: str) -> str:
    patterns = [
        r"(?:v=|/shorts/|youtu\.be/|/embed/|/live/)([A-Za-z0-9_-]{11})",
        r"^([A-Za-z0-9_-]{11})$",
    ]
    for p in patterns:
        m = re.search(p, value)
        if m:
            return m.group(1)
    sys.exit(f"Could not find a video id in: {value}")


def fetch(vid: str):
    headers = {"X-Goog-Api-Key": os.environ.get("YT_API_KEY", "placeholder")}
    params = {
        "part": "snippet,replies",
        "videoId": vid,
        "maxResults": 100,
        "textFormat": "plainText",
        "order": "time",
    }
    while True:
        r = requests.get(API, params=params, headers=headers, timeout=30)
        if r.status_code != 200:
            sys.exit(f"API error {r.status_code}: {r.text[:500]}")
        data = r.json()
        for item in data.get("items", []):
            top = item["snippet"]["topLevelComment"]
            s = top["snippet"]
            replies = item.get("replies", {}).get("comments", [])
            yield {
                "comment_id": top["id"],
                "author": s.get("authorDisplayName", ""),
                "text": s.get("textDisplay", "").replace("\r", " "),
                "likes": s.get("likeCount", 0),
                "published": s.get("publishedAt", ""),
                "reply_count": item["snippet"].get("totalReplyCount", 0),
                "existing_replies": " || ".join(
                    f'{c["snippet"].get("authorDisplayName","")}: {c["snippet"].get("textDisplay","")}'
                    for c in replies
                ),
                "language": "",
                "type": "",
                "reply": "",
                "approved": "",
            }
        token = data.get("nextPageToken")
        if not token:
            break
        params["pageToken"] = token


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    vid = video_id(sys.argv[1])
    out = sys.argv[2] if len(sys.argv) > 2 else f"comments_{vid}.csv"
    rows = list(fetch(vid))
    fields = ["comment_id", "author", "text", "likes", "published",
              "reply_count", "existing_replies", "language", "type",
              "reply", "approved"]
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} comments saved to {out}")


if __name__ == "__main__":
    main()
