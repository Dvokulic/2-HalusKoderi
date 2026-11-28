"""Webové demo konzília.   Spustenie:  streamlit run app.py"""

import json

import streamlit as st

from konzilium.llm import LLM
from konzilium.pipeline import baseline, konzilium, pripady

st.set_page_config(page_title="Dr. House – AI konzílium", page_icon="🩺", layout="wide")
st.title("🩺 Dr. House – AI konzílium")
st.caption("Diagnostik navrhne hypotézy · Detektív hľadá prepojenia v dátach · "
           "Skeptik útočí na prvý dojem · Rozhodca zostaví reťaz dôkazov")

llm = LLM()
if llm.mock:
    st.warning("MOCK režim: chýba LLM_API_KEY v .env, odpovede sú vymyslené.")

vsetky = pripady()
with st.sidebar:
    st.header("Prípad")
    volba = st.selectbox("Vyber prípad", vsetky, format_func=lambda p: f"[{p['domena']}] {p['nazov']}")
    nahrany = st.file_uploader("…alebo nahraj vlastný JSON", type="json")
    if nahrany:
        volba = json.load(nahrany)
    porovnat = st.checkbox("Porovnať s jedným modelom (baseline)", value=True)
    ukaz_pravdu = st.checkbox("Ukázať skutočnú príčinu (len na demo)")

st.subheader(volba["nazov"])
st.write(volba["symptomy"])
with st.expander(f"Zdroje dát ({len(volba['zdroje'])})"):
    for z in volba["zdroje"]:
        st.markdown(f"**{z['id']}** · {z['nazov']}: {z['popis']}")

IKONY = {"diagnostik": "🧑‍⚕️ Diagnostik", "detektiv": "🔎 Detektív",
         "skeptik": "😈 Skeptik", "rozhodca": "⚖️ Rozhodca"}

if st.button("Spustiť konzílium", type="primary"):
    priebeh = st.container()

    def on_event(krok, data):
        with priebeh:
            if krok == "kolo":
                st.markdown(f"---\n**Kolo {data['kolo']}** · čítam zdroje: `{', '.join(data['citam'])}`")
                return
            with st.expander(IKONY.get(krok, krok), expanded=krok != "detektiv"):
                if krok == "diagnostik":
                    for h in data.get("hypotezy", []):
                        st.markdown(f"- **{h.get('id')}** {h.get('popis')} "
                                    f"({int(float(h.get('pravdepodobnost', 0)) * 100)} %)")
                elif krok == "detektiv":
                    for f in data.get("fakty", []):
                        st.markdown(f"- {f.get('fakt')} `[{f.get('zdroj')}]`")
                    for p in data.get("prepojenia", []):
                        st.info(f"🔗 {p}")
                    if data.get("nova_hypoteza"):
                        st.success(f"Nová hypotéza: {data['nova_hypoteza']}")
                elif krok == "skeptik":
                    for n in data.get("namietky", []):
                        st.markdown(f"- ❗ **{n.get('hypoteza')}**: {n.get('namietka')} `[{n.get('zdroj')}]`")
                    if data.get("vyvratene"):
                        st.markdown(f"Vyvrátené: **{', '.join(data['vyvratene'])}**")
                else:
                    st.json(data)

    with st.spinner("Konzílium rokuje…"):
        vysledok = konzilium(volba, llm, on_event)

    v = vysledok["verdikt"]
    st.markdown("## ⚖️ Verdikt")
    st.success(f"**{v.get('pricina')}**  \nIstota: {int(float(v.get('istota', 0)) * 100)} %")
    st.markdown("### Reťaz dôkazov")
    for k in v.get("retaz_dokazov", []):
        st.markdown(f"{k.get('krok')}. {k.get('dokaz')} `[{k.get('zdroj')}]`")
    st.markdown("### Prečo nie ostatné hypotézy")
    for z in v.get("zamietnute", []):
        st.markdown(f"- ~~{z.get('hypoteza')}~~: {z.get('preco')}")
    st.markdown(f"**Odporúčanie:** {v.get('odporucanie')}")

    if porovnat:
        with st.spinner("Pýtam sa jedného modelu…"):
            b = baseline(volba, llm)
        st.markdown("## 🤖 Jeden model (baseline)")
        st.warning(f"{b.get('pricina')}  \n{b.get('zdovodnenie', '')}")

    if ukaz_pravdu and "pravda" in volba:
        st.markdown("## 🎯 Skutočná príčina")
        st.info(volba["pravda"]["pricina"])
        st.caption(f"Falošná stopa: {volba['pravda'].get('falosna_stopa')}")
