"""
Mizan Liwa - web app
Run:  streamlit run app.py
"""

import json

import pandas as pd
import requests
import streamlit as st

from mizan import ASSUMPTIONS, CROPS, scenarios

st.set_page_config(page_title="Mizan Liwa | ميزان ليوا", page_icon="⚖️", layout="centered")

st.title("Mizan Liwa  ·  ميزان ليوا")
st.caption("Every drop accounted for. Every kilogram of salt traced.  ·  v0.4")
st.warning("**Research prototype.** Results are estimates from published FAO methods and "
           "assumed values, meant for comparing options. They are not validated for your farm. "
           "Check with an agricultural specialist before changing irrigation.", icon="⚠️")
st.write(
    "Enter a few numbers about your farm. Mizan Liwa works out how much water your farm "
    "takes in (from its wells or from outside), how much salt comes with it each year, "
    "and what changes would reduce both."
)

CROP_NAMES = {"date_palm": "Date palm · نخيل", "tomato": "Tomato · طماطم",
              "cucumber": "Cucumber · خيار", "alfalfa": "Alfalfa · برسيم"}

# ---------------- inputs ----------------
st.subheader("1. Your water · مياهك")
SOURCES = {
    "well": "Well water, used directly (no RO) · بئر مباشرة",
    "ro": "Well water, desalinated with an RO unit · تحلية",
    "tse": "Treated water (TSE) · مياه معالجة",
    "municipal": "Municipal / desalinated supply · مياه البلدية",
}
source = st.radio("Where does your irrigation water come from?", list(SOURCES),
                  format_func=SOURCES.get)

# default salinity per source (illustrative): saline well, TSE ~4,000 ppm, potable supply
DEFAULT_TDS = {"ro": 8000, "well": 5000, "tse": 4000, "municipal": 200}
water_name = "Well water" if source in ("ro", "well") else (
    "TSE" if source == "tse" else "Supply water")
unit = st.radio(f"{water_name} salinity, as", ["TDS (ppm)", "EC (dS/m)"], horizontal=True)
if unit == "EC (dS/m)":
    well_ec = st.number_input(f"{water_name} EC (dS/m)", 0.05, 60.0,
                              round(DEFAULT_TDS[source] / ASSUMPTIONS["tds_per_ec"], 1), 0.1,
                              key=f"ec_{source}",
                              help="From a salinity meter, a lab report or your supplier.")
else:
    tds = st.number_input(f"{water_name} TDS (ppm / mg/L)", 30, 40000, DEFAULT_TDS[source], 100,
                          key=f"tds_{source}",
                          help="From a lab test, your well driller, or your RO or water supplier.")
    well_ec = tds / ASSUMPTIONS["tds_per_ec"]
    st.caption(f"≈ {well_ec:.1f} dS/m")
if source == "tse":
    st.caption("TSE also carries nutrients such as nitrogen, which can help plants. "
               "That isn't modelled yet, only its salt.")

recovery = 0.5
if source == "ro":
    recovery = st.slider("RO recovery (how much of the pumped water comes out clean)",
                         0.3, 0.8, 0.5, 0.05,
                         help="If you don't know, leave it at 50%. Small farm units are often 40-60%.")
    BRINE = {
        "ground": "Released on the ground / in a pit · على الأرض",
        "borewell": "Pumped into another borewell · في بئر آخر",
        "collected": "Collected by a licensed tanker service · يتم جمعه",
        "pond": "Lined evaporation pond · حوض مبطن",
    }
    brine_dest = st.selectbox("Where does your RO brine (reject water) go now?", list(BRINE),
                              format_func=BRINE.get)
else:
    brine_dest = None

st.subheader("2. Your farm · مزرعتك")
crop = st.selectbox("Main crop", list(CROPS.keys()), format_func=lambda c: CROP_NAMES[c])
if crop != "date_palm":
    st.caption("The model is tuned for date palms. Other crops use the same tree-based "
               "layout, so treat their results as rough.")
c1, c2 = st.columns(2)
trees = c1.number_input("Number of palms / plants", 1, 20000, 100, 10)
spacing = c2.number_input("Spacing (m), e.g. 8 for 8×8", 1.0, 15.0, 8.0, 0.5)
irrigation = st.radio("Irrigation type", ["drip", "surface"], horizontal=True,
                      format_func=lambda x: "Drip / bubbler · تنقيط" if x == "drip" else "Flood / basin · غمر")

