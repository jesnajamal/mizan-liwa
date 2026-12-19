# Expert consultation 03

**Date:** 19 Dec 2026
**Who:** Agriculture engineer working with farms in Al Dhafra. Introduced by the first expert I consulted (consultation 01).
**How:** phone call (written up from my notes), then he used the app himself and sent the in-app feedback form
the same day (see `testing/tester3_19dec.md`).

These are his observations from field experience, not measured data.

## What he said

**Water sources**
- All the palm farms he knows use borewell water. Only hydroponic farms use RO.
- Most farms have one or two borewells at most, and the water is very saline, "around 13,000". When he used the app he entered his farm's water as 18.66 dS/m, about 12,500 ppm, so this is ppm TDS.
- Water is getting scarce: now there's often hardly one working borewell.

**Palm water use**
- Normally 300-400 L per palm per day in summer, about 150 L in winter.
- An automatic irrigation timer can save water.

**Yield and salinity**
- Healthy palms give 30-40 kg each (after waste). (To confirm: yearly yield per palm.)
- After long use of saline water, most palms have dropped to 15-25 kg.
- Insects are the other big problem, especially stem and stalk borers.

**Brine and other uses**
- Saline brine could be used for saline fish farming, but farmers would need help with marketing.
- An organic dates project was started but stopped: it was costly and didn't get a good price.
- He is now working on a project to grow millets with saline water.

## What this means for Mizan Liwa

1. **Direct well water is the main case.** This matches the v0.4 change: well water used directly is the default.
2. **Palm water use.** His seasonal figures (300-400 L summer, 150 L winter) are close to the model's
   estimate (about 330 L/day for the example farm). The model's figure is an annual average, so it is
   probably still on the high side for winter. Seasonal ET0 is in the next steps.
3. **Yield loss at high salinity.** For his farm (about 12,500 ppm, 18.66 dS/m) the FAO yield model gives
   86% loss. He reports palms dropping from 30-40 kg to 15-25 kg, roughly 40-60%. This doesn't prove the FAO
   model wrong (other factors such as pests also affect yield), but it shows the FAO-based estimates need
   local calibration. The app now says so next to that warning.
4. **Irrigation timer** added as a practical tip.
5. **Fish farming with brine** is already in the brine guide; his point about marketing support is noted.
6. **Salt-tolerant crops** such as millets are added to the next steps.
