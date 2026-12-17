# Tacto Negotiation Arena – Industrial Agents Hackathon: Extracted Slide Content

Source: 18 photos (HEIC) of slides on a wall-mounted screen, IMG_9973 – IMG_9991 (IMG_9988 was not among the uploads).
Slide numbering follows the labels printed on the slides. Slides 01 and 02 were not photographed.
Items marked **[unclear]** were partly hidden by glare/reflections or too small to read reliably.

---

## 03 · THE TASK  (IMG_9973, IMG_9974)

**Your agent is the buyer at Hollerau Pumpenwerke, a fictional pump maker.**

Inbox widget – **3 UNREAD** – label: *HOLLERAU PUMPENWERKE · PURCHASING*

| Sender | Subject | Time |
|---|---|---|
| Gießerei Brandlhuber | Price adjustment from 01 November: +9.5 % on volute casings | 08:12 |
| Antriebstechnik Nordmark | Contract renewal: 7.5 kW frequency converter | 07:54 |
| Drehteile Fuchsreiter | RFQ: pump shaft for the new HX series | Mon |

Side text:
- Each case starts with one supplier e-mail. Your agent reads the company data, negotiates, and then signs or walks away.
- No human input during a case.

---

## 04 · THE DATA  (IMG_9975, IMG_9976)

**Each supplier has its own situation, and you can find it in the data.**

Three example cards:
- **MEETING NOTE:** "He works from his own spreadsheet, last updated two years ago."
- **NEWS:** "Drehteile Fuchsreiter GmbH looks for new customers"
- **SCORECARD · Q3** (red status dot, "RED"): Odlewnia Kalwisz – on-time delivery **63.5 %**; defects **2,376 ppm** **[partly obscured – best reading]**

Key figures:
| Figure | Label |
|---|---|
| 3 years | of purchasing history |
| 33,000 | data rows in 24 tables |
| 33 | real market price indices |
| 447 | suppliers with their own situation |

Footer: *Suppliers check your agent's arguments against the same data. Arguments that hold up move the price.*

---

## 05 · HOW A SUPPLIER WORKS  (IMG_9977, IMG_9978)

**Each supplier is a team of agents, one per department.**
Subtitle: Your agent talks to sales. Sales asks its colleagues for information or a sign-off before it answers.

Diagram:
- **Your buyer agent** – terminal box showing `$ uv run arena play` and a `buyer` prompt.
  - Arrow to Sales agent: **E-MAIL + TERM SHEET**
  - Arrow back from Sales agent: **REPLY + QUOTE PDF**
- Supplier panel: **Gießerei Brandlhuber** – tag *PRACTICE SUPPLIER*
  - **Sales agent** (label "TALKS TO YOU"): "Writes the e-mails and decides the next move"
  - Arrow to departments: **QUESTION / SIGN-OFF**
  - Arrow back: **ANSWER / APPROVAL**
  - Internal block, label: *INTERNAL · EACH SEES ONLY ITS OWN DATA*

| Department | Role |
|---|---|
| Management | signs off bigger concessions |
| Engineering | drawings, specs |
| Quality | ppm, complaints |
| Logistics | capacity, delivery dates |
| Finance | costs, payment terms |

Footer: *Prices come from the supplier's cost and capacity data, not from the language model. Every step is in your replay.*

---

## 06 · THE SCORE  (IMG_9980, IMG_9981)

**Each offer is converted into one total cost in euros. That total is what you are scored on.**

Input chips: price · payment days · freight · quality · lead time · how much of your need it covers · the supplier's health
→ Output box: **Total cost over the contract, in €**

Example score display:
- **Score: 0.64**
- Opening offer: **€347,904**
- Your deal: **€332,800**
- Best possible: **€324,224**

Footer: *Score = the share of the possible saving your deal captures. The kit includes the cost function, so your agent can price an offer before accepting it.*

(Check: (347,904 − 332,800) / (347,904 − 324,224) = 15,104 / 23,680 ≈ 0.64.)

---

## 06B · BACKUP – WHY EVERY TERM COSTS MONEY  (IMG_9989)

Subtitle: Same case as before: 8,000 parts over 2 years, opening at €43.20.

