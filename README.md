# Mizan Liwa (ميزان ليوا)

Every drop accounted for. Every kilogram of salt traced.

> **Research prototype (v0.4).** Results are estimates from FAO methods and
> assumed values, for comparing options. They are not validated for any
> specific farm.

Tatweer Hackathon Edition 2 · Track 1: Environment

**Try it:** https://mizan-liwa.streamlit.app/ (works on a phone, no sign-up)
**Demo video:** [Watch Mizan Liwa in action](https://youtu.be/dF5GiYrXGDI)
**For the judges:** [JUDGES.md](JUDGES.md) has a two-minute walkthrough, how it works,
how to run it, what is new, and what is real versus illustrative.

Farm-level water and salt balance for groundwater-dependent agriculture in
Al Dhafra. It works for farms that irrigate straight from the well (most palm
farms), farms that desalinate well water with RO, and farms on treated water
(TSE) or municipal supply.
Mizan means balance, and that is what the model does: it balances the
water and the salt for one farm.

## The problem

Groundwater still supplies about 81.4% of the water used by Abu Dhabi's
farms (ADAFSA, 2024). The recycled-water rollout to 1,600+ farms covers Al
Khatam, Al Khazna and Al Nahda. Groundwater remains an important farm water
source in Liwa, though the exact current share there isn't verified yet.

According to the farm experts we spoke to, most date palm farms in Al Dhafra
pump saline groundwater and put it straight on the palms, and RO is used
mainly for vegetables. All the salt in
that water stays on the farm, in the root zone, unless it is leached deeper.

A smaller group of farms desalinate well water with small
reverse osmosis (RO) units. An EAD / Plant & Food Research paper (Agricultural
Water Management 289, 2023, citing Al-Muaini et al. 2019) puts private
desalination units on about 1,150 farms, ~5% of farms in the emirate. ICBA
describes the reject brine as usually being disposed of in the soil, which
makes groundwater salinity worse. Brine on Abu Dhabi farms has been measured
around 15,000-20,000 ppm.

Not all of that salt necessarily reaches the aquifer, and how much does
depends on soil, depth to water and how the brine is released. But the farm
is pumping water out, evaporating most of it through the crop, and leaving the
salt behind. Over time that concentrates salt in the soil and the groundwater.

A farmer has no simple way to see how much water and salt their own farm moves,
or which change actually helps.

## What the model does

Salt is conserved. Everything pumped from the well ends up either

- in the **brine**, concentrated at one disposal spot, or
- in the **field**, carried by irrigation water into the root zone and partly
  leached down.

`mizan.py` tracks both pathways for one farm and compares:

| | option |
|---|---|
| A | current practice |
| B | irrigate to calculated crop need (FAO-56: ET0 × Kc, partial-wetting reduction, efficiency, leaching) |
| C | B + blend in some raw well water. The blend share is optimised to minimise pumping, limited by the crop's salinity tolerance and the extra leaching saltier water needs (FAO-29) |
| D | C + lined evaporation pond for the brine |

## First results (illustrative farm, not field data)

100 date palms, 8×8 m, well at 12 dS/m, RO at 50% recovery, currently 40 m³/day:

```
option                          pumped   ECw  brine-spot   field  total salt   vs A
                                 m3/yr  dS/m        t/yr    t/yr mobilised t
A  current practice             29,200   0.2         232       2         235     0%
B  estimated crop need          21,699   0.2         173       2         174   -26%
C  B + blend 21% raw water      20,240   2.7         143      20         163   -31%
D  C + lined brine pond         20,240   2.7         143      20         163   -31%
```

What this says (so far):

- **Over-irrigation is the biggest lever.** Matching water to crop need cuts
  pumping and salt moved by about a quarter in this example. The 40 m³/day
  starting point is an assumption, so real farm schedules will decide how
  big this really is.
- **Blending helps less than expected, and only with drip (under these assumptions).** With drip,
  blending ~21% raw water adds a few percent more saving, but it moves about
  20 t/yr of salt from the brine pit into the root zone. With surface
  irrigation the extra leaching cancels the benefit, and the optimiser picks 0%
  blend.
- **A lined pond stops the concentrated brine reaching the ground**, but the
  143 t of salt is still there, stored in the pond, and needs managing later.
  Liners can also leak.
- B-D are calculated scenarios to compare, not irrigation schedules.

## Web app

A simple app for farmers and RO suppliers (English with Arabic labels, works on a phone):

```
pip install -r requirements.txt
streamlit run app.py
```

You choose the water source (RO-treated well water, well water directly, TSE
or municipal), enter its salinity (TDS or EC), crop, number of palms, irrigation
type and how much you irrigate now (litres per palm, m³/day or pump hours ×
flow). For RO farms it also asks where the brine goes. It shows water taken in
and salt moved per year, how far you are from the crop's need, a rough
yield-loss warning for salty water, and the options table. A short feedback form
at the bottom saves testers' answers (with consent) to a private sheet.

## Command line

```
python mizan.py
python mizan.py --well-ec 12 --current 40 --trees 100 --irrigation drip
python mizan.py --crop tomato --well-ec 8 --current 20 --irrigation surface
python mizan.py --source well --well-ec 4 --current 40
python mizan.py --source tse --well-ec 6 --current 15
```

`mizan.py` only needs the Python standard library.

## Tests

```
python tests/test_sweep.py
```

Runs the model over every crop, water source (RO / well / TSE / municipal),
irrigation type, water salinity from 0.5 to 50 dS/m, three RO recoveries and
three daily irrigation volumes (5, 40, 500 m³/day; palms fixed at 100), 4,320
runs in all. It checks for crashes, negative or infinite flows, that salt is
conserved, that bought-in water never shows pumping or brine, and that the tool
never recommends a water amount for a crop the water can't sustain.

## Assumptions and limits

- All defaults are illustrative. They'll be replaced with real farm numbers
  from testing.
- Application efficiency: 90% drip, 60% flood/basin.
- Drip leaching uses FAO-29's high-frequency formula, LR = ECw / (2 × max ECe);
  surface uses LR = ECw / (5 × ECe threshold − ECw). Both still to be checked
  with an irrigation specialist.
- ET0 is an annual average (~2000 mm/yr). There's no seasonal variation yet.
- Crop salinity thresholds and leaching formulas are from FAO-29 (Ayers & Westcot 1985).
- EC to TDS uses a single factor (670). RO rejection is set at 98%.
- Pond evaporation (2 m/yr) and liner price (AED 30/m²) are placeholders.
- No soil or aquifer transport yet. How far the salt spreads, and how fast,
  is the next step.
- Checking: the modelled brine concentration (~16,000 mg/L) falls inside the
  range measured on Abu Dhabi farms. That's a consistency check, not a
  validation.

## Changes since Milestone 3 (v0.4)

Two testers with UAE farm and landscape experience tried v0.3 and gave
feedback (notes in `research/`). Changes since:

- **well water used directly is now the first and default case**, because
  the experts said most palm farms irrigate straight from the borewell and RO
  is mainly for vegetables and hydroponics. It shows that all the salt stays on the farm and
  gives tips for that case (leaching, mulch, testing each well)
- the feedback form no longer asks for an email or phone number
- after a third tester (an agriculture engineer in Al Dhafra, 19 Dec): an irrigation-timer tip, and a
  note that the FAO-based yield estimate needs local calibration

- water use can be entered as **litres per palm per day** (how farmers think
  about it; testers reported 100-200 and 150-300 L)
- new water sources: **TSE** and **municipal supply**. No groundwater is pumped,
  but the salt in that water is still counted as salt brought onto the farm
- new question: **where does your RO brine go?** (ground,
  collection by a licensed provider, lined pond). The app explains where the salt ends
  up in each case. Collection moves the salt off the farm, it doesn't remove it
- a **brine management guide**: prevention, collection, ponds, second-stage RO,
  halophyte reuse, salt recovery and ZLD, each with what it does to the salt
  (reduced at source, transferred, concentrated or turned into a product),
  limitations, rough relative cost and what to find out first. Educational, not
  a prescription
- a plain **"What you can do"** section with practical steps for the farm in
  front of it (e.g. don't keep releasing brine on the same ground, ask ADAFSA or a licensed provider
  whether collection is available, don't desalinate more than needed, test water salinity, protect young plants)
- the gap between reported practice and the model's crop need (~300 L/palm/day
  for an 8×8 m palm) is flagged for calibration rather than adjusted to fit

## What's new compared with existing work

ICBA and EAD have researched brine reuse (fish, Salicornia) and measured how much
water date palms really use, but that work lives in papers and pilots. Farm advice
tools usually look at irrigation only. Mizan Liwa puts both in one place for a
single farm: how much water it takes in, where the salt goes (brine, field,
aquifer, off the farm), what each change actually does to the salt (reduce,
move, concentrate), and plain next steps. As far as I could find, there isn't a
free, farm-level tool that does this for Al Dhafra.

## Feasibility and impact

- **Who runs it:** it's a free web app, hosted on Streamlit Community Cloud. It could
  be used directly by farm owners, by RO and irrigation suppliers when they visit
  farms, or by agricultural extension staff as a talking tool.
- **What it costs:** nothing to use. Hosting is free at this scale; the code is
  open source (MIT), so an agency or company can run its own copy.
- **Who benefits:** farm owners (less pumping and energy, less salt damage),
  neighbouring farms that share the aquifer, and agencies that want farms to
  handle brine better.
- **What it needs to be trusted:** calibration with real farm data (see below),
  and review by an agronomist or hydrogeologist. The results are indicative.

## Calibration: what the field studies say

The model's annual-average palm water need (~300 L/day for an 8×8 m palm, including
efficiency and leaching) is higher than what our testers reported (100-200 and
150-300 L/day). Published UAE field work gives a way to calibrate it:

