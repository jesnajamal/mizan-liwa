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
st.caption("Every drop accounted for. Every kilogram of salt traced.  ·  v0.3")
st.warning("**Research prototype.** Results are estimates from published FAO methods and "
           "assumed values, meant for comparing options. They are not validated for your farm. "
           "Check with an agricultural specialist before changing irrigation.", icon="⚠️")
st.write(
    "Enter a few numbers about your farm. Mizan Liwa works out how much groundwater "
    "your farm pumps and how much salt it moves around each year, and what changes "
    "would reduce both."
)

CROP_NAMES = {"date_palm": "Date palm · نخيل", "tomato": "Tomato · طماطم",
              "cucumber": "Cucumber · خيار", "alfalfa": "Alfalfa · برسيم"}

# ---------------- inputs ----------------
st.subheader("1. Your water · مياهك")
source = st.radio(
    "Where does your irrigation water come from?",
    ["ro", "well"],
    format_func=lambda x: "Well water, desalinated with an RO unit · تحلية"
    if x == "ro" else "Well water, used directly (no RO) · بئر مباشرة",
)

unit = st.radio("Well water salinity, as", ["EC (dS/m)", "TDS (ppm)"], horizontal=True)
if unit == "EC (dS/m)":
    well_ec = st.number_input("Well water EC (dS/m)", 0.5, 60.0, 12.0, 0.5,
                              help="From a salinity meter or a lab report. Typical Liwa wells range widely.")
else:
    tds = st.number_input("Well water TDS (ppm / mg/L)", 300, 40000, 8000, 100)
    well_ec = tds / ASSUMPTIONS["tds_per_ec"]
    st.caption(f"≈ {well_ec:.1f} dS/m")

recovery = 0.5
if source == "ro":
    recovery = st.slider("RO recovery (how much of the pumped water comes out clean)",
                         0.3, 0.8, 0.5, 0.05,
                         help="If you don't know, leave it at 50%. Small farm units are often 40-60%.")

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
mode = st.radio("I know my", ["daily volume", "pump hours"], horizontal=True)
if mode == "daily volume":
    current = st.number_input("Water applied per day (m³)", 1.0, 5000.0, 40.0, 1.0)
else:
    h = st.number_input("Pump / irrigation hours per day", 0.5, 24.0, 4.0, 0.5)
    q = st.number_input("Flow rate (m³ per hour)", 0.5, 500.0, 10.0, 0.5,
                        help="On the pump plate, the meter, or ask your RO / pump supplier.")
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
m1.metric("Groundwater pumped / year", f"{A['pumped']*yr:,.0f} m³")
m2.metric("Salt moved / year", f"{A['salt_total']*yr/1000:,.0f} tonnes")
if source == "ro":
    st.write(f"Your RO makes about **{A['brine']:.0f} m³ of brine a day** "
             f"(~{A['c_brine']:,.0f} mg/L). If it goes on the ground, that's "
             f"**{A['salt_brine']*yr/1000:,.0f} tonnes of salt a year** in one spot.")

if info["need"] is None:
    st.error("With this well water and irrigation type, this crop can't be kept healthy "
             "without desalination (too much yield loss, or the water needed to wash salt "
             "down is too high). Desalination or a more salt-tolerant crop would be needed.")
else:
    diff = (current - info["need"]) / current
    if diff > 0.05:
        st.success(f"Your crop needs about **{info['need']:.0f} m³/day** on average "
                   f"(including water to wash salt below the roots). You apply {current:.0f}, "
                   f"so you could potentially use about **{diff:.0%} less water**.")
    elif diff < -0.05:
        st.warning(f"Your crop may need about **{info['need']:.0f} m³/day** on average, "
                   f"more than the {current:.0f} you apply. Check for stress or salt build-up.")
    else:
        st.info(f"Your irrigation ({current:.0f} m³/day) is close to the crop's average need "
                f"({info['need']:.0f} m³/day).")