| Term | Explanation | Worked example |
|---|---|---|
| **Price** | What you pay per part, for every part you commit to. | 8,000 × €41.60 = €332,800 |
| **Payment days** | Paying earlier than your standard 60 days ties up cash. Cash costs 8 % interest a year. | 30 days instead of 60: €332,800 × 8 % × 30/360 = +€2,219. 90 days: −€2,219 |
| **Freight** | The Incoterm decides who pays the truck. EXW: you collect at their gate and pay transport. DAP: they deliver to your door. | EXW at €1.90 a part: 8,000 × €1.90 = +€15,200. DAP: €0 |
| **Quality** | Every bad part costs you sorting, rework, a stopped line. The supplier's chargeback pays part of it back. **[partly obscured by glare]** | 2,500 ppm → 20 bad parts × (€200 cost − €50 chargeback) = +€3,000 |
| **Lead time** | If parts come later than you need them, your line waits. | 56 days instead of 42: 14 days × €300 = +€4,200 |
| **Coverage** | Need the contract doesn't cover must be bought later, at the fallback price, plus a risk surcharge. | 12 months instead of 24: 4,000 × €46.00 × 1.03 = +€189,520 |
| **The supplier's health** *(strategic and bottleneck parts only)* | Squeeze a supplier you depend on below a healthy margin, and your supply is at risk. | e.g. 4 points below a healthy margin = +€48,000 over 2 years |

Footer: *All rates are in each case file and follow its category goal, e.g. quality first makes bad parts expensive. Must-have broken: score 0. Also counted: tooling (one-off €) and index clauses (expected index move + risk). The kit's total_cost() adds it all up.*

---

## 07 · START NOW  (IMG_9982, IMG_9983)

**Getting started takes about 15 minutes. Then the example agent is on the board.**

1. Apply at **arena.tacto.ai/apply**
2. Show your match code to us, we approve
3. Copy your key and run:

```
$ uv sync --all-extras
$ uv run arena me
$ uv run arena play case:P01
$ uv run arena board
```

Two QR codes:
- **Brief + starter kit** – small GitHub URL underneath (looks like `github.com/tacto-playground/…-arena-kit`) **[unclear]**
- **Apply for your key**

Footer: *Practice all weekend: 10 practice cases, 200 sessions a day, a replay after every case. Office hours at MUCL from 14:00.*

IMG_9982 is a wide room shot: presenter standing at the right, attendees seated, several people photographing the QR codes with phones.

---

## 08 · SUNDAY  (IMG_9979)

**Sunday 13:30: five waves, eight minutes each, every team at once.**

Timeline:
| Time | Event |
|---|---|
| SUN 08:00 | New market data |
| 13:00 | Code freeze |
| 13:30 | Live Final |
| 15:10 | Top 5 pitch |

Waves: Wave 1, Wave 2, Wave 3, Wave 4, Wave 5 – each **0–100 POINTS** → total **500 points**.

Footer: *The Live Final uses new suppliers that are not in practice.* **Start your agent before 13:30 and leave it running.** (second sentence shown in orange)

---

## 09 · PITCHES AND PRIZES  (IMG_9984)

**The top 5 pitch on Sunday, and the jury picks the winners.**

1. Top 5 of the Live Final pitch at 15:10 at the Tacto office · 5 min + 2 min questions
2. The jury sets places 1–3 from your final score and your pitch
3. Prizes: robots, caps and a small extra

**The jury reads your replays, so be ready to explain your agent's decisions.**

Footer: *We built this arena with a small team and a lot of agents. Happy to tell you how.*

---

## 05 / ORGA · SUBMISSIONS AND FINALS  (IMG_9985, IMG_9986, IMG_9987)

Dark-themed slide from the general hackathon deck (footer: *INDUSTRIAL AGENTS HACKATHON*). IMG_9987 is the clearest photo.

**Submissions and finals**

| Column | Content |
|---|---|
| **SUBMIT · SUNDAY 13:00** | **13:00** – Code freeze. On Hack & More: – 1-min demo video – 1-min technical video – architecture notes + partner submission systems |
| **JURY** | **4** finalists per track. Picked by each track jury. Announced on Discord. |
| **FINALS · TACTO 15:00** | **3 + 1** minutes: 3 min pitch, demo welcome · 1 min Q&A · 1 min changeover · Hard stop. |

Note: this slide says 4 finalists per track, 3 + 1 min, finals at 15:00; the Arena slides (08/09) say top 5, 5 + 2 min, 15:10. They come from different decks – confirm which applies to your track.

---

## ARENA LEADERBOARD – arena.tacto.ai  (IMG_9990, IMG_9991)

Header link: arena.tacto.ai
Status box: **No team has a score yet.** 0 of 0 teams · all practice data. Practice is not the ranking: the final runs Sunday on unseen suppliers.

