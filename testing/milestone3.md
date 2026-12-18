# Milestone 3: working core and testing

*Testing below was done on v0.3 (14-15 Dec). The changes it led to are in v0.4; see the README.*

**Live app:** https://mizan-liwa.streamlit.app/

## What works today

- Farm inputs: well salinity (EC or TDS), water source (RO or direct borewell), crop,
  number of palms and spacing, drip or flood, current water use (litres per palm,
  m³/day, or pump hours × flow)
- Results: groundwater pumped and salt moved per year, RO brine volume and salt,
  calculated crop need vs current irrigation, rough yield-loss warning for salty water
- Options compared: irrigate to crop need, blend raw well water within crop salinity
  limits, lined brine pond
- Feedback form at the bottom of the app. Responses (inputs, results and answers)
  are saved to a private sheet, with the tester's consent
- Model checked by an automated sweep of 2,160 runs (`tests/test_sweep.py`)

## Who tested it

**Tester 1: Manager, hydroponics and sustainable farming.** 11 years in UAE
agriculture, has worked in Liwa. Used the app on 14 Dec and gave feedback by phone
on 15 Dec. Full notes: [research/expert_consultation_01.md](../research/expert_consultation_01.md)

Key points:
- palm farms mostly irrigate straight from borewells, no RO; RO is mostly for vegetables
- about 100-200 L per palm per day
- salinity varies a lot by area, up to ~10,000 ppm TDS
- Tadweer collects brine from some farms (his observation); some farms dump RO brine into a second borewell
- many farmers don't have technical background, so it has to be simple

**Tester 2: Landscape architect, Abu Dhabi.** Previously worked with a water
conservation company on soil water retention for agriculture and landscaping.

Key points:
- the approach closely matches that earlier work
- salinity matters for landscapes too, since they mostly irrigate with TSE (treated water)
- offered a trial on an existing landscape project with automated irrigation, and
  ongoing support as an expert

## What changed because of the testing

- Added **litres per palm per day** as the default way to enter water use, since that's
  how farmers think about it
- The gap between reported irrigation practice (100-200 L per palm per day) and the
  model's crop water requirement (~300 L per palm per day for an 8×8 m palm) shows
  the model needs field validation and calibration
- Direct disposal of brine into borewells is a more direct groundwater contamination
  pathway than the "brine on the ground" case the model assumes, which makes the
  aquifer-spread model the most important next step

## Next

- TSE / treated water as a water source
- brine collection and reuse on salt-tolerant plants as options (added as a guide in v0.4)
- calibrate palm water need with real farm data
- explore a possible field trial at the Royal Stable landscape project, subject to
  approval and access
