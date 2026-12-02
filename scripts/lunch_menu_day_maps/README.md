Hand-maintained day->dish-name maps for `scripts/parse_lunch_menu.py`, one
per district+grade-band+**menu cycle**. Re-create the relevant file by
reading that cycle's calendar PDF (schoolnutritionandfitness.com) when the
district publishes a new one — a few minutes of work, same shape as
`scripts/parse_course_catalog.py`'s `DEPARTMENT_HEADINGS`.

**Not committed** (`.gitignore`'d) — everything durable from a given
cycle's day-map already lives in the parser's output
(`data/lunch_menus/<district_id>/<grade_band>/<cycle start YYYY_MM_DD>.json`),
including the day->dish structure itself. The one thing a day-map captures
that isn't reconstructable from that output — *why* a manual override was
needed — is written up below instead, so nothing is lost by not keeping
the day-map file itself around past the run that used it.

## Cycles, not months

Take `--start-date`/`--end-date` from the **nutrition PDF's own title
line**, e.g. `26-27 SY C2 MENU (AUG 31 - OCT 9) DUSD` or `C3 MENU (OCT 12
- NOV 20)`. The district publishes on multi-week cycles that straddle month
boundaries, and the calendar PDFs are filed per month, so a month is the
wrong unit: the first version of this feature keyed its data by month and
the tool went dark on Oct 1 2026 while the committed "September" file was
still the district's correct menu for eight more school days. The service
selects a file by "which cycle's date range covers today", so the range
inside the file is what matters — not the filename, and not the month on
the calendar PDF.

Record the two PDFs you used as `--menu-url` and `--nutrition-url`. They
go in the cycle JSON, not on the school record, so the SOURCE the chatbot
cites can never drift from the dishes it's quoting.

One calendar month can also contain more than one cycle (October 2026 is
C2 through the 9th, then C3), and a single cycle can be split across
several calendar PDFs when a short week falls inside it (HS October 2026
ships as `Oct 1-9`, `Oct 12-14`, `Oct 19-30` — the last two are the same
C3 pattern, interrupted by the Oct 15-16 no-school days). Put that kind of
mid-cycle gap in the day-map's `"notes"` rather than inventing a cycle
boundary for it.

## Cycle 4 2026 (Nov 30 - Dec 18), both bands

Every PDF is linked from the district's menus page,
https://www.schoolnutritionandfitness.com/index.php?sid=2203112030183753&page=menus
(the `menus/` and `nutriinfo/` folders themselves return 403). Calendars:
`6-8_Menu_Dec_2026.pdf`, `HS_Menu_Dec_2026.pdf` ("November 30 - December
18"). Nutrition: `6-8_Dec_Jan_2026_Nutrition.pdf.pdf` and
`9-12_Dec_Jan_2026_Nutrition.pdf.pdf` (the double extension is the
district's), titled `26-27 SY C4 MENU (NOV 30-JAN 29)`. `end_date` is
**Dec 18**, not Jan 29: as with Cycle 3, no calendar yet covers January,
and Dec 21 - Jan 4 is Winter Break. No no-school days fall inside the
range. Dec 18 is a TK-8 minimum day, but meals are still served.

Day-maps were drafted with `scripts/read_menu_calendar.py`, which assigns
blocks to weekday columns by position. HS Nov 2026 abbreviated its
headers to `Mon`..`Fri`.

**New PDF layout:** only the first page of each section repeats the
`Day | ... Menu Item` header row, and continuation pages start straight
on data. The parser used to skip any table without that header, which
silently dropped *every lunch dish*. It now treats a headerless
full-width table after a header as a continuation.

Overrides (an override is a complete replacement, as before):

- **6-8 "Chicken Sandwich"**: extracted EMPTY. Its real rows (Chicken
  Filet soy/wheat; Bun, Hamburger wheat/soy/sesame) sit under the Lunch
  header at the bottom of page 1 with no Day marker, so they glued onto
  breakfast's `Cereal, Variety` (which shows a spurious `sesame` but is
  never served from a lunch day-map). Real set: `sesame, soy, wheat`.
- **9-12 "Mushroom Swiss Pretzel Beef Burger with Potato Wedges"**:
  extracted as `egg` only. Its first rows (Pretzel Bun wheat; Beef Patty;
  Swiss Cheese milk) sit at the bottom of page 2 and glued onto *Grilled
  Cheese with Tomato Soup*, which already has `milk, soy, wheat`, so
  nothing is visibly wrong there. Real set: `egg, milk, wheat`.
- **9-12 "Ravioli with Alfredo pesto sauce and Broccoli"**: extracted as
  `milk` only. Its `Jumbo Cheese Raviloli` row (wheat/milk) is the last row
  of page 3 and glued onto *Chicken Wings with Hawaiian Roll*, again with no
  visible effect. Real set: `milk, wheat`.

**"Cheese Enchiladas" (9-12) genuinely lists only `milk`**: Pepper Jack
Cheese Enchiladas milk, Enchilada Sauce none, Mozzarella milk. Not an
extraction loss.

Name conflicts. Each carries both names, using the calendar's name plus
"(listed in the district nutrition document as ...)", with an override
equal to the nutrition PDF's set:

- 9-12 Monday *Spicy Buffalo Chicken Pizza* / *BBQ Chicken Pizza*: the
  same unresolved conflict as Cycle 3.
- 9-12 Tuesday *Veggie Quesadilla* / *Bean Cheese Quesadilla*: tortilla,
  mozzarella, black beans, fajita mix, so the same dish.
- 6-8 daily *Bosco Sticks with Marinara Sauce* / *Cheesy Dippers with
  Marinara Sauce*: the ingredient row itself says `Bosco Sticks`.

Wording-only differences use the nutrition PDF's name: *Teriyaki Chicken
Rice Bowl* → *Teriyaki Rice Bowl with Chicken*, *Cheesy Lasagna Roll-Ups* →
*Cheesy Lasagna Roll ups*, *Buffalo Bites with Potato Wedges* → *... with
Crispy Potatoes Wedges*, *Chicken Teriyaki Noodles* → *Teriyaki Chicken
Noodle*. The calendars' "Salad Bar" (6-8) has no nutrition entry, so it's
left out, as in earlier cycles.

## Cycle 3 2026 (Oct 12 - Nov 20), 6-8

From `_6-8_Oct_2026_Nutrition.pdf` (note the leading underscore in the
district's filename) and `6-8_Menu_Oct_2026.pdf`. That ONE calendar PDF
holds TWO patterns stacked vertically — Oct 1-9 (Cycle 2) above, Oct 12-30
(Cycle 3) below — so separate the bands by y coordinate before bucketing
dishes to weekday columns, or you will merge two cycles into one file. The
period labels on the page give the band boundaries.

Two overrides, both from one page break:

- **"Pulled Pork Sandwich with Potato Wedges"**: the worst case this
  parser hits. Its name wraps across a page break ("Pulled Pork Sandwich
  with Potato" / "Wedges"), AND its first rows carry no Day marker, so
  they were glued onto the preceding BREAKFAST segment — `Cereal,
  Variety` — which had already claimed the name slot. Net effect: the
  dish disappeared from the extraction entirely, and a leftover `Wedges`
  entry appeared in its place. Its real ingredients (Pulled Pork soy; Bun
  wheat/soy/sesame; BBQ Sauce none; Coleslaw dressing egg; Seasoned Wedge
  Potatoes none) union to `egg, sesame, soy, wheat`.
  Side effect worth knowing: `Cereal, Variety` picks up a spurious
  `sesame` from that bun. It's a breakfast item and isn't in any lunch
  day-map, so it never reaches a user — but don't copy that extracted set
  into one.
- **"Black Bean Cheeseburger with Potato Wedges"**: the extracted
  allergens are correct; the override exists only to fix the nutrition
  PDF's spelling, which reads "Black Bean **Cheeeseburger**". A typo is
  not worth showing a parent. (Cycle 2's `Fruit & Yogurt Partfait` still
  carries its own typo verbatim — fix that whenever that cycle is next
  regenerated.)

**"Soft Taco Bar" has a genuinely EMPTY allergen set.** That is normally
the tell for an extraction loss, so it was checked against the raw page
text: the PDF really does list only Corn Tortillas, Pulled chicken and a
food tray for it, none carrying a listed allergen. Left empty, rendering
as "allergens: none listed" — which is the honest statement, and the
agent prompt already forbids turning that into "safe". The calendar calls
this dish *Chicken Taco Bar*; the nutrition table's *Soft Taco Bar* name
is used, and its pulled-chicken ingredient confirms they're the same
dish.

The Oct 15-16 no-school note is corroborated by
`data/calendars/dusd/2026_27.json`, which marks both days "No School"
district-wide — not inferred from the HS menu PDF, which is the only one
of the two calendars that mentions it.

## Cycle 3 2026 (Oct 12 - Nov 20), 6-8

From `9-12_Oct_2026_Nutrition.pdf` (title line `26-27 SY C3 MENU (OCT 12 -
NOV 20) DUSD`) and the `HS_Menu_Oct_19-30,_2026.pdf` calendar. **6-8 has
no C3 file yet** — Wells still serves Cycle 2 only, and its data stops
after Oct 9.

The weekday pattern is corroborated twice over: this nutrition PDF has its
own `Day` column, and it agrees with the calendar's columns on every day.
Read the calendar's columns **positionally** (bucket each dish block's x
centre to the nearest weekday header centre) — reading pymupdf's text
order instead puts Wednesday and Thursday the wrong way round, which is
exactly the mistake that produced a phantom "the two documents disagree"
during this cycle's prep.

`end_date` is **Oct 30**, not the `NOV 20` on the nutrition PDF's title
line. The nutrition PDF covers allergens for the whole C3 cycle, but every
CALENDAR published for October stops at Oct 30 (`6-8_Menu_Oct_2026`:
"October 12 - October 30"; HS: "October 12 - October 14" and "October 19 -
October 30"), and the calendar is the only document that says which dish
falls on which day. Nothing here evidences November's weekday pattern, so
the file doesn't claim it: from Nov 2 the service flags the period as ended
and points at the menu link, which is the correct behaviour for data we
don't have. Extend `end_date` only once a November calendar has actually
been read.

This was initially committed as `NOV 20` on the reasoning that the
nutrition PDF's `Day` column corroborates October's calendar, so the
pattern was the cycle's rather than the month's. That inferred three weeks
of menu from a document that doesn't assign dates — the agreement shows
October is internally consistent, not that November repeats it.

Three overrides, all verified by hand against the PDF's ingredient rows:

- **"Spicy Buffalo Chicken Pizza"**: the two documents genuinely disagree
  on the NAME. The calendar advertises *Spicy Buffalo Chicken Pizza*; the
  nutrition table calls the same Monday slot *BBQ Chicken Pizza* and lists
  `BBQ Sauce` among its ingredients. Allergens are identical either way
  (`Cheese Pizza Slice WG` wheat/soy/milk; chicken strips, sauce and green
  onions add none), so the dish name carries both spellings and the
  override supplies that set. **Worth asking the district which is
  actually served** — this is the one unresolved conflict in the file.
- **"Cheese Baked Pasta"**: extracted with a spurious `soy`. Its segment
  swallowed the trailing `Brown Rice` and `Pulled Pork` rows of the next
  dish at a page break. Its real ingredients (Cellentani wheat; Alfredo
  milk; Cheddar milk; Texas Toast Garlic Bread milk/wheat) union to
  `milk, wheat`.
- **"Pork Carnitas Burrito Bowl"**: the other half of that same page
  break — extracted EMPTY, because the `Brown Rice`/`Pulled Pork` rows
  that belong to it landed in the preceding segment. `Pulled Pork` carries
  `soy`; everything else (corn, black beans, red onion, vinegar, sugar,
  limes) is clean, so its real set is `soy`.

An empty allergen set is the tell for this failure, and nothing in the
committed file has one. Note that an override is a COMPLETE replacement,
so correcting the bleed means fixing both dishes, not just the empty one.

## Cycle 3 2026, extended to Nov 20 (both bands)

Both C3 files were first committed ending Oct 30 (see above), so from Nov 2
the tool had no menu. The district then published `6-8_Menu_Nov_2026.pdf`
and `HS_Menu_Nov_2026.pdf` ("November 2 - November 27"), whose weekday
columns repeat October's C3 pattern dish for dish, so `end_date` is now
**Nov 20**, the C3 end on the nutrition PDFs' title line. Nov 23-27 is
Thanksgiving Break in `data/calendars/dusd/2026_27.json`; the next cycle is
expected after it.

The nutrition PDFs were also renamed, and the October URLs now 404:
`6-8_Oct_Nov_2026_Nutrition.pdf` and `9-12_Oct_Nov_2026_Nutrition.pdf`
(no leading underscore any more). Both still title `C3 MENU (OCT 12 - NOV
20)`. Re-extracting them reproduces the committed allergen sets exactly,
except for the dishes the overrides above already correct. Those
differences are the same page-break artifacts as before, so every override
still applies.

The Oct 15-16 no-school note was replaced with Nov 11 (Veterans Day,
Wednesday), the only no-school day left in the extended range.

One new name conflict, 6-8: the November calendar's Tuesday entree is
*Chicken Quesadilla with Salsa Cup*, but the nutrition PDF still lists
*Cheese Quesadilla with Salsa Cup* (Tortilla wheat/soy; Mozzarella milk;
Salsa Cup none; **no chicken component**). The dish name carries both
spellings, as with DHS's Buffalo/BBQ pizza, and keeps the PDF's
`milk, soy, wheat`. **Worth asking the district.** If chicken really is
served, its allergens aren't documented anywhere. The DHS calendar renames
(*Cheese Baked Ziti* / *Bosco Sticks* vs. the nutrition PDF's *Cheese Baked
Pasta* / *Bosco Bistro Basket*) were left on the nutrition names, since
they are the same slots with the same components.

## Cycle 2 2026 (Aug 31 - Oct 9) manual overrides

Both files' `"overrides"` keys correct the same underlying issue: at a page
break in the source nutrition PDF, pymupdf's table extraction occasionally
drops both the "Day" marker and the dish name from a dish's first
ingredient row, with nothing left to signal where a new dish starts. See
`_extract_dish_allergens`'s docstring in `parse_lunch_menu.py` for the full
mechanism — most instances of this ARE auto-recovered (the parser looks
ahead within the row-run for a later row that does carry the name), but two
cases in this cycle's source PDFs had no recoverable name anywhere in their
segment:

- **6-8 (Wells), "Tortellini Pasta with Beef Bolognese"**: extracted with
  an empty allergen set. Verified by hand against
  `6-8_Sept_2026_Nutrition.pdf.pdf` page 2 — its ingredients (WG Cheese
  Tortellini: wheat/milk/egg; Beef Crumble: soy; Spaghetti Sauce: none;
  Shredded Mozzarella: milk) union to `egg, milk, soy, wheat`.
- **9-12 (DHS), "Teriyaki Rice Bowl with Chicken"**: extracted with an
  empty allergen set, and its real ingredients (Brown Rice: none; Teriyaki
  Sauce: soy; Fajita Chicken Strips: none) had instead bled into the
  preceding dish, **"Cheesy Breaded Ravioli with Marinara Sauce"** (shows
  up there as a spurious `soy`). Verified by hand against
  `9-12_Sept_2026_Nutrition.pdf` (DHS HS Nutrition PDF) pages 2-3 — Ravioli's
  real ingredients (Cheesy Breaded Ravioli: wheat/milk; Mozzarella Cheese:
  milk; Marinara Cup: none) union to `milk, wheat` only, and Teriyaki Rice
  Bowl's real set is `soy`.

Re-verify both overrides (or discover new ones) whenever these day-maps are
regenerated for a new month — the underlying PDFs change every month, so
this isn't a one-time fix.