st.subheader("3. How much you irrigate now · الري الحالي")
mode = st.radio("I know my", ["litres per palm", "daily volume", "pump hours"], horizontal=True)
if mode == "litres per palm":
    lpp = st.number_input("Litres per palm / plant per day", 10.0, 2000.0, 150.0, 10.0,
                          help="Many Al Dhafra palm farms give roughly 100-200 L per palm per day.")
    current = lpp * trees / 1000
    st.caption(f"≈ {current:.1f} m³ per day for {int(trees)} palms")
elif mode == "daily volume":
    current = st.number_input("Water applied per day (m³)", 1.0, 5000.0, 40.0, 1.0)
else:
    h = st.number_input("Irrigation hours per day", 0.5, 24.0, 4.0, 0.5)
    q = st.number_input("Flow delivered to the plants (m³ per hour)", 0.5, 500.0, 10.0, 0.5,
                        help="The water reaching the field. For RO farms, use the clean water "
                             "coming out of the RO (or going into the irrigation line), not the "
                             "well water pumped into the RO.")
    current = h * q
    st.caption(f"≈ {current:.0f} m³ per day")

# ---------------- results ----------------
info, rows = scenarios(well_ec, current, crop, int(trees), spacing ** 2, 0.6,
                       irrigation, source, recovery)
A = rows[0][1]
yr = 365

st.divider()
st.subheader("Your farm's balance · ميزان مزرعتك")

m1, m2 = st.columns(2)
if source in ("ro", "well"):
    m1.metric("Groundwater pumped / year", f"{A['pumped']*yr:,.0f} m³")
    m2.metric("Salt moved / year", f"{A['salt_total']*yr/1000:,.0f} tonnes")
else:
    m1.metric("Water used / year (no groundwater)", f"{A['water_in']*yr:,.0f} m³")
    m2.metric("Salt brought onto the farm / year", f"{A['salt_total']*yr/1000:,.0f} tonnes")
if source == "ro":
    salt_t = A["salt_brine"] * yr / 1000
    st.write(f"Your RO makes about **{A['brine']:.0f} m³ of brine a day** "
             f"(~{A['c_brine']:,.0f} mg/L), carrying **{salt_t:,.0f} tonnes of salt a year**.")
    where = {
        "ground": "That salt builds up in the soil where it's released, and some of it can "
                  "wash down to the groundwater over time.",
        "borewell": "That puts concentrated salt **straight into the aquifer** your farm and your "
                    "neighbours pump from. It's the most direct route for groundwater contamination.",
        "collected": "That salt **leaves your farm**. It isn't destroyed, just transferred to wherever "
                     "the collected brine is treated or disposed of, but it no longer goes into your "
                     "soil or aquifer.",
        "pond": "That salt **stays on your farm, in the pond**. It's kept out of the soil and groundwater "
                "as long as the liner holds, but it has to be managed later.",
    }[brine_dest]
    if brine_dest == "borewell":
        st.error(where)
    elif brine_dest == "ground":
        st.warning(where)
    else:
        st.info(where)

if source == "well":
    st.info(f"**All of this salt stays on your farm**, about {A['salt_field']*yr/1000:,.0f} tonnes "
            "a year. Irrigation washes part of it below the roots, and over the years some of it "
            "can seep back down to the groundwater, so the well slowly gets saltier.")

if info["need"] is None:
    st.error("With this water and irrigation type, this crop can't be kept healthy "
             "without desalination (too much yield loss, or the water needed to wash salt "
             "down is too high). Desalination or a more salt-tolerant crop would be needed.")
else:
    diff = (current - info["need"]) / current
    if diff > 0.05:
        st.success(f"Your crop needs about **{info['need']:.0f} m³/day** on average "
                   f"(including water to wash salt below the roots). You apply {current:.0f}, "
                   f"so you may be able to use up to about **{diff:.0%} less water** "
                   f"(an indicative annual average, not a field-tested prescription).")
    elif diff < -0.05:
        st.warning(f"Your crop may need about **{info['need']:.0f} m³/day** on average, "
                   f"more than the {current:.0f} you apply. Check for stress or salt build-up.")
    else:
        st.info(f"Your irrigation ({current:.0f} m³/day) is close to the crop's average need "
                f"({info['need']:.0f} m³/day).")

if info["yield_loss"] > 1:
    st.warning(f"At this water salinity, expect very roughly **{info['yield_loss']:.0f}% yield loss** "
               "(FAO guidelines).")

