"""Build the video presentation (16:9) for ProjectSem3_2025.

    python presentation/build_slides.py

Output: presentation/ProjectSem3_2025_presentation_final_v2.pptx
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
HW = FIG / "hardware"


def _commit_count() -> int:
    try:
        out = subprocess.run(
            ["git", "-C", str(ROOT), "rev-list", "--count", "HEAD"],
            capture_output=True, text=True, check=True,
        )
        return int(out.stdout.strip())
    except Exception:
        return 0
OUT = ROOT / "presentation" / "ProjectSem3_2025_presentation_final_v2.pptx"
OUT.parent.mkdir(parents=True, exist_ok=True)

INK = RGBColor(0x1F, 0x1F, 0x1F)
MUTED = RGBColor(0x55, 0x55, 0x55)
LAV = RGBColor(0xE7, 0xD8, 0xF7)
BLUE = RGBColor(0xC9, 0xDD, 0xF3)
GREEN = RGBColor(0xCB, 0xE7, 0xD5)
PURPLE = RGBColor(0xD8, 0xC6, 0xEF)
YELLOW = RGBColor(0xF6, 0xD8, 0xA4)
SALMON = RGBColor(0xF3, 0xB4, 0xA5)
CARD = RGBColor(0xF5, 0xF2, 0xEC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
EDGE = RGBColor(0x2B, 0x2B, 0x2B)
N = 15

SCRIPTS = [
    # 1 title
    "Good afternoon, I am Lv Minxiang. This walkthrough covers ProjectSem3_2025, a Raspberry Pi "
    "plant-monitoring build that forecasts 30-minute humidity values up to twelve hours ahead. The "
    "demonstration moves through the two-week Agile sprint, the physical hardware, and the end-to-end "
    "data and learning workflow.",
    # 2 overview
    "The core problem is simple: watering a plant at the right moment is easy to miss. Three goals "
    "guided the work. First, assemble and check a low-cost Raspberry Pi sensing setup. Second, build a "
    "clean 30-minute dataset. Third, compare a straightforward linear baseline with a compact LSTM over "
    "a twelve-hour forecast. The submitted outputs are the GitHub source, fifteen figures, the Sprint "
    "workbook, this report and the video.",
    # 3 agile
    "On the Agile side, one two-week Scrum sprint ran from 1 to 14 December 2026. Eleven user stories "
    "were written, covering sensor research through to report and video, totalling an estimated "
    "thirty-four hours. The burndown chart contrasts the ideal line with actual progress. Since not "
    "every hour could be clocked, the actual remaining load is the estimated effort of stories still "
    "open; this method is explained in the workbook. Git, GitHub and Excel hold the version history and "
    "Sprint plan.",
    # 4 hardware
    "The build uses a Raspberry Pi 5 together with an FC-28 comparator board for soil moisture. The "
    "board exposes a digital line, DO. VCC goes to 3.3 volts on pin 1, GND to pin 6, and DO to GPIO17 "
    "on pin 11. This board is active-low, so wet reads zero and dry reads one; the logger turns those "
    "into one hundred and zero percent. The analog line AO is left unused because no ADC is present. The "
    "same logger also supports a DHT22 and an MCP3008, but this demo follows the digital route.",
    # 5 setup photos
    "The next four pictures document the finished build: the Raspberry Pi 5 and FC-28 board, the probe "
    "in the potted plant, the wiring close-up, and the terminal readout.",
    # 6 dry and wet states
    "The dry and wet states are shown separately here. When the probe is dry, the logger prints 0.0; "
    "when wet, the same command prints 100.0. The single GPIO17 input therefore flips between the two "
    "levels, which confirms both the threshold and the wiring.",
    # 7 data
    "The modelling dataset is the public COSMOS-UK collection. I took the Alice Holt site, ALIC1, at its "
    "native 30-minute spacing, between 1 May and 1 July 2025, giving two thousand nine hundred and "
    "twenty-nine rows. The dataset supplies air temperature, relative humidity and soil volumetric water "
    "content, which line up with the three pipeline columns. It is open under the Open Government "
    "Licence and cited after Cooper et al., 2021. It was chosen because the Pi loses power overnight, so "
    "continuous local recording was not feasible.",
    # 8 flow
    "This diagram traces the whole system. The green route at the top is the hardware check, used only "
    "as evidence. The blue route is the modelling workflow: fetch COSMOS-UK data, preprocess it, split "
    "by time, train Ridge and LSTM, score both against persistence, and export the LSTM as a TFLite model.",
    # 9 preprocessing
    "Preprocessing breaks into three parts. The series is first placed on a 30-minute grid, and short "
    "gaps are filled by time interpolation. A three-point median filter then removes single-sample "
    "spikes, and a five-point moving average smooths the remaining noise. Each channel is finally "
    "min-max scaled to zero to one, and the saved bounds let the same transform be reused. The raw line, "
    "with its large spike, and the cleaned line appear side by side.",
    # 10 eda
    "The exploratory analysis highlights the main patterns. Mean temperature is around fifteen degrees, "
    "humidity around seventy-six percent, and soil moisture around twenty-six percent. Temperature and "
    "humidity move oppositely, near minus zero point five. The records show a clear daily cycle "
    "alongside several sharp weather shifts, which are the patterns the forecasters need to follow.",
    # 11 models
    "Two models are compared. The Ridge baseline draws on twenty-two features: lags from thirty minutes "
    "to twenty-four hours, rolling means and standard deviations, time-of-day sine and cosine terms, "
    "and cross-channel lags; it outputs all 24 future steps directly. The LSTM reads the last 48 "
    "samples, or 24 hours, of the three channels and produces 24 steps. It has 32 units, a dense layer, "
    "dropout and early stopping, with only six thousand four hundred and fifty-six parameters. Both "
    "share the same chronological 80/20 split and target humidity.",
    # 12 results
    "On the last twenty percent held out, Ridge reaches MAE 7.66, RMSE 10.47 and R-squared 0.675; the "
    "LSTM reaches MAE 10.50, RMSE 13.24 and R-squared 0.481. The persistence reference is weaker "
    "still, at R-squared minus 0.533. Both learned models clear persistence, but Ridge is noticeably "
    "stronger. Humidity twelve hours out is governed mostly by the current level and the daily cycle, "
    "which the lag features capture directly.",
    # 13 error
    "The error review shows both models drifting further from the truth as the horizon lengthens. "
    "Across the 572 test origins and 13,728 predictions, Ridge follows the daily rise and fall more "
    "closely, while the LSTM misses some peaks. The LSTM dropped to a low training loss but generalised "
    "less well, pointing to overfitting on this short, weather-driven series.",
    # 14 challenges
    "Five limitations stand out. The hardware demo reports only wet or dry, since there is no DHT22 or "
    "MCP3008. The Pi cannot stay running overnight, so the public dataset is used. COSMOS-UK is a field "
    "site rather than my own plant. The LSTM overfits the two-month series, and the burndown relies on "
    "estimate-based progress because time was not tracked. Future work adds the missing sensors, "
    "gathers multi-season data, regularises the LSTM, and records real effort.",
    # 15 conclusion
    "To wrap up, I assembled a working Raspberry Pi and FC-28 setup, prepared a clean 30-minute public "
    "dataset, and compared two forecasters. Ridge led with R-squared 0.675, though both models beat "
    "persistence. The code, data, models, figures and Sprint workbook live on GitHub, and the link "
    "appears on this slide. Thank you for watching.",
]


def rgb(hex_string: str) -> RGBColor:
    value = hex_string.lstrip("#")
    return RGBColor(int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


# Use explicit colours in addition to the named palette above
GREEN_SOFT = rgb("#E8F5E9")
BLUE_SOFT = rgb("#E3F2FD")


def add_slide(presentation: Presentation, title: str | None = None) -> object:
    slide = presentation.slides.add_slide(presentation.slide_layouts[6])
    if title is None:
        return slide
    bar = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.35), Inches(0.28),
                                 Inches(12.63), Inches(0.72))
    bar.fill.solid()
    bar.fill.fore_color.rgb = LAV
    bar.line.color.rgb = EDGE
    bar.line.width = Pt(1.0)
    bar.shadow.inherit = False
    tf = bar.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.22)
    tf.margin_right = Inches(0.2)
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    run = p.add_run()
    run.text = title
    run.font.name = "Segoe UI"
    run.font.size = Pt(23)
    run.font.bold = True
    run.font.color.rgb = INK

    footer = slide.shapes.add_textbox(Inches(0.45), Inches(7.1), Inches(9.0), Inches(0.25))
    fp = footer.text_frame.paragraphs[0]
    fr = fp.add_run()
    fr.text = "ProjectSem3_2025  ·  Raspberry Pi + COSMOS-UK  ·  Lv Minxiang"
    fr.font.name = "Segoe UI"
    fr.font.size = Pt(9)
    fr.font.color.rgb = MUTED

    line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(0.45), Inches(7.06),
                                      Inches(12.9), Inches(7.06))
    line.line.color.rgb = RGBColor(0xC8, 0xC8, 0xC8)
    line.line.width = Pt(0.75)

    num = slide.shapes.add_textbox(Inches(11.9), Inches(7.1), Inches(1.0), Inches(0.25))
    npr = num.text_frame.paragraphs[0]
    npr.alignment = PP_ALIGN.RIGHT
    nr = npr.add_run()
    nr.text = f"{len(presentation.slides):02d} / {N}"
    nr.font.name = "Segoe UI"
    nr.font.size = Pt(9)
    nr.font.color.rgb = MUTED
    return slide


def add_bullets(slide, x, y, w, h, items, size=16, space_after=12, color=INK):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    for index, item in enumerate(items):
        p = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.05
        if isinstance(item, tuple):
            lead, rest = item
        else:
            lead, rest = "", item
        r0 = p.add_run()
        r0.text = "•  " if lead else ""
        r0.font.name = "Segoe UI"
        r0.font.size = Pt(size)
        r0.font.color.rgb = color
        if lead:
            r1 = p.add_run()
            r1.text = lead + " "
            r1.font.name = "Segoe UI"
            r1.font.size = Pt(size)
            r1.font.bold = True
            r1.font.color.rgb = color
        r2 = p.add_run()
        r2.text = rest
        r2.font.name = "Segoe UI"
        r2.font.size = Pt(size)
        r2.font.color.rgb = color


def add_image_fit(slide, path: Path, x, y, w, h):
    with Image.open(path) as image:
        iw, ih = image.size
    scale = min(w / iw, h / ih)
    nw, nh = iw * scale, ih * scale
    slide.shapes.add_picture(str(path), Inches(x + (w - nw) / 2), Inches(y + (h - nh) / 2),
                             Inches(nw), Inches(nh))


def add_caption(slide, x, y, w, text, size=10.5):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(0.35))
    p = box.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.name = "Segoe UI"
    r.font.size = Pt(size)
    r.font.color.rgb = MUTED
    r.font.italic = True


def add_card(slide, x, y, w, h, title, lines, fill, title_size=17, body_size=12.5):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = EDGE
    shape.line.width = Pt(0.9)
    shape.shadow.inherit = False
    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.16)
    tf.margin_right = Inches(0.14)
    tf.margin_top = Inches(0.10)
    tf.margin_bottom = Inches(0.08)
    tf.vertical_anchor = MSO_ANCHOR.TOP
    p = tf.paragraphs[0]
    p.space_after = Pt(6)
    r = p.add_run()
    r.text = title
    r.font.name = "Segoe UI"
    r.font.size = Pt(title_size)
    r.font.bold = True
    r.font.color.rgb = INK
    for line in lines:
        p = tf.add_paragraph()
        p.space_after = Pt(4)
        p.line_spacing = 1.0
        r = p.add_run()
        r.text = "•  " + line
        r.font.name = "Segoe UI"
        r.font.size = Pt(body_size)
        r.font.color.rgb = INK


def add_table(slide, x, y, w, h, data, widths, header_fill, font_size=12.5):
    shape = slide.shapes.add_table(len(data), len(data[0]), Inches(x), Inches(y), Inches(w), Inches(h))
    table = shape.table
    for index, width in enumerate(widths):
        table.columns[index].width = Inches(width)
    for row_index, row in enumerate(data):
        for col_index, value in enumerate(row):
            cell = table.cell(row_index, col_index)
            cell.text = str(value)
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            for paragraph in tf.paragraphs:
                paragraph.alignment = PP_ALIGN.LEFT if col_index == 0 else PP_ALIGN.CENTER
                for run in paragraph.runs:
                    run.font.name = "Segoe UI"
                    run.font.size = Pt(font_size)
                    run.font.bold = row_index == 0
                    run.font.color.rgb = INK
            cell.fill.solid()
            if row_index == 0:
                cell.fill.fore_color.rgb = header_fill
            else:
                cell.fill.fore_color.rgb = WHITE if row_index % 2 == 1 else CARD


def add_band(slide, x, y, w, h, text, fill, size=13.5):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = EDGE
    shape.line.width = Pt(0.9)
    shape.shadow.inherit = False
    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.18)
    tf.margin_right = Inches(0.18)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r = p.add_run()
    r.text = text
    r.font.name = "Segoe UI"
    r.font.size = Pt(size)
    r.font.color.rgb = INK


def title_slide(presentation: Presentation):
    slide = add_slide(presentation, None)
    hero = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.7), Inches(0.8),
                                  Inches(11.93), Inches(2.95))
    hero.fill.solid()
    hero.fill.fore_color.rgb = LAV
    hero.line.color.rgb = EDGE
    hero.line.width = Pt(1.2)
    hero.shadow.inherit = False

    title_box = slide.shapes.add_textbox(Inches(1.05), Inches(1.15), Inches(11.2), Inches(1.4))
    tf = title_box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "Raspberry Pi Plant Moisture\n& Humidity Forecasting"
    r.font.name = "Segoe UI"
    r.font.size = Pt(34)
    r.font.bold = True
    r.font.color.rgb = INK

    subtitle = slide.shapes.add_textbox(Inches(1.05), Inches(2.55), Inches(11.0), Inches(0.9))
    tf = subtitle.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "From a two-week Agile sprint to a 12-hour COSMOS-UK forecast"
    r.font.name = "Segoe UI"
    r.font.size = Pt(17)
    r.font.color.rgb = MUTED

    cards = [
        ("Agile", "One 2-week sprint\n1–14 December 2026", BLUE),
        ("Hardware", "Raspberry Pi 5\nFC-28 soil-moisture probe", GREEN),
        ("Modelling", "Ridge baseline\nLSTM + TFLite", YELLOW),
    ]
    for i, (head, body, colour) in enumerate(cards):
        x = 0.7 + i * 4.08
        shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(4.15),
                                       Inches(3.75), Inches(1.25))
        shape.fill.solid()
        shape.fill.fore_color.rgb = colour
        shape.line.color.rgb = EDGE
        shape.line.width = Pt(0.9)
        shape.shadow.inherit = False
        tf = shape.text_frame
        tf.margin_left = Inches(0.2)
        tf.margin_top = Inches(0.12)
        p = tf.paragraphs[0]
        r = p.add_run()
        r.text = head
        r.font.name = "Segoe UI"
        r.font.size = Pt(17)
        r.font.bold = True
        r.font.color.rgb = INK
        p = tf.add_paragraph()
        r = p.add_run()
        r.text = body
        r.font.name = "Segoe UI"
        r.font.size = Pt(12.5)
        r.font.color.rgb = INK

    info = slide.shapes.add_textbox(Inches(0.7), Inches(5.75), Inches(8.5), Inches(0.9))
    tf = info.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "Lv Minxiang  ·  202583890015  ·  20119460"
    r.font.name = "Segoe UI"
    r.font.size = Pt(15)
    r.font.color.rgb = INK
    p = tf.add_paragraph()
    r = p.add_run()
    r.text = "December 2026"
    r.font.name = "Segoe UI"
    r.font.size = Pt(12)
    r.font.color.rgb = MUTED

    link = slide.shapes.add_textbox(Inches(0.7), Inches(6.45), Inches(11.8), Inches(0.35))
    tf = link.text_frame
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "https://github.com/lvmingxiang/ProjectSem3_2025"
    r.font.name = "Segoe UI"
    r.font.size = Pt(11.5)
    r.font.color.rgb = MUTED
    r.hyperlink.address = "https://github.com/lvmingxiang/ProjectSem3_2025"
    return slide


def overview_slide(presentation: Presentation):
    slide = add_slide(presentation, "Project overview and objectives")
    add_bullets(slide, 0.55, 1.35, 5.95, 4.9, [
        ("Problem:", "watering tends to be irregular, and moisture or humidity trends are easy to overlook."),
        ("Goal:", "assemble a Raspberry Pi sensing setup and produce a 12-hour humidity forecast."),
        ("Data:", "COSMOS-UK 30-minute public records; the Raspberry Pi and FC-28 serve as hardware validation."),
        ("Deliverables:", "GitHub repository, 15 figures, Sprint workbook, report and demo video."),
    ], size=17, space_after=16)
    metrics = [
        ("2,929", "30-minute samples", GREEN_SOFT),
        ("30 min", "sampling resolution", BLUE_SOFT),
        ("12 h", "forecast horizon", YELLOW),
        ("3", "sensor channels", PURPLE),
    ]
    for index, (value, label, colour) in enumerate(metrics):
        x = 6.55 + (index % 2) * 3.05
        y = 1.4 + (index // 2) * 1.65
        shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y),
                                       Inches(2.85), Inches(1.35))
        shape.fill.solid()
        shape.fill.fore_color.rgb = colour
        shape.line.color.rgb = EDGE
        shape.line.width = Pt(0.9)
        shape.shadow.inherit = False
        tf = shape.text_frame
        tf.margin_left = Inches(0.15)
        tf.margin_top = Inches(0.12)
        p = tf.paragraphs[0]
        r = p.add_run()
        r.text = value
        r.font.name = "Segoe UI"
        r.font.size = Pt(28)
        r.font.bold = True
        r.font.color.rgb = INK
        p = tf.add_paragraph()
        r = p.add_run()
        r.text = label
        r.font.name = "Segoe UI"
        r.font.size = Pt(12)
        r.font.color.rgb = MUTED
    add_band(slide, 6.55, 4.95, 5.9, 0.62,
             "Hardware path = evidence only  ·  Modelling path = COSMOS-UK data", LAV, 12.5)
    return slide


def agile_slide(presentation: Presentation):
    slide = add_slide(presentation, "Agile process: one two-week Sprint")
    add_bullets(slide, 0.55, 1.35, 5.85, 4.3, [
        ("Sprint:", "1–14 Dec 2026, one two-week Scrum sprint."),
        ("Backlog:", "11 user stories (US01–US11), 34 estimated hours."),
        ("Progress:", "Daily Scrum log and burndown chart for estimated vs actual remaining hours."),
        ("Method:", "actual line = sum of estimates of unfinished items; no clock-time logging."),
        ("Tools:", "Excel workbook + Git / GitHub with functional commit history."),
    ], size=15.5, space_after=12)
    add_image_fit(slide, FIG / "14_burndown.png", 6.55, 1.4, 6.25, 3.45)
    add_band(slide, 6.55, 5.45, 6.25, 0.75,
             "Workbook sheets: Sprint Plan · User Stories · Burndown · Daily Scrum · Method", CARD, 11.5)
    return slide


def hardware_slide(presentation: Presentation):
    slide = add_slide(presentation, "Hardware: Raspberry Pi 5 + FC-28 soil sensor")
    add_bullets(slide, 0.55, 1.35, 5.65, 5.2, [
        ("Sensor:", "FC-28 comparator board; DO gives a digital wet/dry level."),
        ("Wiring:", "VCC → 3.3 V (Pin 1), GND → Pin 6, DO → GPIO17 (Pin 11)."),
        ("Logic:", "this module is active-low: wet = 0, dry = 1; logger maps to 100 / 0 %."),
        ("Unused:", "AO is analog and not connected (no ADC)."),
        ("Code:", "src/sensor_logger.py --digital-soil; gpiozero Button(17)."),
        ("Optional:", "full DHT22 + MCP3008 path exists in the same logger."),
    ], size=14.5, space_after=10)
    add_image_fit(slide, FIG / "13_wiring_diagram.png", 6.25, 1.35, 6.65, 4.05)
    add_caption(slide, 6.25, 5.4, 6.65, "Wiring schematic: three wires, DO only; AO left open")
    add_band(slide, 6.25, 5.85, 6.65, 0.65,
             "3.3 V logic  ·  common ground  ·  blue potentiometer sets the threshold", GREEN_SOFT, 11.5)
    return slide


def evidence_slide(presentation: Presentation):
    slide = add_slide(presentation, "Hardware setup: Raspberry Pi 5, probe and wiring")
    photos = [
        (HW / "01_raspberry_pi_setup.jpg", "Raspberry Pi 5 with the FC-28 board"),
        (HW / "02_probe_in_potted_plant.jpg", "Probe inserted in the potted plant"),
        (HW / "03_wiring_closeup.jpg", "Wiring close-up: VCC / GND / DO"),
        (HW / "04_terminal_dry_wet.jpg", "Terminal session: dry 0.0 and wet 100.0"),
    ]
    fills = [GREEN_SOFT, BLUE_SOFT, YELLOW, PURPLE]
    for index, (path, caption) in enumerate(photos):
        col, row = index % 2, index // 2
        x = 0.5 + col * 6.25
        y = 1.3 + row * 2.72
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y),
                                      Inches(6.05), Inches(2.52))
        card.fill.solid()
        card.fill.fore_color.rgb = fills[index]
        card.line.color.rgb = EDGE
        card.line.width = Pt(0.9)
        card.shadow.inherit = False
        add_image_fit(slide, path, x + 0.12, y + 0.10, 5.8, 1.95)
        add_caption(slide, x + 0.15, y + 2.08, 5.75, caption, 10.2)
    add_band(slide, 0.5, 6.55, 12.3, 0.38,
             "Loop verified: probe in soil → DO level → GPIO17 → sensor_logger.py --digital-soil", CARD, 11)
    return slide


def states_slide(presentation: Presentation):
    slide = add_slide(presentation, "Digital sensor states: dry 0.0 and wet 100.0")
    states = [
        (HW / "05_dry_state.jpg", "DRY state: probe dry  →  soil_moisture_pct 0.0", GREEN_SOFT),
        (HW / "06_wet_state.jpg", "WET state: probe wet  →  soil_moisture_pct 100.0", BLUE_SOFT),
    ]
    for index, (path, caption, colour) in enumerate(states):
        x = 0.5 + index * 6.25
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.3),
                                      Inches(6.05), Inches(4.6))
        card.fill.solid()
        card.fill.fore_color.rgb = colour
        card.line.color.rgb = EDGE
        card.line.width = Pt(0.9)
        card.shadow.inherit = False
        add_image_fit(slide, path, x + 0.43, 1.45, 5.19, 3.89)
        add_caption(slide, x + 0.2, 5.45, 5.65, caption, 10.8)
    add_band(slide, 0.5, 6.15, 12.3, 0.55,
             "The same probe and the same GPIO17 input: dry = 0.0  ·  wet = 100.0", LAV, 12)
    return slide


def data_slide(presentation: Presentation):
    slide = add_slide(presentation, "Data source: COSMOS-UK public dataset")
    cards = [
        ("Site", "Alice Holt", "ALIC1, UK", GREEN_SOFT),
        ("Period", "May – Jul 2025", "1 May to 1 Jul, UTC", BLUE_SOFT),
        ("Resolution", "30 minutes", "native COSMOS-UK", YELLOW),
        ("Samples", "2,929", "3 channels", PURPLE),
    ]
    for index, (head, value, sub, colour) in enumerate(cards):
        x = 0.5 + index * 3.18
        shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.3),
                                       Inches(2.95), Inches(1.25))
        shape.fill.solid()
        shape.fill.fore_color.rgb = colour
        shape.line.color.rgb = EDGE
        shape.line.width = Pt(0.9)
        shape.shadow.inherit = False
        tf = shape.text_frame
        tf.margin_left = Inches(0.15)
        tf.margin_top = Inches(0.08)
        p = tf.paragraphs[0]
        r = p.add_run()
        r.text = head
        r.font.name = "Segoe UI"
        r.font.size = Pt(11)
        r.font.color.rgb = MUTED
        p = tf.add_paragraph()
        r = p.add_run()
        r.text = value
        r.font.name = "Segoe UI"
        r.font.size = Pt(20)
        r.font.bold = True
        r.font.color.rgb = INK
        p = tf.add_paragraph()
        r = p.add_run()
        r.text = sub
        r.font.name = "Segoe UI"
        r.font.size = Pt(10.5)
        r.font.color.rgb = MUTED

    table_data = [
        ["COSMOS-UK parameter", "Pipeline column", "Unit"],
        ["ta", "temperature_c", "°C"],
        ["rh", "humidity_pct", "%"],
        ["tdt1_vwc", "soil_moisture_pct", "%"],
    ]
    add_table(slide, 0.5, 2.95, 6.25, 1.9, table_data, [2.35, 2.65, 1.25], BLUE, 12.5)
    add_bullets(slide, 7.05, 2.85, 5.75, 2.9, [
        ("Why public data?", "night-time power loss prevented continuous local collection; the assignment allows public datasets."),
        ("Why COSMOS-UK?", "native 30-minute resolution, three channels, open licence and citation."),
        ("Provenance:", "site, period, licence and citation saved in data/cosmos_provenance.json."),
    ], size=13.5, space_after=9)
    add_band(slide, 0.5, 5.35, 12.3, 0.45,
             "Open Government Licence v3.0  ·  Cooper et al. (2021), Earth Syst. Sci. Data 13, 1737–1757  ·  "
             "doi:10.5194/essd-13-1737-2021", CARD, 11)
    add_band(slide, 0.5, 5.95, 12.3, 0.55,
             "The modelling dataset is public; the Raspberry Pi hardware is validated separately as evidence.",
             SALMON, 12.5)
    return slide


def flow_slide(presentation: Presentation):
    slide = add_slide(presentation, "System data flow: hardware validation and modelling pipeline")
    add_image_fit(slide, FIG / "15_data_flow.png", 0.5, 1.25, 12.3, 5.55)
    add_caption(slide, 0.5, 6.72, 12.3, "Green = hardware evidence path; blue / purple = COSMOS-UK modelling path")
    return slide


def preprocessing_slide(presentation: Presentation):
    slide = add_slide(presentation, "Preprocessing: clean, denoise and normalise")
    add_bullets(slide, 0.55, 1.35, 5.85, 5.0, [
        ("Grid:", "30-minute reindex; short gaps filled by time interpolation."),
        ("Step 1:", "3-point median filter removes spikes."),
        ("Step 2:", "5-point moving average smooths sensor noise."),
        ("Scaling:", "min-max to [0, 1] per channel; bounds saved in scaler_params.json."),
        ("Prediction setup:", "target humidity_pct; inputs temperature_c, humidity_pct, soil_moisture_pct."),
    ], size=15, space_after=14)
    add_image_fit(slide, FIG / "01_denoising.png", 6.5, 1.35, 6.35, 4.9)
    add_caption(slide, 6.5, 6.35, 6.35, "Raw signal vs median + moving-average filtered signal")
    return slide


def eda_slide(presentation: Presentation):
    slide = add_slide(presentation, "Exploratory analysis: trends and daily cycle")
    table_data = [
        ["Channel", "Mean", "Std", "Min", "Max"],
        ["temperature_c", "15.45", "4.74", "3.43", "28.28"],
        ["humidity_pct", "76.40", "19.87", "26.81", "99.98"],
        ["soil_moisture_pct", "26.61", "2.60", "22.73", "34.68"],
    ]
    add_table(slide, 0.55, 1.6, 5.55, 2.15, table_data, [1.75, 0.95, 0.95, 0.95, 0.95], GREEN, 12.5)
    add_bullets(slide, 0.55, 4.05, 5.6, 2.5, [
        ("Daily cycle:", "temperature and humidity both show a clear 24-hour pattern."),
        ("Correlation:", "temperature vs humidity = −0.52."),
        ("Range:", "humidity varies from 27 % to 100 % over two months."),
    ], size=13.5, space_after=9)
    add_image_fit(slide, FIG / "02_time_series.png", 6.45, 1.35, 6.3, 4.75)
    add_caption(slide, 6.45, 6.2, 6.3, "Denoised time series of the three channels")
    return slide


def models_slide(presentation: Presentation):
    slide = add_slide(presentation, "Two forecasters: Ridge baseline and lightweight LSTM")
    add_card(slide, 0.5, 1.3, 3.95, 4.35, "Ridge regression", [
        "22 features: lags 1–48 steps, rolling windows 6/24/48",
        "time-of-day sine/cosine + cross-channel lags",
        "direct multi-output: 24 steps (12 hours)",
        "StandardScaler + Ridge(alpha = 1)",
        "train 2,285 samples / test 572",
    ], YELLOW, title_size=16, body_size=11.5)
    add_card(slide, 4.7, 1.3, 3.95, 4.35, "LSTM forecaster", [
        "input 48 x 3 (last 24 hours); output 24 steps",
        "32 LSTM units + Dense 32 + dropout 0.1",
        "6,456 parameters",
        "early stopping at epoch 35; LR decay",
        "exported to TFLite for the Pi",
        "train 1,943 / val 343 / test 572",
    ], PURPLE, title_size=16, body_size=11.5)
    add_image_fit(slide, FIG / "08_lstm_training_curve.png", 8.95, 1.4, 3.9, 2.05)
    add_caption(slide, 8.95, 3.48, 3.9, "LSTM training / validation loss")
    add_band(slide, 8.95, 4.05, 3.9, 0.8,
             "Same chronological 80/20 split  ·  target humidity_pct  ·  24 steps = 12 h", BLUE, 10.5)
    add_band(slide, 0.5, 5.95, 12.35, 0.62,
             "Ridge: engineered lags and rolling statistics  ·  LSTM: sequence window + learned dynamics",
             CARD, 12.5)
    return slide


def results_slide(presentation: Presentation):
    slide = add_slide(presentation, "Results: Ridge is stronger at a 12-hour lead time")
    table_data = [
        ["Model", "MAE", "RMSE", "R²"],
        ["Ridge regression", "7.664", "10.468", "0.675"],
        ["LSTM", "10.496", "13.237", "0.481"],
        ["Persistence", "17.668", "22.753", "−0.533"],
    ]
    add_table(slide, 0.55, 1.55, 5.6, 2.15, table_data, [2.0, 1.15, 1.25, 1.2], YELLOW, 13)
    add_bullets(slide, 0.55, 4.05, 5.75, 2.3, [
        ("Best model:", "Ridge on the held-out last 20 % of the timeline."),
        ("Baseline:", "both learned models beat the persistence forecast."),
        ("Why Ridge?", "humidity 12 h ahead is driven by the current level and the daily cycle."),
    ], size=13.5, space_after=9)
    add_image_fit(slide, FIG / "09_model_comparison.png", 6.5, 1.5, 6.3, 3.25)
    add_band(slide, 6.5, 5.35, 6.3, 0.75,
             "572 test origins  ·  13,728 forecast points  ·  24 horizons", GREEN_SOFT, 11.5)
    return slide


def error_slide(presentation: Presentation):
    slide = add_slide(presentation, "Where the error comes from")
    add_image_fit(slide, FIG / "10_forecast_comparison.png", 0.5, 1.3, 6.0, 2.55)
    add_caption(slide, 0.5, 3.9, 6.0, "One aligned 12-hour forecast window")
    add_image_fit(slide, FIG / "12_error_vs_horizon.png", 6.8, 1.28, 5.8, 2.65)
    add_caption(slide, 6.8, 3.98, 5.8, "RMSE grows with the forecast horizon")
    add_bullets(slide, 0.55, 4.5, 12.2, 2.2, [
        ("Error growth:", "both models make larger errors as the horizon grows from step 1 to 24."),
        ("Shape:", "Ridge tracks the daily rise and fall; the LSTM misses some peaks."),
        ("Overfitting:", "the LSTM has a low training loss but worse held-out results on this short series."),
    ], size=14, space_after=10)
    return slide


def challenges_slide(presentation: Presentation):
    slide = add_slide(presentation, "Challenges and potential improvements")
    add_card(slide, 0.5, 1.3, 6.0, 3.95, "Challenges", [
        "No DHT22 or MCP3008: the FC-28 demo gives only wet / dry states.",
        "Night-time power loss prevented continuous local collection.",
        "COSMOS-UK is a field site, not the student's own potted plant.",
        "LSTM overfits a two-month, weather-driven series.",
        "No clock-time logging: burndown uses estimate-based actual progress.",
    ], SALMON, title_size=18, body_size=12.5)
    add_card(slide, 6.8, 1.3, 6.0, 3.95, "Improvements", [
        "Add DHT22 + MCP3008 for continuous local readings.",
        "Collect multi-season data and validate on later periods.",
        "Tune LSTM regularisation, horizon and input features.",
        "Log daily effort from the start for a measured burndown.",
        "Add tests / CI and a threshold alert on the Pi.",
    ], GREEN, title_size=18, body_size=12.5)
    add_band(slide, 0.5, 5.6, 12.3, 0.5,
             "Next step: deploy the TFLite model on the Pi and turn the 12-hour forecast into a watering reminder.",
             LAV, 12)
    return slide


def conclusion_slide(presentation: Presentation):
    slide = add_slide(presentation, "Conclusion and links")
    add_bullets(slide, 0.55, 1.4, 7.0, 4.5, [
        ("Hardware:", "Raspberry Pi 5 + FC-28; dry/wet state verified with GPIO17."),
        ("Data:", "COSMOS-UK 30-minute record, 2,929 rows, 3 channels."),
        ("Models:", "Ridge R² 0.675 beats LSTM 0.481 and persistence −0.533."),
        ("Reproducibility:", "15 figures, data, models, Sprint workbook, report and video."),
    ], size=16, space_after=17)
    add_band(slide, 0.55, 5.45, 7.0, 0.62,
             f"{_commit_count()} commits  ·  15 figures  ·  6 hardware images  ·  1 Sprint workbook",
             GREEN_SOFT, 11.5)
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.0), Inches(1.4),
                                  Inches(4.85), Inches(4.5))
    card.fill.solid()
    card.fill.fore_color.rgb = BLUE_SOFT
    card.line.color.rgb = EDGE
    card.line.width = Pt(1.0)
    card.shadow.inherit = False
    tf = card.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.25)
    tf.margin_right = Inches(0.2)
    tf.margin_top = Inches(0.25)
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "Repository"
    r.font.name = "Segoe UI"
    r.font.size = Pt(15)
    r.font.bold = True
    r.font.color.rgb = INK
    p = tf.add_paragraph()
    r = p.add_run()
    r.text = "github.com/lvmingxiang/\nProjectSem3_2025"
    r.font.name = "Segoe UI"
    r.font.size = Pt(12)
    r.font.color.rgb = INK
    p = tf.add_paragraph()
    p.space_before = Pt(10)
    r = p.add_run()
    r.text = "Report: ProjectSemester3 Report (PDF)"
    r.font.name = "Segoe UI"
    r.font.size = Pt(12)
    r.font.color.rgb = INK
    p = tf.add_paragraph()
    p.space_before = Pt(10)
    r = p.add_run()
    r.text = "Demo video: bilibili.com/video/BV1JwUHzwEcXz"
    r.font.name = "Segoe UI"
    r.font.size = Pt(12)
    r.font.color.rgb = MUTED
    p = tf.add_paragraph()
    p.space_before = Pt(16)
    r = p.add_run()
    r.text = "Thank you!"
    r.font.name = "Segoe UI"
    r.font.size = Pt(24)
    r.font.bold = True
    r.font.color.rgb = INK
    return slide


def build() -> Path:
    presentation = Presentation()
    presentation.slide_width = Inches(13.333)
    presentation.slide_height = Inches(7.5)

    core = presentation.core_properties
    core.author = "Lv Minxiang"
    core.last_modified_by = "Lv Minxiang"
    core.title = "ProjectSem3_2025 - Raspberry Pi Plant Moisture and Humidity Forecasting"

    builders = [
        title_slide,
        overview_slide,
        agile_slide,
        hardware_slide,
        evidence_slide,
        states_slide,
        data_slide,
        flow_slide,
        preprocessing_slide,
        eda_slide,
        models_slide,
        results_slide,
        error_slide,
        challenges_slide,
        conclusion_slide,
    ]
    for index, builder in enumerate(builders):
        slide = builder(presentation)
        slide.notes_slide.notes_text_frame.text = SCRIPTS[index]

    presentation.save(OUT)
    print(f"[pptx] wrote {OUT} with {len(presentation.slides)} slides")
    return OUT


if __name__ == "__main__":
    build()
