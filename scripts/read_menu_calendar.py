"""Reads a DUSD monthly menu CALENDAR PDF (the graphic one, e.g.
HS_Menu_Dec_2026.pdf) into a draft day-map for scripts/parse_lunch_menu.py.

The calendar isn't a table, and pymupdf's text order does not follow its
columns — read naively it puts Wednesday and Thursday the wrong way round
(see scripts/lunch_menu_day_maps/README.md, Cycle 3). So this buckets each
lunch text block to the weekday header whose x centre is nearest, then
splits each column on its "or" line into the day's two entrees.

The output is a DRAFT, printed for a human to check against the PDF:
calendar names are line-wrapped display text ("Chicken Nuggets with WG
cookie"), and the day-map needs the nutrition PDF's names ("Chicken
Nuggets and WG Cookie") — parse_lunch_menu.py resolves dishes by exact
name. --nutrition-pdf prints that PDF's dish names alongside to match
against.

Usage:
    python -m scripts.read_menu_calendar path/to/HS_Menu_Dec_2026.pdf \
        [--nutrition-pdf path/to/9-12_..._Nutrition.pdf]
"""
import argparse
import json
import re
from pathlib import Path

import pymupdf

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
# Header spellings seen so far: full names, the district's own "Thusday",
# and the HS Nov 2026 calendar's "Mon".."Fri".
_HEADER_ALIASES = {
    "thusday": "Thursday",
    "mon": "Monday", "tue": "Tuesday", "wed": "Wednesday", "thu": "Thursday", "fri": "Friday",
}
# The right-hand breakfast panel and the page furniture around the grid.
_BREAKFAST_PANEL_X = 600
_DAILY_LABELS = ("daily options", "always available")


def _weekday_centres(page) -> dict:
    centres = {}
    for x0, y0, x1, y1, word, *_ in page.get_text("words"):
        name = _HEADER_ALIASES.get(word.lower(), word.capitalize())
        if name in WEEKDAYS and x1 < _BREAKFAST_PANEL_X and name not in centres:
            centres[name] = ((x0 + x1) / 2, y1)
    missing = [d for d in WEEKDAYS if d not in centres]
    if missing:
        raise SystemExit(f"weekday headers not found on the calendar: {missing}")
    return centres


def read_calendar(pdf_path: Path) -> dict:
    page = pymupdf.open(pdf_path)[0]
    centres = _weekday_centres(page)
    header_bottom = max(y for _, y in centres.values())

    # Keep each block's line breaks for now: a daily-options block can hold
    # several dishes, one per line. Columns re-join them below.
    blocks = [
        (b[0], b[1], b[2], b[3], b[4].strip())
        for b in page.get_text("blocks")
        if b[4].strip()
    ]
    daily_label = next(
        (b for b in blocks if b[4].lower().startswith(_DAILY_LABELS)), None
    )

    period = next(
        (b[4] for b in blocks if re.fullmatch(r"[A-Z][a-z]+ \d+ - [A-Z][a-z]+ \d+", b[4])),
        None,
    )

    columns = {d: [] for d in WEEKDAYS}
    daily = []
    for x0, y0, x1, y1, text in blocks:
        if x1 > _BREAKFAST_PANEL_X or y0 <= header_bottom or text == period:
            continue
        # Footer notices: MEALS SUBJECT TO CHANGE..., EQUAL OPPORTUNITY...
        if text.isupper() or (daily_label and (x0, y0) == daily_label[:2]):
            continue
        cx = (x0 + x1) / 2
        if daily_label and y0 > daily_label[1] and abs(cx - (daily_label[0] + daily_label[2]) / 2) < 120:
            daily.extend(
                (y0, i, line.strip()) for i, line in enumerate(text.splitlines()) if line.strip()
            )
            continue
        day = min(WEEKDAYS, key=lambda d: abs(centres[d][0] - cx))
        columns[day].append((y0, text))

    days = {}
    for day, parts in columns.items():
        text = " ".join(" ".join(t.split()) for _, t in sorted(parts))
        days[day] = [" ".join(s.split()) for s in re.split(r"\bor\b", text) if s.strip()]
    return {
        "period": period,
        "days": days,
        "daily_options": [t for *_, t in sorted(daily)],
    }


def _nutrition_dish_names(pdf_path: Path) -> list:
    from scripts.parse_lunch_menu import _extract_dish_allergens
    return sorted(_extract_dish_allergens(pdf_path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("calendar_pdf", type=Path)
    parser.add_argument("--nutrition-pdf", type=Path)
    args = parser.parse_args()

    draft = read_calendar(args.calendar_pdf)
    print(json.dumps(draft, indent=2, ensure_ascii=False))
    if args.nutrition_pdf:
        print("\nNutrition PDF dish names (use these spellings in the day-map):")
        for name in _nutrition_dish_names(args.nutrition_pdf):
            print(f"  {name}")


if __name__ == "__main__":
    main()