# ---------------- practical guidance ----------------
st.subheader("What you can do · ماذا يمكنك أن تفعل")
tips = []
if info["need"] is not None:
    over = (current - info["need"]) / current
    if over > 0.05:
        tips.append("**You may be using more water than the crop needs.** The estimate is an annual "
                    "average, so don't cut by the full amount at once. Reduce gradually, keep enough "
                    "water to wash salt below the roots, water more in summer, and watch the plants "
                    "and soil. Check the change with an agronomist.")
else:
    tips.append("**This water is too salty for this crop on its own.** Treated water, RO, or a more "
                "salt-tolerant crop would be needed. Ask an agronomist before planting.")
if source == "ro":
    tips.append({
        "borewell": "**Stop putting brine into a borewell.** It sends concentrated salt straight into "
                    "the groundwater you and your neighbours depend on. Ask ADAFSA or a licensed "
                    "waste provider whether brine collection is available for your farm, or look at "
                    "a lined pond (see the brine guide below).",
        "ground": "**Don't keep releasing brine on the same patch of ground.** Salt builds up and can "
                  "reach the groundwater. Ask ADAFSA or a licensed provider about collection, or see "
                  "the brine guide below.",
        "collected": "**Keep using a licensed collection service.** It keeps the salt off your farm "
                     "and out of your aquifer.",
        "pond": "**Check the pond liner regularly** and plan how the dried salt will be removed.",
    }[brine_dest])
    tips.append("**Don't desalinate more than you need.** Every extra litre of RO water also makes "
                "extra brine.")
    tips.append("Using brine on salt-tolerant plants is possible on some farms, but **only with "
                "expert advice** (e.g. ICBA), because the salt still goes into the soil.")
if source == "well":
    tips.append("**Keep the salt moving below the roots.** With salty water, part of each "
                "irrigation has to wash salt down. White crusts on the soil or burnt leaf tips "
                "are warning signs. Ask an agronomist before changing how much you water.")
    tips.append("**Drip or bubblers and a layer of mulch** cut evaporation from the soil surface, "
                "which is where salt collects.")
    tips.append("**If you have more than one well, test each one.** Salinity can differ a lot "
                "between wells; keep the least salty water for young palms and offshoots.")
if source == "tse":
    tips.append("**Check your TSE salinity** with the supplier. If it's high, young plants and "
                "vegetables suffer first.")
tips.append("**Measure your water salinity a few times a year** with a simple EC/TDS meter. "
            "It changes over time, and it decides what your crop can take.")
tips.append("**Young plants are much more salt-sensitive** than mature palms. Give them the "
            "best water you have.")
for t in tips:
    st.markdown(f"- {t}")
st.caption("General guidance based on FAO methods and advice from UAE farming experts who "
           "tested this tool. For your farm, talk to an agronomist or ADAFSA's agricultural "
           "extension services.")

# table
DEST_SHORT = {"ground": "ground (current)", "borewell": "borewell (current)",
              "collected": "collected, off farm (current)", "pond": "lined pond (current)", None: "-"}
table = []
for name, r, pond, note in rows:
    if r is None:
        table.append({"Option": name, "Water taken in m³/yr": None, "Water salinity dS/m": None,
                      "Salt in brine t/yr": None, "Brine salt goes to": None,
                      "Salt into field t/yr": None,
                      "Total salt moved t/yr": None, "Change in water use": note})
        continue
    table.append({
        "Option": name,
        "Water taken in m³/yr": round(r["water_in"] * yr),
        "Water salinity dS/m": round(r["ecw"], 1),
        "Salt in brine t/yr": round(r["salt_brine"] * yr / 1000),
        "Brine salt goes to": ("-" if r["brine"] == 0 else
                               "lined pond (stored)" if pond else DEST_SHORT[brine_dest]),
        "Salt into field t/yr": round(r["salt_field"] * yr / 1000),
        "Total salt moved t/yr": round(r["salt_total"] * yr / 1000),
        "Change in water use": f"{(r['water_in'] - A['water_in']) / A['water_in']:+.0%}",
    })
df = pd.DataFrame(table)

st.subheader("What each option changes")
st.dataframe(df, hide_index=True, width="stretch")
if source == "ro":
    st.caption("Options B to D are calculated scenarios to compare, not irrigation schedules. "
               "With salty water, more irrigation also delivers more salt to the field. "
               "Salt is never lost in this table: in D the brine salt is stored in the pond.")