- Al-Muaini et al. 2019, Agricultural Water Management 211: four years of sap-flow
  measurements on Lulu palms. Mid-summer water use was up to ~190 L/day at 5 dS/m
  and ~130 L/day at 15 dS/m, with lower yield at the higher salinity. Common
  practice was about 275 L/day regardless of salinity.
- Al-Muaini et al. 2019, Agricultural Water Management 222: three cultivars at
  5 and 15 dS/m; recommends scheduling irrigation at 1.5 × ETc (safety margin plus
  leaching).
- Water use and irrigation requirements for date palms on commercial farms in the
  hyper-arid UAE, 2019, Agricultural Water Management 223: 10 commercial date farms
  in Abu Dhabi; palm water use predicted as 0.95 × light interception × ETo, with
  light interception linked to ground cover from satellite images.

A third tester, an agriculture engineer who works with farms in Al Dhafra
(notes in `research/expert_consultation_03.md`), gave 300-400 L/palm/day in
summer and about 150 L in winter, which brackets the model's annual average.
He then used the app with real numbers from a farm: well water at 18.66 dS/m
(about 12,500 ppm), 100 palms at 9 m spacing, 25 m³/day (250 L per palm). He
said long use of water like this has cut yields from 30-40 kg to 15-25 kg per
palm. For his farm the FAO yield model gives 86% loss, much more than he sees. The consultations show the
FAO-based yield estimates need local calibration; the app notes this next to
the warning.

