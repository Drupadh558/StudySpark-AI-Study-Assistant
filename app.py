import json
import os
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

st.set_page_config(page_title="StudySpark - AI Study Assistant", page_icon="⚡", layout="centered")

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    st.error("GEMINI_API_KEY not found. Please add it to your .env file.")
    st.stop()

client = genai.Client(api_key=api_key)


def generate_study_material(notes: str, mode: str, count: int) -> dict:
    if mode == "Flashcards":
        prompt = f"""
        Convert the following study notes into {count} clear, concise flashcards.
        Return ONLY valid JSON in this exact format:
        {{
            "flashcards": [
                {{"question": "...", "answer": "..."}}
            ]
        }}

        Study Notes:
        {notes}
        """
    else:
        prompt = f"""
        Convert the following study notes into a {count}-question multiple-choice quiz.
        Each question must have 4 options and 1 correct answer matching one of the options.
        Return ONLY valid JSON in this exact format:
        {{
            "quiz": [
                {{
                    "question": "...",
                    "options": ["Option A", "Option B", "Option C", "Option D"],
                    "answer": "Option A"
                }}
            ]
        }}

        Study Notes:
        {notes}
        """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.3,
        ),
    )
    return json.loads(response.text)


st.header("⚡ StudySpark — AI Study Assistant")
st.write("Turn raw study notes into interactive flashcards and quizzes using the Gemini API.")

input_method = st.radio("Choose input method:", ["Paste Notes", "Upload .txt / .md File"], horizontal=True)

notes_text = ""
if input_method == "Paste Notes":
    notes_text = st.text_area("Paste your study notes here:", height=200, placeholder="Enter your topic notes...")
else:
    uploaded_file = st.file_uploader("Upload a text or markdown file", type=["txt", "md"])
    if uploaded_file is not None:
        notes_text = uploaded_file.read().decode("utf-8")
        st.text_area("File Preview:", notes_text, height=150, disabled=True)

col1, col2 = st.columns(2)
with col1:
    mode = st.selectbox("Select Mode:", ["Flashcards", "Quiz"])
with col2:
    count = st.slider("Number of Items:", min_value=3, max_value=10, value=5)

if st.button("Generate", type="primary", use_container_width=True):
    if not notes_text.strip():
        st.warning("Please enter or upload some study notes first.")
    else:
        with st.spinner(f"Generating {mode.lower()}..."):
            try:
                data = generate_study_material(notes_text, mode, count)
                st.session_state["generated_data"] = data
                st.session_state["mode"] = mode
                st.session_state["quiz_submitted"] = False
            except Exception as e:
                st.error(f"Error generating content: {e}")

if "generated_data" in st.session_state:
    st.divider()
    current_mode = st.session_state["mode"]
    data = st.session_state["generated_data"]

    if current_mode == "Flashcards" and "flashcards" in data:
        st.subheader("📚 Flashcards")
        for idx, card in enumerate(data["flashcards"], start=1):
            with st.expander(f"Card {idx}: {card['question']}"):
                st.write(f"Answer:")

    elif current_mode == "Quiz" and "quiz" in data:
        st.subheader("📝 Interactive Quiz")
        user_answers = {}
        for idx, q in enumerate(data["quiz"], start=1):
            st.write(f"**Q{idx}. {q['question']}**")
            user_answers[idx] = st.radio(
                f"Select an answer for Q{idx}:",
                q["options"],
                key=f"q_{idx}",
                index=None,
                label_visibility="collapsed",
            )

        if st.button("Submit Quiz"):
            score = 0
            st.divider()
            for idx, q in enumerate(data["quiz"], start=1):
                selected = user_answers[idx]
                correct = q["answer"]
                if selected == correct:
                    score += 1
                    st.success(f"Q{idx}: Correct! ({correct})")
                else:
                    st.error(f"Q{idx}: Incorrect. Your answer: {selected or 'None'} | Correct: {correct}")
            st.info(f"**Final Score: {score} / {len(data['quiz'])}**")