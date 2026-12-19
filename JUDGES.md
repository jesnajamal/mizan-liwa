# For the judges

Mizan Liwa · ميزان ليوا. Tatweer Hackathon 2026, Track 1: Environment.
Built by Jesna Jamal.

Everything you need to check the project, in one place.

- **Live app:** https://mizan-liwa.streamlit.app/ (opens in any browser, works on a phone)
- **Demo video:** [Mizan Liwa – Tatweer Hackathon 2026](https://youtu.be/dF5GiYrXGDI)
- **Code:** `mizan.py` (the model), `app.py` (the web app), `tests/test_sweep.py` (tests)
- **User evidence:** `research/` and `testing/`

## Try it in two minutes

1. Open the live app. It starts with a farm on **well water used directly** at 5,000 ppm:
   100 date palms on drip, 150 L per palm per day.
2. Under "Your farm's balance" you should see **5,475 m³ of groundwater a year** and
   **27 tonnes of salt a year**, with a note that all of that salt stays on the farm.
3. Scroll down to "What you can do" (tips for this farm) and the options table.
4. Go back to the top and pick **"Well water, desalinated with an RO unit"**. The salinity
   switches to 8,000 ppm. Now the app asks where the brine goes, and shows
   **10,950 m³ pumped, 15 m³ of brine a day and about 87 t of salt a year in that brine**.
   Try the different brine destinations: the explanation of where the salt ends up changes.
5. Open the **brine management guide** at the bottom of the results.
6. Try **Treated water (TSE)**: no groundwater is pumped, but the salt still lands in the soil.
7. Change the salinity to something very high (e.g. 13,000 ppm) on well water: the app
   stops recommending more water and explains why.

Nothing you type is saved unless you fill in the feedback form at the bottom and tick consent.

## How it works

```mermaid
flowchart LR
    U["Farmer inputs: water source, salinity (TDS or EC), crop, plants, spacing, drip or flood, litres per plant, RO recovery, brine destination"] --> A["app.py: Streamlit form"]
    A -->|"unit conversion"| M["mizan.py: scenarios()"]
    M --> N["crop_need_m3_day(): FAO-56, ET0 x Kc x Kr / efficiency"]
    M --> L["leaching_req() and yield_loss(): FAO-29"]
    M --> B["balance() / external_balance(): water and salt for one option"]
    M --> O["best_blend(): least groundwater for the crop need"]
    B --> R["Results: water taken in, salt moved, brine, where the salt goes"]
    R --> A
    A --> T["Tips, options table, brine guide"]
    A -->|"only with consent"| G[("Google Form feedback sheet")]
```

For each option the model returns one dictionary per farm-day:

| key | meaning |
|---|---|
| `pumped` | groundwater pumped (m³/day), 0 for TSE and municipal |
| `water_in` | all water brought onto the farm (m³/day) |
| `applied`, `f` | water given to the crop, and the share of raw well water blended in |
| `ecw` | salinity of the water the crop gets (dS/m) |
| `brine`, `c_brine` | brine volume and its concentration (RO only) |
| `salt_brine`, `salt_field`, `salt_total` | salt into the brine, into the field, and in total (kg/day) |
| `lr` | leaching requirement (share of water needed to wash salt below the roots) |

Salt is conserved: `salt_brine + salt_field = salt_total` in every case, and the tests check it.

The options compared are:
**A** what the farm does now, **B** the estimated crop need,
**C** B with some raw well water blended in (RO farms only; the blend is chosen to pump the
least groundwater within the crop's salt limit), **D** C plus a lined pond for the brine.

## Technical notes

Plain Python. The model (`mizan.py`) uses only the standard library; the app needs
`streamlit`, `pandas` and `requests`.

```bash
pip install -r requirements.txt
streamlit run app.py                     # the web app
python mizan.py --well-ec 7.5 --current 15 --source well   # command-line version
python tests/test_sweep.py               # 4,320 scenario tests
```

The tests sweep every crop, water source (well, RO, TSE, municipal), irrigation type,
15 salinity levels, 3 RO recoveries and 3 water volumes. Each run checks that numbers are
finite and not negative, that salt is conserved, that TSE and municipal water pump no
groundwater and make no brine, and that the model never recommends more water when the
predicted yield loss is 50% or more. Expected output: `4320 runs, 0 problems`.

The feedback form needs a `[feedback]` section in Streamlit secrets (the form URL and its
field IDs). Without it the app still runs; the form just says it isn't set up.

## What is new

Existing tools usually answer one question: how much to irrigate (FAO-56 calculators,
irrigation schedulers), or how to treat brine (desalination studies). Mizan Liwa puts
both in one farm-level balance and follows **the salt, not just the water**:

- every option shows where the salt goes: into the soil, into a brine spot on the ground,
  collected off the farm, or stored in a pond (`balance()` and `external_balance()` in
  `mizan.py`; the "Brine salt goes to" column in the app's table)
- it says plainly that salt is only ever moved, concentrated or stored, never removed,
  unless it's taken away or turned into a product
- one tool covers the four water sources farms actually use: well water directly,
  RO-treated, TSE and municipal
- the blending option is optimised for **least groundwater pumped**, not just least
  salt (`best_blend()`)
- inputs are in the units farmers use (litres per palm per day, TDS in ppm)

The equations themselves (FAO-56, FAO-29, a salt mass balance) are standard and well
established. What's new is putting them together into one farm-level tool for Al Dhafra
that follows the salt through every option.

## Environmental impact, in numbers

For the example farm (100 palms, 150 L per palm per day, well water at 5,000 ppm) the app
shows about **27 tonnes of salt a year** brought onto the farm with the irrigation water.
For the same farm with RO on an 8,000 ppm well, about **87 tonnes of salt a year** end up
in the brine. Without a tool like this, neither number is visible to the farmer.

These are calculated estimates for an illustrative farm, not measured results or
achieved reductions.

## What is real and what isn't

**Real and live**
- The web app is deployed and every calculation runs live from the numbers you enter.
- The feedback form posts to a real Google Form (tested; responses land in a sheet).
- Three people used the app: two gave feedback by phone (14-15 Dec), and an agriculture
  engineer in Al Dhafra entered real numbers from a farm and answered the in-app feedback
  form (19 Dec). See `research/expert_consultation_01.md`, `02.md`, `03.md`,
  `testing/milestone3.md` and `testing/tester3_19dec.md`.

**Not measured, not live**
- There is **no live sensor or weather data**. Reference evapotranspiration is a fixed
  annual average (2,000 mm/yr), so there are no seasons yet.
- The default farm values (salinity, 100 palms, 150 L/palm, 8 m spacing) are
  **illustrative examples**, not data from a real farm.
- Crop salt-tolerance figures come from FAO-29 tables and have **not been calibrated** for
  UAE date palms. The experts' figures suggest they need local calibration
  (see the README section on calibration).
- The brine guide's costs are **relative** (low/medium/high), and the pond liner cost in
  the code is a placeholder until we get a quote.
- The experts' figures are their observations from experience, not measured data.
- The animated scenes and the drone footage in the demo video are illustrations, and
  are labelled as such. The app scenes in the video are real recordings of the app.

**Collaboration:** an agriculture engineer working in Al Dhafra (ADAFSA, Madinat Zayed) confirmed by
email that he contributed field experience and technical feedback and tested the app with farm data
(`partnership/proof.md`). He wrote as an individual professional; this is not an official ADAFSA
agreement or endorsement.

## Where the work happened

The commit history runs from the first model (v0.2, 10 Dec) through the interactive app
and tests (v0.3, 11 Dec), Milestone 3 testing (15 Dec) and v0.4 (18-19 Dec). "Changes since Milestone 3" in the README lists what changed
and why.
