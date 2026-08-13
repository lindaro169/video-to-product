#!/usr/bin/env python3
"""抓取 YouTube 视频热门评论 → TSV（封装 yt-dlp --write-comments，免登录）。

用法：
  python fetch_comments.py <video_url_or_id> --limit 100 --out comments.tsv

输出 TSV 列：video_id, author, text, like_count, published_date, comment_id, url。
说明：
  - 依赖 yt-dlp（与本 skill 的 search_yt.py 共用）。
  - 评论是用户生成内容：下游一律标 D：候选线索，仅作"观众反馈/需求信号"聚合，
    不得当作事实结论或卖点。
  - 默认最多抓 limit 条评论，克制抓取、尊重平台规则；需要登录的视频本脚本不处理。
"""
from __future__ import annotations
import argparse, csv, subprocess, sys, json, tempfile
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description='抓取 YouTube 视频热门评论到 TSV')
    p.add_argument('video', help='视频 URL 或视频 ID')
    p.add_argument('--limit', type=int, default=100, help='最多抓取评论条数（默认 100）')
    p.add_argument('--out', required=True, type=Path, help='输出 TSV 路径')
    a = p.parse_args()

    if a.limit <= 0:
        p.error('--limit 必须 > 0')

    tmpdir = Path(tempfile.mkdtemp(prefix='yt_comments_'))
    info_path = tmpdir / 'info.json'
    cmd = [
        'yt-dlp',
        '--skip-download',
        '--write-comments',
        '--extractor-args', f'youtube:comment_sort=top;max_comments={a.limit}',
        '--dump-json',
        '--no-warnings',
        '--output', str(tmpdir / 'vid.%(ext)s'),
        a.video,
    ]
    try:
        with info_path.open('w', encoding='utf-8') as fout:
            proc = subprocess.run(cmd, stdout=fout, stderr=subprocess.PIPE, text=True,
                                  timeout=600)
    except subprocess.TimeoutExpired:
        print('error: 抓取超时（>600s），请缩小 --limit 或检查网络')
        sys.exit(2)
    if proc.returncode != 0:
        print('error: yt-dlp 退出码', proc.returncode)
        print(proc.stderr[-2000:])
        sys.exit(1)

    try:
        info = json.loads(info_path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        print('error: 无法读取 yt-dlp 输出:', e)
        sys.exit(1)

    rows = []
    for c in info.get('comments', []):
        rows.append({
            'video_id': info.get('id', ''),
            'author': (c.get('author') or '').replace('\t', ' '),
            'text': (c.get('text') or '').replace('\t', ' ').replace('\n', ' '),
            'like_count': c.get('like_count', 0),
            'published_date': c.get('timestamp', ''),
            'comment_id': c.get('id', ''),
            'url': f"https://www.youtube.com/watch?v={info.get('id', '')}&lc={c.get('id', '')}",
        })
    rows.sort(key=lambda r: r['like_count'], reverse=True)

    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else
                           ['video_id', 'author', 'text', 'like_count', 'published_date', 'comment_id', 'url'],
                           delimiter='\t')
        w.writeheader()
        w.writerows(rows)

    print('comments=', len(rows))
    print('output=', a.out)


if __name__ == '__main__':
    main()
