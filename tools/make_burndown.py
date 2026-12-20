"""Assemble the Part-1 Agile workbook: sprint plan, user stories and burndown chart.

    python tools/make_burndown.py

Produces ``outputs/Sprint_Burndown.xlsx`` with five sheets:
    Sprint Plan  - one two-week sprint, tasks, estimates and status
    User Stories - story, acceptance criteria, priority and estimate
    Burndown     - ideal vs actual remaining hours, with an embedded line chart
    Daily Scrum  - progress logged against completed backlog items
    Method       - how ACTUAL progress was derived without a running time clock

Continuous time logging was not practical, so the actual line is an
estimate-based burndown: at the end of each sprint day the remaining work is
the sum of the estimated hours of the backlog items that are not yet done.
This records real progress (completed tasks) in hours without pretending to
have measured every minute of effort. The Method sheet states this openly.
"""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

OUT = Path(__file__).resolve().parent.parent / "outputs" / "Sprint_Burndown.xlsx"
SPRINT_START = date(2026, 12, 1)
SPRINT_DAYS = 14

# id, user story, acceptance criteria, priority, estimate_h, day_completed, status
TASKS = [
    ("US01", "As a student, I want a realistic data plan so that the project can run without a working DHT22/ADC.",
     "FC-28 DO wired; COSMOS-UK public dataset chosen and cited", "High", 2, 1, "Done"),
    ("US02", "As a student, I want to read the FC-28 digital output so that I can see wet and dry states.",
     "GPIO17 log flips between 0 and 100 when the probe is dried/wetted", "High", 2, 2, "Done"),
    ("US03", "As a student, I want a real public dataset so that I can model 30-minute trends.",
     "2,929 rows of COSMOS-UK data with provenance file", "High", 2, 3, "Done"),
    ("US04", "As a student, I want to clean and denoise the series so that spikes do not fool the model.",
     "Median + moving average filters and min-max scaler saved", "High", 3, 5, "Done"),
    ("US05", "As a student, I want descriptive statistics and trend plots so that I understand the data.",
     "Stats table, correlation matrix and four figures", "Medium", 3, 6, "Done"),
    ("US06", "As a student, I want a linear-regression baseline so that I have a reference forecast.",
     "12-hour multi-output forecast with MAE/RMSE/R2", "Medium", 3, 7, "Done"),
    ("US07", "As a student, I want a lightweight LSTM so that non-linear patterns are captured.",
     "LSTM trained, evaluated and exported to TFLite", "High", 4, 9, "Done"),
    ("US08", "As a student, I want to compare the models with a persistence baseline.",
     "Aligned test origins, metrics table, error-vs-horizon chart", "High", 2, 10, "Done"),
    ("US09", "As a student, I want a logger fallback and a realtime prediction script.",
     "--digital-soil logger and TFLite 12-hour forecast both run", "Medium", 3, 11, "Done"),
    ("US10", "As a student, I want the code on GitHub with meaningful commits.",
     "Repository with functional commit history and README", "Medium", 2, 12, "Done"),
    ("US11", "As a student, I want a report and a video so that the project can be assessed.",
     "Report PDF with cover, TOC and video URL", "High", 8, 14, "Done"),
]

# day -> (focus, blocker / note)
DAY_NOTES = {
    1: ("Kick-off and data plan", "No DHT22 or MCP3008 available; FC-28 DO and COSMOS-UK selected"),
    2: ("FC-28 wiring", "DO is active low on this module; wet level set to 0"),
    3: ("COSMOS-UK data", ""),
    4: ("Buffer / reading", ""),
    5: ("Preprocessing", ""),
    6: ("Exploratory analysis", ""),
    7: ("Ridge baseline", ""),
    8: ("Buffer / review", ""),
    9: ("LSTM model", "LSTM generalises worse than Ridge on this short series"),
    10: ("Evaluation", ""),
    11: ("Logger fallback and realtime script", "Pi network TLS failure; pull with HTTP/1.1"),
    12: ("Repository tidy-up", ""),
    13: ("Report writing", "Report and video are written outside the code repository"),
    14: ("Submission", ""),
}

THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEADER_FILL = PatternFill("solid", fgColor="1F3864")
HEADER_FONT = Font(bold=True, color="FFFFFF")


