"""Halaman demo. Jalankan dengan: streamlit run app.py"""
import pandas as pd
import streamlit as st

from predict import BATAS_KEYAKINAN, PenebakIntent


@st.cache_resource
def siapkan_penebak():
    return PenebakIntent()


st.title("Boja - Demo Klasifikasi Intent")
chat = st.text_input("Ketik chat", placeholder="stok kunyit asam sisa brp")

if chat.strip():
    hasil = siapkan_penebak().tebak(chat)

    if not hasil.teks_bersih:
        st.info("Chat kosong setelah preprocessing, coba kalimat lain.")
        st.stop()

    kolom_intent, kolom_keyakinan = st.columns(2)
    kolom_intent.metric("Intent", hasil.intent)
    kolom_keyakinan.metric("Keyakinan", f"{hasil.keyakinan:.0%}")

    if hasil.yakin:
        st.success("Model yakin, tebakan dipakai.")
    else:
        st.warning(f"Di bawah {BATAS_KEYAKINAN:.0%}, nanti diteruskan ke Gemini.")

    st.write("Setelah preprocessing:")
    st.code(hasil.teks_bersih, language=None)

    st.write("Peluang tiap intent:")
    tabel_peluang = pd.Series(hasil.peluang_per_intent, name="peluang").sort_values(ascending=False)
    st.bar_chart(tabel_peluang, horizontal=True)
