# Video speaker script — ProjectSem3_2025

- Deck: `presentation/ProjectSem3_2025_presentation_final_v2.pptx` (15 slides, 16:9)
- Target length: **about 9.5 minutes**, safely under the 10-minute limit.
- Language: the course report and slides are in English; read the English text on camera.
- The same English text is stored in the PowerPoint **speaker notes** for every slide.
- Suggested pace: 125–140 words per minute, with short pauses after transitions.

---

## Slide 1 — Title (0:00–0:20)

**English (read aloud):**
Good afternoon, I am Lv Minxiang. This walkthrough covers ProjectSem3_2025, a Raspberry Pi plant-monitoring build that forecasts 30-minute humidity values up to twelve hours ahead. The demonstration moves through the two-week Agile sprint, the physical hardware, and the end-to-end data and learning workflow.

---

## Slide 2 — Project overview (0:20–0:55)

**English:**
The core problem is simple: watering a plant at the right moment is easy to miss. Three goals guided the work. First, assemble and check a low-cost Raspberry Pi sensing setup. Second, build a clean 30-minute dataset. Third, compare a straightforward linear baseline with a compact LSTM over a twelve-hour forecast. The submitted outputs are the GitHub source, fifteen figures, the Sprint workbook, this report and the video.

---

## Slide 3 — Agile process (0:55–1:45)

**English:**
On the Agile side, one two-week Scrum sprint ran from 1 to 14 December 2026. Eleven user stories were written, covering sensor research through to report and video, totalling an estimated thirty-four hours. The burndown chart contrasts the ideal line with actual progress. Since not every hour could be clocked, the actual remaining load is the estimated effort of stories still open; this method is explained in the workbook. Git, GitHub and Excel hold the version history and Sprint plan.

---

## Slide 4 — Hardware (1:45–2:35)

**English:**
The build uses a Raspberry Pi 5 together with an FC-28 comparator board for soil moisture. The board exposes a digital line, DO. VCC goes to 3.3 volts on pin 1, GND to pin 6, and DO to GPIO17 on pin 11. This board is active-low, so wet reads zero and dry reads one; the logger turns those into one hundred and zero percent. The analog line AO is left unused because no ADC is present. The same logger also supports a DHT22 and an MCP3008, but this demo follows the digital route.

---

## Slide 5 — Hardware setup photos (2:35–3:05)

**English:**
The next four pictures document the finished build: the Raspberry Pi 5 and FC-28 board, the probe in the potted plant, the wiring close-up, and the terminal readout.

---

## Slide 6 — Dry and wet states (3:05–3:30)

**English:**
The dry and wet states are shown separately here. When the probe is dry, the logger prints 0.0; when wet, the same command prints 100.0. The single GPIO17 input therefore flips between the two levels, which confirms both the threshold and the wiring.

---

## Slide 7 — Data source (3:30–4:20)

**English:**
The modelling dataset is the public COSMOS-UK collection. I took the Alice Holt site, ALIC1, at its native 30-minute spacing, between 1 May and 1 July 2025, giving two thousand nine hundred and twenty-nine rows. The dataset supplies air temperature, relative humidity and soil volumetric water content, which line up with the three pipeline columns. It is open under the Open Government Licence and cited after Cooper et al., 2021. It was chosen because the Pi loses power overnight, so continuous local recording was not feasible.

---

## Slide 8 — System data flow (4:20–4:50)

**English:**
This diagram traces the whole system. The green route at the top is the hardware check, used only as evidence. The blue route is the modelling workflow: fetch COSMOS-UK data, preprocess it, split by time, train Ridge and LSTM, score both against persistence, and export the LSTM as a TFLite model.

---

## Slide 9 — Preprocessing (4:50–5:30)

