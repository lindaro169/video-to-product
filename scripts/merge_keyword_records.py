#!/usr/bin/env python3
"""将通用关键词研究 TSV 合并为一张带证据等级的统一 Excel 总表。

用法：
  python merge_keyword_records.py --output research.xlsx \
    --input record:records.tsv --input evidence:evidence.tsv --input lead:leads.tsv

类型：record / evidence / lead。输入共用统一 schema；支持中英文表头别名。
已被直接证据代表过的线索（按来源 ID/URL 判定）默认去重。

依赖：openpyxl（用 managed venv 的 pip 安装）。
"""
from __future__ import annotations
import argparse, csv
from pathlib import Path
from collections import Counter
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.utils import get_column_letter

HEADERS = ['统一ID', '记录类型', '证据等级', '名称/标题', '主题/类别', '研究关键词',
           '对象/受众/范围', '核心内容/证据', '方法/功能/流程', '商业/结果/影响',
           '来源发布者', '发布日期/数据日期', '来源类型', '来源ID', '来源标题',
           '来源链接', '风险/局限/人工检查', '内容状态']

ALIASES = {
    'kind': ['record_type', '记录类型'],
    'grade': ['evidence_grade', '证据等级'],
    'name': ['name_or_title', '名称/标题', '项目名称', '标题', '名称'],
    'topic': ['topic_category', '主题/类别', '主题', '类别'],
    'keywords': ['research_keywords', '研究关键词', 'queries', '命中关键词', '关键词'],
    'scope': ['scope', '对象/受众/范围', '目标客户/受众', '范围'],
    'content': ['core_content_evidence', '核心内容/证据', 'direct_evidence', '直接证据', '提取正文'],
    'method': ['method_function_process', '方法/功能/流程', 'workflow', '核心流程', '功能'],
    'result': ['commercial_result_impact', '商业/结果/影响', 'monetization', '变现方式', '结果'],
    'publisher': ['source_publisher', '来源发布者', 'publisher', 'channel', '频道', '作者'],
    'date': ['publication_date', '发布日期/数据日期', 'upload_date', '上传日期', '日期'],
    'source_type': ['source_type', '来源类型'],
    'source_id': ['source_id', '来源ID', 'video_id', '视频ID'],
    'source_title': ['source_title', '来源标题'],
    'url': ['source_url', '来源链接', 'url', '链接'],
    'risk': ['risk_limitations', '风险/局限/人工检查', 'risks_and_human_review', '风险'],
    'status': ['content_status', '内容状态', '当前状态'],
}

DEFAULT = {
    'record': ('案例/项目', 'A：直接来源已验证', '已结构化'),
    'evidence': ('内容原文证据', 'B：明确原文证据', '已提取原文'),
    'lead': ('候选线索', 'D：候选线索', '未取得正文'),
}

RANK = {'A：直接来源已验证': 0, 'B：明确原文证据': 1, 'C：有限公开证据': 2, 'D：候选线索': 3}


def rows_from_tsv(path: Path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def val(row, key):
    for h in ALIASES[key]:
        v = row.get(h)
        if v not in (None, ''):
            return str(v).strip()
    return ''


def norm(row, kind):
    default_kind, default_grade, default_status = DEFAULT[kind]
    return [
        '', val(row, 'kind') or default_kind,
        val(row, 'grade') or default_grade,
        val(row, 'name') or val(row, 'source_title'),
        val(row, 'topic'), val(row, 'keywords'), val(row, 'scope'),
        val(row, 'content') or ('未取得正文；不按标题推断内容。' if kind == 'lead' else ''),
        val(row, 'method'), val(row, 'result'), val(row, 'publisher'),
        val(row, 'date'), val(row, 'source_type'), val(row, 'source_id'),
        val(row, 'source_title') or val(row, 'name'), val(row, 'url'),
        val(row, 'risk'), val(row, 'status') or default_status,
    ]


def stable_key(row):
    return row[13] or row[15] or (row[14] + '|' + row[10] + '|' + row[11])


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--input', action='append', default=[], metavar='TYPE:FILE')
    p.add_argument('--keep-duplicate-leads', action='store_true')
    a = p.parse_args()
    if not a.input:
        p.error('Supply at least one --input TYPE:FILE.')

    direct, leads = [], []
    for spec in a.input:
        try:
            kind, path = spec.split(':', 1)
        except ValueError:
            p.error(f'Bad --input: {spec}')
        if kind not in DEFAULT:
            p.error(f'Unsupported type: {kind}')
        for source in rows_from_tsv(Path(path)):
            item = norm(source, kind)
            (leads if kind == 'lead' else direct).append(item)

    represented = {stable_key(x) for x in direct if stable_key(x)}
    final = direct + [x for x in leads
                      if a.keep_duplicate_leads or not stable_key(x) or stable_key(x) not in represented]
    final.sort(key=lambda r: (RANK.get(r[2], 9), r[12], r[10], r[3]))
    for i, row in enumerate(final, 1):
        row[0] = f'KR-{i:04d}'

    wb = Workbook()
    ws = wb.active
    ws.title = '关键词研究总表'
    ws.sheet_view.showGridLines = False
    ws.append(HEADERS)
    navy = '17365D'
    white = 'FFFFFF'
    side = Side(style='thin', color='C9D2D9')
    border = Border(left=side, right=side, top=side, bottom=side)
    colors = {'A：直接来源已验证': 'E2F0D9', 'B：明确原文证据': 'DDEBF7',
              'C：有限公开证据': 'FFF2CC', 'D：候选线索': 'FCE4D6'}

    for c in ws[1]:
        c.font = Font(name='Microsoft YaHei', size=10, bold=True, color=white)
        c.fill = PatternFill('solid', fgColor=navy)
        c.border = border
        c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    ws.row_dimensions[1].height = 42

    for row in final:
        ws.append(row)
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=1, max_col=len(HEADERS)):
        fill = colors.get(row[2].value, 'F3F6F8')
        for c in row:
            c.font = Font(name='Microsoft YaHei', size=9)
            c.fill = PatternFill('solid', fgColor=fill)
            c.border = border
            c.alignment = Alignment(wrap_text=True, vertical='top')
        if isinstance(row[15].value, str) and row[15].value.startswith('http'):
            row[15].hyperlink = row[15].value
            row[15].style = 'Hyperlink'
        ws.row_dimensions[row[0].row].height = 100 if row[2].value != 'D：候选线索' else 54

    ws.freeze_panes = 'D2'
    ws.auto_filter.ref = f'A1:{get_column_letter(len(HEADERS))}{ws.max_row}'
    tab = Table(displayName='KeywordResearchUnified',
                ref=f'A1:{get_column_letter(len(HEADERS))}{ws.max_row}')
    tab.tableStyleInfo = TableStyleInfo(name='TableStyleMedium2', showRowStripes=False, showColumnStripes=False)
    ws.add_table(tab)

    widths = [12, 18, 22, 40, 26, 35, 28, 100, 75, 45, 25, 17, 20, 18, 50, 48, 56, 20]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    a.output.parent.mkdir(parents=True, exist_ok=True)
    wb.save(a.output)
    print('rows=', len(final))
    print('grades=', dict(Counter(x[2] for x in final)))
    print('output=', a.output)


if __name__ == '__main__':
    main()