else:
    st.caption("Option B is a calculated scenario to compare, not an irrigation schedule. "
               "With salty water, more irrigation also delivers more salt to the field. "
               "Options with blending and a brine pond only apply to RO farms.")

chart = df.dropna(subset=["Water taken in m³/yr"]).set_index("Option")[["Water taken in m³/yr"]]
st.bar_chart(chart, horizontal=True)

with st.expander("What do the options mean?"):
    st.markdown(
        "- **A, current practice:** what you do today.\n"
        "- **B, estimated crop need:** a calculated scenario (not a schedule) matching water to what "
        "the crop is estimated to use "
        "(weather × crop), plus the extra needed to wash salt below the roots.\n"
        "- **C, blend raw well water:** mix some untreated well water into the RO water, "
        "only up to what the crop tolerates. Less RO water means less brine, but the salt "
        "in that raw water goes onto the field instead.\n"
        "- **D, lined pond:** brine goes into a lined pond instead of onto the ground. "
        "The salt is kept out of the soil, but stays in the pond and needs managing later.\n"
        "- **Brine collection** (by a licensed provider, where available) isn't a separate row: it moves the "
        "brine salt off the farm rather than removing it. Choose it above as where your brine goes.\n"
        "- For **TSE or municipal water**, no groundwater is pumped and options C and D don't apply. "
        "The salt in that water still ends up in your soil."
    )
    if "pond_m2" in info:
        st.caption(f"Pond size for option D: ~{info['pond_m2']:,.0f} m² "
                   f"(liner price is a placeholder, ~AED {ASSUMPTIONS['liner_aed_m2']}/m²).")

with st.expander("Brine management guide · دليل إدارة المياه المالحة"):
    st.markdown(
        "Salt can't be destroyed. Every option below either **makes less brine**, "
        "**moves** the salt somewhere else, **concentrates** it into a smaller volume, or "
        "**turns it into a product**. Knowing which one you are doing is the first step.\n\n"
        "These are options to understand and discuss with an agronomist or water engineer, "
        "not recommendations for your farm."
    )
    guide_rows = [
        ("Make less brine: irrigate to need, desalinate only what the crop needs",
         "Less brine and less pumping, at little or no cost", "Reduces salt at source",
         "Doesn't deal with brine already produced; crop health and leaching still matter",
         "Low", "Crop, season, current watering, soil"),
        ("Collection by a licensed provider",
         "Brine leaves the farm, no local discharge", "Transfers salt elsewhere",
         "Availability varies; ask ADAFSA or the provider. Ongoing cost and tanker access",
         "Low to medium, ongoing", "Brine volume, location, access road"),
        ("Lined evaporation pond",
         "Water evaporates, salt stays in the pond", "Concentrates and stores salt on the farm",
         "Needs land and a good liner; dried salt must be removed later; leaks pollute",
         "Medium (land and liner)", "Brine volume, evaporation rate, space"),
        ("Second-stage RO / higher recovery",
         "Recovers more clean water from the same pumping", "Concentrates salt into less brine",
         "Stronger brine is harder to handle; scaling and energy costs rise",
         "Medium to high", "Water chemistry, membrane limits"),
        ("Halophytes (e.g. Salicornia) or fish, then halophytes",
         "Productive reuse; ICBA has piloted this with Abu Dhabi farms", "Reuses water, salt still goes to soil",
         "Needs suitable brine chemistry, land and know-how; soil salinity must be managed",
         "Medium", "Brine salinity and chemistry, land, market"),
        ("Salt / mineral recovery",
         "Turns salt into a product", "Removes salt as a product",
         "Small farm volumes rarely make it economic yet",
         "High", "Brine composition, volume, buyers"),
        ("Zero liquid discharge (ZLD)",
         "Recovers almost all water, leaves dry salt", "Removes liquid brine, dry salt remains",
         "High energy and capital cost; usually for large plants",
         "Very high", "Volume, energy, budget"),
    ]
    st.dataframe(
        pd.DataFrame(guide_rows, columns=["Option", "What it achieves", "What happens to the salt",
                                          "Limitations", "Relative cost", "What you need to know first"]),
        hide_index=True, width="stretch")
    st.caption(
        "Sources: ICBA, inland modular farms project (brine reuse for fish and Salicornia); "
        "Agricultural Water Management 289 (2023), Salicornia irrigated with RO brine in Abu Dhabi; "
        "FAO Irrigation & Drainage Paper 29 for salinity and leaching. Cost levels are rough, relative "
        "guides only. Expert input from the UAE farming professionals who tested this tool."
    )