**English:**
Preprocessing breaks into three parts. The series is first placed on a 30-minute grid, and short gaps are filled by time interpolation. A three-point median filter then removes single-sample spikes, and a five-point moving average smooths the remaining noise. Each channel is finally min-max scaled to zero to one, and the saved bounds let the same transform be reused. The raw line, with its large spike, and the cleaned line appear side by side.

---

## Slide 10 — Exploratory analysis (5:30–6:10)

**English:**
The exploratory analysis highlights the main patterns. Mean temperature is around fifteen degrees, humidity around seventy-six percent, and soil moisture around twenty-six percent. Temperature and humidity move oppositely, near minus zero point five. The records show a clear daily cycle alongside several sharp weather shifts, which are the patterns the forecasters need to follow.

---

## Slide 11 — Models (6:10–6:55)

**English:**
Two models are compared. The Ridge baseline draws on twenty-two features: lags from thirty minutes to twenty-four hours, rolling means and standard deviations, time-of-day sine and cosine terms, and cross-channel lags; it outputs all 24 future steps directly. The LSTM reads the last 48 samples, or 24 hours, of the three channels and produces 24 steps. It has 32 units, a dense layer, dropout and early stopping, with only six thousand four hundred and fifty-six parameters. Both share the same chronological 80/20 split and target humidity.

---

## Slide 12 — Results (6:55–7:45)

**English:**
On the last twenty percent held out, Ridge reaches MAE 7.66, RMSE 10.47 and R-squared 0.675; the LSTM reaches MAE 10.50, RMSE 13.24 and R-squared 0.481. The persistence reference is weaker still, at R-squared minus 0.533. Both learned models clear persistence, but Ridge is noticeably stronger. Humidity twelve hours out is governed mostly by the current level and the daily cycle, which the lag features capture directly.

---

## Slide 13 — Error analysis (7:45–8:20)

**English:**
The error review shows both models drifting further from the truth as the horizon lengthens. Across the 572 test origins and 13,728 predictions, Ridge follows the daily rise and fall more closely, while the LSTM misses some peaks. The LSTM dropped to a low training loss but generalised less well, pointing to overfitting on this short, weather-driven series.

---

## Slide 14 — Challenges and improvements (8:20–9:05)

**English:**
Five limitations stand out. The hardware demo reports only wet or dry, since there is no DHT22 or MCP3008. The Pi cannot stay running overnight, so the public dataset is used. COSMOS-UK is a field site rather than my own plant. The LSTM overfits the two-month series, and the burndown relies on estimate-based progress because time was not tracked. Future work adds the missing sensors, gathers multi-season data, regularises the LSTM, and records real effort.

---

## Slide 15 — Conclusion and links (9:05–9:30)

**English:**
To wrap up, I assembled a working Raspberry Pi and FC-28 setup, prepared a clean 30-minute public dataset, and compared two forecasters. Ridge led with R-squared 0.675, though both models beat persistence. The code, data, models, figures and Sprint workbook live on GitHub, and the link appears on this slide. Thank you for watching.

---

## Optional screen-capture insert points

If the video needs live demo footage, insert short clips without changing the narration:

| Time | Clip |
|---|---|
| 2:35–3:05 (slide 5) | 5–10 s of the Pi terminal printing dry 0.0 / wet 100.0 |
| 4:20–4:50 (slide 8) | 5–10 s of `git log --oneline` or the GitHub file list |
| 9:05–9:30 (slide 15) | 5 s of the GitHub repository page |

If you insert clips, speak a little faster on slides 7–12 or drop the optional sentences marked in the script so the total stays below 10 minutes.

## Recording checklist

1. Open the deck in PowerPoint and use **Presenter View**; the notes pane contains the English script.
2. Record at 1920×1080; use a headset microphone and a quiet room.
3. Keep the mouse still unless pointing at a chart; do not read the bullet text word for word.
4. Export MP4, check the duration is under 10:00, then upload to Bilibili.
5. Paste the Bilibili URL into the report cover and into the video link placeholder on slide 15 if you want it displayed.
