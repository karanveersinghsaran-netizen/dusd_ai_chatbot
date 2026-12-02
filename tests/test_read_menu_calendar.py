"""Unit tests for scripts/read_menu_calendar.py, against a synthetic calendar
PDF laid out like the district's: weekday headers across the top, each
day's two entrees in a column split by "or", a daily-options box under the
grid, a breakfast panel down the right edge, and upper-case footer notices.
"""
import pymupdf
import pytest

from scripts.read_menu_calendar import read_calendar

COLUMN_X = {"Monday": 40, "Tuesday": 150, "Wednesday": 260, "Thursday": 370, "Friday": 480}


def _calendar(tmp_path, headers, columns, order=None):
    doc = pymupdf.open()
    page = doc.new_page(width=792, height=612)
    page.insert_text((230, 170), "November 30 - December 18", fontsize=10)
    for day, label in headers.items():
        page.insert_text((COLUMN_X[day], 210), label, fontsize=10)
    # Insert columns in a caller-chosen order: the real PDFs' text order
    # doesn't follow the columns, and the reader must not depend on it.
    for day in order or columns:
        y = 250
        for line in columns[day]:
            page.insert_text((COLUMN_X[day], y), line, fontsize=10)
            y += 40
    page.insert_text((260, 420), "Daily Options", fontsize=10)
    page.insert_text((230, 445), "Spicy Chicken Sandwich", fontsize=10)
    page.insert_text((230, 470), "Salad Bar", fontsize=10)
    page.insert_text((650, 250), "WAFFLE", fontsize=10)
    page.insert_text((640, 270), "Monday", fontsize=10)
    page.insert_text((40, 540), "MEALS SUBJECT TO CHANGE WITHOUT NOTICE.", fontsize=10)
    path = tmp_path / "calendar.pdf"
    doc.save(path)
    return path


COLUMNS = {
    "Monday": ["Pizza", "or", "Cheese Pizza"],
    "Tuesday": ["Rice Bowl", "or", "Dumpling Bowl"],
    "Wednesday": ["Nuggets", "or", "Vegan Nuggets"],
    "Thursday": ["Chicken Wings", "or", "Lasagna"],
    "Friday": ["Burger", "or", "Veggie Burger"],
}
FULL = {d: d for d in COLUMN_X}


def test_reads_each_column_into_its_weekday(tmp_path):
    result = read_calendar(_calendar(tmp_path, FULL, COLUMNS))
    assert result["period"] == "November 30 - December 18"
    assert result["days"] == {
        "Monday": ["Pizza", "Cheese Pizza"],
        "Tuesday": ["Rice Bowl", "Dumpling Bowl"],
        "Wednesday": ["Nuggets", "Vegan Nuggets"],
        "Thursday": ["Chicken Wings", "Lasagna"],
        "Friday": ["Burger", "Veggie Burger"],
    }


def test_column_position_wins_over_text_order(tmp_path):
    """The Cycle 3 bug: reading text order swapped Wednesday and Thursday."""
    order = ["Thursday", "Wednesday", "Friday", "Monday", "Tuesday"]
    result = read_calendar(_calendar(tmp_path, FULL, COLUMNS, order=order))
    assert result["days"]["Wednesday"] == ["Nuggets", "Vegan Nuggets"]
    assert result["days"]["Thursday"] == ["Chicken Wings", "Lasagna"]


def test_daily_options_exclude_breakfast_and_footer(tmp_path):
    result = read_calendar(_calendar(tmp_path, FULL, COLUMNS))
    assert result["daily_options"] == ["Spicy Chicken Sandwich", "Salad Bar"]
    flat = [d for dishes in result["days"].values() for d in dishes]
    assert "WAFFLE" not in flat and "Daily Options" not in " ".join(flat)


@pytest.mark.parametrize("headers", [
    {"Monday": "Monday", "Tuesday": "Tuesday", "Wednesday": "Wednesday",
     "Thursday": "Thusday", "Friday": "Friday"},
    {"Monday": "Mon", "Tuesday": "Tue", "Wednesday": "Wed", "Thursday": "Thu", "Friday": "Fri"},
])
def test_accepts_the_districts_header_spellings(tmp_path, headers):
    result = read_calendar(_calendar(tmp_path, headers, COLUMNS))
    assert result["days"]["Thursday"] == ["Chicken Wings", "Lasagna"]


def test_missing_weekday_header_is_an_error(tmp_path):
    headers = {d: d for d in COLUMN_X if d != "Friday"}
    with pytest.raises(SystemExit, match="Friday"):
        read_calendar(_calendar(tmp_path, headers, COLUMNS))
