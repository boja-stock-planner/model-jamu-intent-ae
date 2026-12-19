"""Demo page. Run with: streamlit run app.py"""
import pandas as pd
import streamlit as st

from predict import CONFIDENCE_THRESHOLD, UNKNOWN_WORD_LIMIT, IntentPredictor


@st.cache_resource
def load_predictor():
    return IntentPredictor()


st.title("Boja - Demo Klasifikasi Intent")
chat = st.text_input("Ketik chat", placeholder="stok kunyit asam sisa brp")

if chat.strip():
    prediction = load_predictor().predict(chat)

    if not prediction.clean_text:
        st.info("Chat kosong setelah preprocessing, coba kalimat lain.")
        st.stop()

    if prediction.source == "model":
        st.success(f"Dijawab model: **{prediction.intent}**")
    else:
        if prediction.unknown_word_ratio >= UNKNOWN_WORD_LIMIT:
            doubt = f"Banyak kata asing ({prediction.unknown_word_ratio:.0%})"
        else:
            doubt = f"Model ragu ({prediction.model_confidence:.0%}, batas {CONFIDENCE_THRESHOLD:.0%})"

        if prediction.source == "llm":
            st.warning(f"{doubt}. Dijawab LLM ({prediction.provider}): **{prediction.intent}**")
        elif prediction.unknown_word_ratio >= UNKNOWN_WORD_LIMIT:
            # The model's guesses are meaningless for words it has never seen, so do not offer them.
            st.error(f"{doubt} dan LLM tidak tersedia. Maaf, aku kurang paham. Coba tulis ulang dengan kata lain.")
        else:
            first, second = prediction.top_choices
            st.error(f"{doubt} dan LLM tidak tersedia. Maksud kamu: **{first[0]}** atau **{second[0]}**?")

    left, right = st.columns(2)
    left.metric("Keyakinan model", f"{prediction.model_confidence:.0%}")
    right.metric("Kata asing", f"{prediction.unknown_word_ratio:.0%}")

    st.write("Setelah preprocessing:")
    st.code(prediction.clean_text, language=None)

    st.write("Peluang tiap intent (model):")
    chart_data = pd.Series(prediction.probabilities, name="peluang").sort_values(ascending=False)
    st.bar_chart(chart_data, horizontal=True)
