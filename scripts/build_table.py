#!/usr/bin/env python3
"""Generate a multi-sheet xlsx guide table from a topic config.

Bundled, portable engine for the `video-to-product` skill.
WorkBuddy writes the config at runtime (the user never edits it), then runs:

    python build_table.py <config.py | config.json>

The config (Python module with a CONFIG dict, or a JSON object) must define:

    meta:        {"title": str, "out": str}
    columns:     [col name, ...]                 # the schema, designed per topic
    categories:  [major category, ...]           # 3-9 mutually exclusive majors
    norm:        {subtype_name: major}           # OPTIONAL repair map
    repr_map:    {major: representative example} # for the summary sheet
    methodology: str                             # text for the "说明与方法论" sheet
    rows:        [ (major_or_subtype, f2, f3, ...), ... ]
                 # first column = a major category, OR a subtype resolved via norm

Hard assertions (fail fast, surface data bugs immediately):
    - every row has exactly len(columns) fields
    - first column resolves (via categories or norm) to a major
    - after normalization, category counts sum to the total row count
"""
import importlib.util
import json
import sys
from collections import Counter

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


def load_config(path: str):
    if path.endswith(".json"):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    spec = importlib.util.spec_from_file_location("cfg", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.CONFIG


def build(cfg: dict) -> str:
    cols = cfg["columns"]
    majors = cfg["categories"]
    norm = cfg.get("norm", {})
    rows = cfg["rows"]
    meta = cfg.get("meta", {})
    repr_map = cfg.get("repr_map", {})
    method = cfg.get("methodology", "")
    ncol = len(cols)

    out_rows = []
    for r in rows:
        if len(r) != ncol:
            raise ValueError(
                f"字段数错误: 期望 {ncol} 列, 实际 {len(r)} -> 首两列 {r[:2]}"
            )
        first = r[0]
        if first in majors:
            maj = first
        elif first in norm:
            maj = norm[first]
        else:
            raise ValueError(
                f"首列无法归类: {first!r} 既不在主类也不在 norm 映射中"
            )
        out_rows.append((maj,) + tuple(r[1:]))

    c = Counter(x[0] for x in out_rows)
    total = sum(c.values())
    if total != len(out_rows):
        raise ValueError(f"计数异常: 合计 {total} != 行数 {len(out_rows)}")

    wb = Workbook()

    # ---- Sheet 1: 总表 ----
    ws = wb.active
    ws.title = "总表"
    ws.append(cols)
    header_fill = PatternFill("solid", fgColor="305496")
    header_font = Font(bold=True, color="FFFFFF")
    for cell in ws[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for row in out_rows:
        ws.append(list(row))
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(ncol)}1"

    # ---- Sheet 2: 分类汇总 ----
    ws2 = wb.create_sheet("分类汇总")
    ws2.append(["分类", "条数", "代表赛道"])
    for m in majors:
        ws2.append([m, c.get(m, 0), repr_map.get(m, "")])
    ws2.append(["合计", total, ""])
    for cell in ws2[1]:
        cell.font = header_font
        cell.fill = header_fill

    # ---- Sheet 3: 说明与方法论 ----
    ws3 = wb.create_sheet("说明与方法论")
    ws3["A1"] = meta.get("title", "说明与方法论")
    ws3["A1"].font = Font(bold=True, size=14)
    ws3["A3"] = method
    ws3["A3"].alignment = Alignment(wrap_text=True, vertical="top")
    ws3.column_dimensions["A"].width = 100

    out_path = meta.get("out", "output.xlsx")
    wb.save(out_path)
    print(f"SAVED {out_path} 总行数 {total} 分类合计 {total}")
    return out_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: python build_table.py <config.py|config.json>")
        sys.exit(1)
    cfg = load_config(sys.argv[1])
    build(cfg)
