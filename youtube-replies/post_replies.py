#!/usr/bin/env python3
"""Post approved replies from the CSV to YouTube, as your channel.

Run this on YOUR computer, not in the cloud session: it opens a browser so
you can sign in to the channel that owns the video.

Setup (once):
    pip install google-auth-oauthlib google-api-python-client
    Google Cloud Console -> APIs & Services -> Credentials ->
    Create OAuth client ID (Desktop app) -> download as client_secret.json
    next to this script.

Usage:
    python3 post_replies.py comments_<id>.csv

Only rows where the "approved" column is "yes" (or "نعم") are posted.
Posted rows are marked "posted" so a second run never posts twice.
The YouTube API quota allows about 200 replies per day on a default project.
"""
import csv
import os
import sys
import time

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/youtube.force-ssl"]
APPROVED = {"yes", "y", "نعم", "✅"}


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    with open(path, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    fields = list(rows[0].keys()) if rows else []

    todo = [r for r in rows
            if r.get("approved", "").strip().lower() in APPROVED and r.get("reply", "").strip()]
    if not todo:
        sys.exit("No approved replies to post.")
    print(f"{len(todo)} replies will be posted. Continue? [y/N] ", end="")
    if input().strip().lower() != "y":
        sys.exit("Cancelled.")

    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except Exception:
            creds = None
    if not creds or not creds.valid:
        creds = InstalledAppFlow.from_client_secrets_file(
            "client_secret.json", SCOPES).run_local_server(port=0)
        with open("token.json", "w") as f:
            f.write(creds.to_json())
    yt = build("youtube", "v3", credentials=creds)

    for r in todo:
        try:
            yt.comments().insert(part="snippet", body={"snippet": {
                "parentId": r["comment_id"], "textOriginal": r["reply"]}}).execute()
            r["approved"] = "posted"
            print(f"✓ {r['author']}")
        except Exception as e:  # keep going, report at the end
            print(f"✗ {r['author']}: {e}")
        time.sleep(4)  # human pace, avoids spam flags

    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