with st.expander("Assumptions and limits"):
    st.markdown(
        f"- Crop water need uses an annual average reference ET of {ASSUMPTIONS['et0_mm_yr']} mm/yr "
        "(no summer/winter difference yet), Kc 0.95 for date palm, efficiency 90% for drip and 60% for flood.\n"
        "- Salinity limits and leaching from FAO Irrigation & Drainage Paper 29.\n"
        "- EC→TDS factor 670, RO salt rejection 98%.\n"
        "- These are estimates to compare options, not exact predictions for your farm.\n"
        "- The palm water estimate still needs calibrating. UAE field studies (Al-Muaini et al. 2019) "
        "measured mid-summer use of up to ~190 L/day per palm at 5 dS/m and ~130 L/day at 15 dS/m. "
        "See the README for details."
    )


# ---------------- feedback ----------------
st.divider()
st.subheader("Tried it? Tell us what you think · رأيك")
st.write("Your answers and the numbers you entered above are saved privately so we can "
         "improve the tool. No name needed.")


def send_feedback(answers):
    """Send one response to the Google Form set up in Streamlit secrets.
    Returns True if Google accepted it."""
    try:
        cfg = st.secrets["feedback"]
    except Exception:  # no secrets set up (e.g. running locally)
        return False
    url, fields = cfg.get("form_url"), cfg.get("fields", {})
    if not url or not fields:
        return False
    data = {fields[k]: v for k, v in answers.items() if k in fields}
    try:
        r = requests.post(url, data=data, timeout=10)
        return r.status_code == 200
    except requests.RequestException:
        return False


with st.form("feedback"):
    role = st.text_input("Your role (e.g. farm owner, RO technician, agricultural engineer)")
    relation = st.text_input("How do you relate to farm water? (optional)",
                             placeholder="e.g. run a 200-palm farm in Liwa with an RO unit")
    real = st.radio("The numbers you entered above were",
                    ["Real numbers from a farm", "Approximate / from memory", "Just trying it out"])
    q1 = st.text_area("1. Was it easy to use? Anything confusing?", height=70)
    q2 = st.text_area("2. Do the results look realistic for UAE farms?", height=70)
    q3 = st.text_area("3. Would any of the options change what a farm actually does?", height=70)
    q4 = st.text_area("4. What's missing that would make it useful in practice?", height=70)
    q5 = st.radio("5. Would you recommend it to a farm owner?", ["Yes", "Maybe", "No"], horizontal=True)
    consent = st.checkbox("I agree that my answers and the farm numbers above can be stored "
                          "and used (without my name) to improve Mizan Liwa and in research.")
    sent = st.form_submit_button("Send feedback")

if sent:
    if not consent:
        st.warning("Please tick the consent box so we can save your feedback.")
    elif not role.strip():
        st.warning("Please add your role so we know who tried it.")
    else:
        farm = {
            "source": source, "water_ec_dSm": round(well_ec, 2), "recovery": recovery,
            "brine_destination": brine_dest,
            "crop": crop, "trees": int(trees), "spacing_m": spacing,
            "irrigation": irrigation, "current_m3_day": round(current, 1),
            "need_m3_day": None if info["need"] is None else round(info["need"], 1),
            "pumped_m3_yr": round(A["pumped"] * yr),
            "water_in_m3_yr": round(A["water_in"] * yr),
            "salt_t_yr": round(A["salt_total"] * yr / 1000, 1),
            "yield_loss_pct": round(info["yield_loss"]),
        }
        ok = send_feedback({
            "role": role, "relation": relation, "data_type": real,
            "q1": q1, "q2": q2, "q3": q3, "q4": q4, "q5": q5,
            "contact": "", "farm_data": json.dumps(farm),
        })
        if ok:
            st.success("Thank you! Your feedback has been saved. شكراً جزيلاً")
        else:
            st.error("Sorry, saving didn't work just now. Could you send your answers to "
                     "jesnajamal.research@gmail.com instead? Thank you!")

st.divider()
st.caption("Mizan Liwa · Tatweer Hackathon 2026 · Track 1: Environment · "
           "github.com/jesnajamal/mizan-liwa")
