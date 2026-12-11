# Mizan Liwa (ميزان ليوا)

Every drop accounted for. Every kilogram of salt traced.

> **Research prototype (v0.3).** Results are estimates from FAO methods and
> assumed values, for comparing options. They are not validated for any
> specific farm.

Tatweer Hackathon Edition 2 · Track 1: Environment

Farm-level water and salt balance for groundwater-dependent agriculture in
Al Dhafra. It works for farms that desalinate with RO and for farms that
irrigate straight from the well.
Mizan means balance, and that is what the model does: it balances the
water and the salt for one farm.

## The problem

Groundwater still supplies about 81.4% of the water used by Abu Dhabi's
farms (ADAFSA, 2024). The recycled-water rollout to 1,600+ farms covers Al
Khatam, Al Khazna and Al Nahda. Groundwater remains an important farm water
source in Liwa, though the exact current share there isn't verified yet.

Many farms in Abu Dhabi pump saline groundwater and desalinate it with small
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
B  irrigate to crop need        21,699   0.2         173       2         174   -26%
C  B + blend 21% raw water      20,240   2.7         143      20         163   -31%
D  C + lined brine pond         20,240   2.7           0      20         163   -31%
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
  salt stays in the pond and needs managing later. Liners can also leak.

## Web app

A simple app for farmers and RO suppliers (English with Arabic labels, works on a phone):

```
pip install -r requirements.txt
streamlit run app.py
```

You enter well salinity (EC or TDS), water source, crop, number of palms,
irrigation type and how much you irrigate now (m³/day or pump hours × flow).
It shows water pumped and salt moved per year, how far you are from the
crop's need, a rough yield-loss warning for salty water, and the options table.

## Command line

```
python mizan.py
python mizan.py --well-ec 12 --current 40 --trees 100 --irrigation drip
python mizan.py --crop tomato --well-ec 8 --current 20 --irrigation surface
python mizan.py --source well --well-ec 4 --current 40
```

`mizan.py` only needs the Python standard library.

## Tests

```
python tests/test_sweep.py
```

Runs the model over every crop, water source (RO / well), irrigation type,
well salinity from 0.5 to 50 dS/m, three RO recoveries and three daily
irrigation volumes (5, 40, 500 m³/day; palms fixed at 100)
(2,160 runs). It checks for crashes, negative or infinite flows, that salt is
conserved, and that the tool never recommends a water amount for a crop the
water can't sustain.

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

## Next

- ~~No-RO mode for farms irrigating straight from the well~~ done
- ~~Simple web app~~ done (`app.py`)
- Aquifer spread model (how far salt travels toward neighbouring wells)
- Seasonal ET0 from weather data
- Test with real farms and RO suppliers, replace defaults with their numbers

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