if info["yield_loss"] > 1:
    st.warning(f"At this water salinity, expect very roughly **{info['yield_loss']:.0f}% yield loss** "
               "(FAO guidelines).")

# table
table = []
for name, r, pond, note in rows:
    if r is None:
        table.append({"Option": name, "Pumped m³/yr": None, "Water salinity dS/m": None,
                      "Salt at brine spot t/yr": None, "Salt into field t/yr": None,
                      "Total salt moved t/yr": None, "Change in pumping": note})
        continue
    table.append({
        "Option": name,
        "Pumped m³/yr": round(r["pumped"] * yr),
        "Water salinity dS/m": round(r["ecw"], 1),
        "Salt at brine spot t/yr": 0 if pond else round(r["salt_brine"] * yr / 1000),
        "Salt into field t/yr": round(r["salt_field"] * yr / 1000),
        "Total salt moved t/yr": round(r["salt_total"] * yr / 1000),
        "Change in pumping": f"{(r['pumped'] - A['pumped']) / A['pumped']:+.0%}",
    })
df = pd.DataFrame(table)

st.subheader("What each option changes")
st.dataframe(df, hide_index=True, width="stretch")

chart = df.dropna(subset=["Pumped m³/yr"]).set_index("Option")[["Pumped m³/yr"]]
st.bar_chart(chart, horizontal=True)

with st.expander("What do the options mean?"):
    st.markdown(
        "- **A, current practice:** what you do today.\n"
        "- **B, irrigate to crop need:** water matched to what the crop actually uses "
        "(weather × crop), plus the extra needed to wash salt below the roots.\n"
        "- **C, blend raw well water:** mix some untreated well water into the RO water, "
        "only up to what the crop tolerates. Less RO water means less brine, but the salt "
        "in that raw water goes onto the field instead.\n"
        "- **D, lined pond:** brine goes into a lined pond instead of onto the ground. "
        "The salt is kept out of the soil, but stays in the pond and needs managing later."
    )
    if "pond_m2" in info:
        st.caption(f"Pond size for option D: ~{info['pond_m2']:,.0f} m² "
                   f"(liner price is a placeholder, ~AED {ASSUMPTIONS['liner_aed_m2']}/m²).")

with st.expander("Assumptions and limits"):
    st.markdown(
        f"- Crop water need uses an annual average reference ET of {ASSUMPTIONS['et0_mm_yr']} mm/yr "
        "(no summer/winter difference yet), Kc 0.95 for date palm, efficiency 90% for drip and 60% for flood.\n"
        "- Salinity limits and leaching from FAO Irrigation & Drainage Paper 29.\n"
        "- EC→TDS factor 670, RO salt rejection 98%.\n"
        "- These are estimates to compare options, not exact predictions for your farm."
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
    contact = st.text_input("Email or phone, if you're happy to be contacted (optional)")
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
            "source": source, "well_ec_dSm": round(well_ec, 2), "recovery": recovery,
            "crop": crop, "trees": int(trees), "spacing_m": spacing,
            "irrigation": irrigation, "current_m3_day": round(current, 1),
            "need_m3_day": None if info["need"] is None else round(info["need"], 1),
            "pumped_m3_yr": round(A["pumped"] * yr),
            "salt_t_yr": round(A["salt_total"] * yr / 1000, 1),
            "yield_loss_pct": round(info["yield_loss"]),
        }
        ok = send_feedback({
            "role": role, "relation": relation, "data_type": real,
            "q1": q1, "q2": q2, "q3": q3, "q4": q4, "q5": q5,
            "contact": contact, "farm_data": json.dumps(farm),
        })
        if ok:
            st.success("Thank you! Your feedback has been saved. شكراً جزيلاً")
        else:
            st.error("Sorry, saving didn't work just now. Could you send your answers to "
                     "jesnajamal.research@gmail.com instead? Thank you!")

st.divider()
st.caption("Mizan Liwa · Tatweer Hackathon 2026 · Track 1: Environment · "
           "github.com/jesnajamal/mizan-liwa")