Section: **Practice suppliers** – *hardest first: the lowest best score so far, 0 to 1*
Legend: *House agent = Tacto's own reference agent, the orange tick on each bar. Beat its score on a case to show up here.*

Every card shows: "—", "Nobody yet", "0 teams tried", House agent score, and an "unbeaten" badge.

| Case | Type | House agent | Title | Supplier details |
|---|---|---|---|---|
| P01 | Price increase | 0.97 | Brandlhuber announces +9.5 % on HN volute casings | Gießerei Brandlhuber GmbH & Co. KG · DE · family-owned · 185 staff · 25–50 M EUR · castings |
| P02 | Price increase | 0.74 | Nordmark passes on copper for the 7.5 kW motor | Antriebstechnik Nordmark AG · DE · part of Nordmark Gruppe · 4,800 staff · >1000 M EUR · electrical |
| P03 | Renewal | 0.92 | Frame agreement renewal for the 7.5 kW frequency converter | Selvbrunn Drive Systems GmbH · DE · part of a group · 2,200 staff · 250–1000 M EUR · electrical |
| P04 | Renewal | 0.86 | Renewal of the ball bearing 6306 agreement | Wälzlager-Zentrum Süd GmbH · DE · family-owned · 120 staff · 25–50 M EUR · C-parts |
| P05 | RFQ | 0.56 | RFQ: pump shaft for the new HX series – **Three bidders** | see below |
| P07 | Bundling | 0.78 | Bundle the fastener kit with one distributor | Schraubenhandel Leitner & Sohn GmbH · DE · family-owned · 280 staff · 100–250 M EUR · C-parts |
| P08 | Raw material | 0.75 | Alloy surcharge and base price for 1.4404 bar | Edelstahl-Service Donautal GmbH · DE · part of a group · 350 staff · 100–250 M EUR · raw material |
| P10 | Capacity | 0.69 | Ravensteiner cuts the seal allocation | Dichtungswerk Ravensteiner GmbH · DE · part of Ravensteiner Holding AG · 650 staff · 100–250 M EUR · seals |
| P11 | Quality | 0.31 | Kalwisz: bearing brackets in red | Odlewnia Kalwisz Sp. z o.o. · PL · privately held · 210 staff · 5–10 M EUR · castings |
| P18 | Raw material | 0.39 | Alloy surcharge and base price for 1.4404 bar (Werdenfels) | Blankstahl Werdenfels GmbH · DE · family-owned · 200 staff · 50–100 M EUR · raw material |

**P05 bidders:**
1. Zerspanung Dralveck GmbH · DE · founder-led · 22 staff · 2–5 M EUR · machined parts
2. Strojírna Hrvelec s.r.o. · CZ · founder-led · 60 staff · 2–5 M EUR · machined parts
3. Drehteile Fuchsreiter GmbH · DE · founder-led · 18 staff · 0–2 M EUR · machined parts

That is the **10 practice cases** mentioned on slide 07 (P06, P09 and others are not part of the practice set shown).

Bottom of the page (cut off): banner **"Live Final setup – Sunday 13:30"**.

---

## FILE-BY-FILE COVERAGE

| File | Content |
|---|---|
| IMG_9973 | 03 The Task (angled, reflections) |
| IMG_9974 | 03 The Task |
| IMG_9975 | 04 The Data |
| IMG_9976 | 04 The Data |
| IMG_9977 | 05 How a Supplier Works |
| IMG_9978 | 05 How a Supplier Works (landscape, clearest) |
| IMG_9979 | 08 Sunday |
| IMG_9980 | 06 The Score |
| IMG_9981 | 06 The Score |
| IMG_9982 | 07 Start Now (wide room shot with QR codes being photographed) |
| IMG_9983 | 07 Start Now |
| IMG_9984 | 09 Pitches and Prizes |
| IMG_9985 | ORGA Submissions and finals (heavy reflection) |
| IMG_9986 | ORGA Submissions and finals (reflection) |
| IMG_9987 | ORGA Submissions and finals (clearest) |
| IMG_9989 | 06B Backup – Why every term costs money |
| IMG_9990 | arena.tacto.ai practice supplier board |
| IMG_9991 | arena.tacto.ai practice supplier board |

## Not readable / caveats
- Tiny footer credit on most Arena slides (appears to read "Tacto Negotiation Arena" plus a slide number) – illegible.
- GitHub URL under the "Brief + starter kit" QR code – only partly legible.
- Q3 scorecard values (63.5 %, 2,376 ppm) and part of the Quality card text on 06B were affected by glare.
- IMG_9988 does not exist in the upload set; slides 01, 02 and any between were not photographed.
