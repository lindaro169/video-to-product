#!/usr/bin/env python3
"""Search YouTube via yt-dlp (no API key, no points) and emit a CSV of top videos.

This is a bundled, portable script for the `video-to-product` skill.
WorkBuddy runs it on behalf of the user — the user never edits this file.

Coverage principle: a single keyword reliably returns only the top ~80-100
results. To cover a topic broadly, pass MANY keywords (English + Chinese,
with year variants) and dedupe by video id. The `--since` flag filters by
publish date (format YYYY-MM-DD) after fetch — do NOT rely on the year in
the keyword alone.

Usage:
    python search_yt.py --keywords "AI赚钱" "AI副业" "make money with AI 2026" \
        --per 100 --since 2026-01-01 --out youtube_topic_top.csv

Output columns: rank, view_count, title, uploader, duration, upload_date, url, kw
"""
import argparse
import csv
import shutil
import subprocess


def _find_ytdlp() -> str:
    """Locate yt-dlp on PATH; no hardcoded machine-specific paths."""
    found = shutil.which("yt-dlp")
    if found:
        return found
    raise RuntimeError(
        "yt-dlp 未找到：请先安装（pip install yt-dlp）或放到 PATH。"
    )


YTDLP = _find_ytdlp()

TEMPLATE = (
    "%(view_count)s|||%(title)s|||%(uploader)s|||%(duration)s|||"
    "%(webpage_url)s|||%(upload_date)s|||%(id)s"
)


def search_one(kw: str, per: int) -> list[dict]:
    cmd = [YTDLP, "--no-warnings", "--print", TEMPLATE, f"ytsearch{per}:{kw}"]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
    except subprocess.TimeoutExpired:
        print(f"  [warn] keyword timed out: {kw}")
        return []
    rows = []
    for line in out.stdout.splitlines():
        line = line.strip()
        if not line or "|||" not in line:
            continue
        parts = line.split("|||")
        if len(parts) != 7:
            continue
        vc, title, up, dur, url, date, vid = parts
        rows.append(
            {
                "view_count": vc or "0",
                "title": title,
                "uploader": up,
                "duration": dur,
                "upload_date": date,
                "url": url,
                "kw": kw,
                "id": vid,
            }
        )
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keywords", nargs="+", required=True)
    ap.add_argument("--per", type=int, default=100)
    ap.add_argument("--since", default="", help="YYYY-MM-DD, filter by upload_date")
    ap.add_argument("--out", default="youtube_topic_top.csv")
    args = ap.parse_args()

    seen, uniq = set(), []
    for kw in args.keywords:
        print(f"  searching: {kw}")
        for r in search_one(kw, args.per):
            if r["id"] in seen:
                continue
            seen.add(r["id"])
            uniq.append(r)

    if args.since:
        ymd = args.since.replace("-", "")
        uniq = [r for r in uniq if (r["upload_date"] or "") >= ymd]

    uniq.sort(key=lambda x: int(x["view_count"] or 0), reverse=True)

    with open(args.out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(
            ["rank", "view_count", "title", "uploader", "duration", "upload_date", "url", "kw"]
        )
        for i, r in enumerate(uniq, 1):
            w.writerow(
                [
                    i,
                    r["view_count"],
                    r["title"],
                    r["uploader"],
                    r["duration"],
                    r["upload_date"],
                    r["url"],
                    r["kw"],
                ]
            )
    print(f"WROTE {args.out}: {len(uniq)} unique videos")


if __name__ == "__main__":
    main()