Next step: replace the model's simple canopy factor with light interception /
ground cover, use seasonal ETo, and let palm water use drop with salinity as the
measurements show.

## Next

- calibrate palm water need with real farm data (season, palm size)
- aquifer spread model, for brine released on the ground
- seasonal ET0 from weather data, and seasonal TSE availability
- reuse options for brine (salt-tolerant plants, saline fish farming) and nutrients in TSE
- salt-tolerant crops for very saline wells, such as millets
- possible field trial, subject to approval

## Sources

- ADAFSA (Jan 2024): farm water sources 81.4% groundwater, 18% desalinated
  seawater, 0.6% recycled; recycled water plan for Al Khatam, Al Khazna, Al Nahda
- Agricultural Water Management 289 (2023) 108512: Salicornia irrigated with
  groundwater, RO brine and aquabrine in Abu Dhabi (EAD, Plant & Food Research)
- ICBA: Inland and coastal modular farms for climate change adaptation in
  desert environments
- ICBA news (Jan 2020): farmers in Al Khatim and Al Khazna using reject brine
  for fish and Salicornia, brine 15,000-20,000 ppm
- Ayers & Westcot (1985), FAO Irrigation and Drainage Paper 29: Water quality
  for agriculture
- Allen et al. (1998), FAO Irrigation and Drainage Paper 56: Crop evapotranspiration

MIT licence.