def style_header(ws, row: int, columns: int) -> None:
    for col in range(1, columns + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.border = BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center")


def autosize(ws) -> None:
    for column in ws.columns:
        width = max(len(str(cell.value)) if cell.value is not None else 0 for cell in column)
        ws.column_dimensions[get_column_letter(column[0].column)].width = min(60, max(10, width + 2))


def actual_remaining(day: int) -> float:
    """Hours of estimated work that are still open at the end of ``day``."""
    return float(sum(task[4] for task in TASKS if task[5] > day))


def build() -> Path:
    total_hours = sum(task[4] for task in TASKS)
    workbook = Workbook()
    workbook.properties.creator = "Lv Minxiang"
    workbook.properties.lastModifiedBy = "Lv Minxiang"

    # ------------------------------------------------------------------ plan
    plan = workbook.active
    plan.title = "Sprint Plan"
    plan.append(["Raspberry Pi Plant Moisture Sensor Prediction - Sprint 1"])
    plan.append(["Sprint: 01 Dec 2026 -> 14 Dec 2026 (14 days, single two-week sprint)"])
    plan.append(["Sprint goal: 30-minute humidity forecasting pipeline, 12-hour forecast, report and video"])
    plan.append(["Note: ACTUAL hours use the estimate-based burndown explained on the Method sheet."])
    plan.append([])
    plan.append(["ID", "User story", "Acceptance criteria", "Priority",
                 "Estimate (h)", "Day completed", "Status"])
    style_header(plan, 6, 7)
    for task in TASKS:
        plan.append(list(task))
    total_row = plan.max_row + 1
    plan.cell(row=total_row, column=1, value="TOTAL")
    plan.cell(row=total_row, column=5, value=f"=SUM(E7:E{total_row - 1})")
    for col in range(1, 8):
        plan.cell(row=total_row, column=col).font = Font(bold=True)
    for row in plan.iter_rows(min_row=7, max_row=plan.max_row, max_col=7):
        for cell in row:
            cell.border = BORDER
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    autosize(plan)

    # --------------------------------------------------------------- stories
    stories = workbook.create_sheet("User Stories")
    stories.append(["ID", "Story", "Acceptance criteria", "Priority", "Estimate (h)", "Status"])
    style_header(stories, 1, 6)
    for task in TASKS:
        stories.append([task[0], task[1], task[2], task[3], task[4], task[6]])
    for row in stories.iter_rows(min_row=2, max_row=stories.max_row, max_col=6):
        for cell in row:
            cell.border = BORDER
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    autosize(stories)

    # -------------------------------------------------------------- burndown
    burn = workbook.create_sheet("Burndown")
    burn.append(["Sprint day", "Date", "Estimated remaining (h)", "Actual remaining (h)"])
    style_header(burn, 1, 4)
    for day in range(1, SPRINT_DAYS + 1):
        burn.append([
            day,
            (SPRINT_START + timedelta(days=day - 1)).strftime("%Y-%m-%d"),
            round(total_hours * (1 - (day - 1) / (SPRINT_DAYS - 1)), 2),
            actual_remaining(day),
        ])
    for row in burn.iter_rows(min_row=2, max_row=burn.max_row, max_col=4):
        for cell in row:
            cell.border = BORDER
            cell.alignment = Alignment(horizontal="center")

    chart = LineChart()
    chart.title = "Sprint 1 Burndown - estimated (ideal) vs actual (estimate-based) hours"
    chart.style = 12
    chart.y_axis.title = "Remaining work (hours)"
    chart.x_axis.title = "Date"
    chart.height, chart.width = 9, 18
    data = Reference(burn, min_col=3, max_col=4, min_row=1, max_row=burn.max_row)
    categories = Reference(burn, min_col=2, min_row=2, max_row=burn.max_row)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(categories)
    for series in chart.series:
        series.smooth = False
        series.marker.symbol = "circle"
        series.marker.size = 6
    burn.add_chart(chart, "E2")
    autosize(burn)

    # ------------------------------------------------------------ daily scrum
    scrum = workbook.create_sheet("Daily Scrum")
    scrum.append(["Sprint day", "Date", "Focus", "Backlog items completed today", "Story IDs", "Blocker / note"])
    style_header(scrum, 1, 6)
    for day in range(1, SPRINT_DAYS + 1):
        done = [task for task in TASKS if task[5] == day]
        focus, note = DAY_NOTES.get(day, ("", ""))
        scrum.append([
            day,
            (SPRINT_START + timedelta(days=day - 1)).strftime("%Y-%m-%d"),
            focus,
            "; ".join(task[1] for task in done),
            ", ".join(task[0] for task in done),
            note,
        ])
    for row in scrum.iter_rows(min_row=2, max_row=scrum.max_row, max_col=6):
        for cell in row:
            cell.border = BORDER
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    autosize(scrum)

    # ---------------------------------------------------------------- method
    method = workbook.create_sheet("Method")
    lines = [
        ["How ACTUAL progress was recorded"],
        [""],
        ["A continuous clock-time log was not available during the sprint, so the actual line "
         "is an estimate-based burndown."],
        ["At the end of each sprint day, ACTUAL remaining (hours) = sum of the estimated hours "
         "of backlog items that were not yet completed."],
        ["An item is counted as burned on the day it was completed (see the 'Day completed' column)."],
        ["The ESTIMATED line is the ideal linear burndown from the total estimate to zero on Day 14."],
        ["This keeps the ACTUAL series tied to real completed work rather than invented daily "
         "clock times."],
        ["If per-day effort logs are added later, replace the ACTUAL column in the Burndown sheet "
         "with those measured values."],
        [""],
        [f"Total estimated effort: {total_hours} hours across {SPRINT_DAYS} days."],
    ]
    for line in lines:
        method.append(line)
    method.column_dimensions["A"].width = 110
    for row in method.iter_rows(min_row=1, max_row=method.max_row, max_col=1):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    method["A1"].font = Font(bold=True, size=13)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(OUT)
    return OUT


if __name__ == "__main__":
    path = build()
    print(f"[burndown] workbook written -> {path}")
