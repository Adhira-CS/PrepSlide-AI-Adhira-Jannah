import re
import json
import requests
import streamlit as st

# -----------------------------
# CONFIG
# -----------------------------
base_url = "http://localhost:11434/v1"
api_key = "anything"
model = "phi3:mini"

# -----------------------------
# PAGE CONFIG
# -----------------------------
st.set_page_config(page_title="PrepSlide AI", page_icon="🎤", layout="wide")

# -----------------------------
# STYLING
# -----------------------------
st.markdown("""
<style>
.block-container {
    padding-top: 1.8rem;
    padding-bottom: 1.5rem;
    max-width: 1100px;
}

.card {
    background: #111827;
    border: 1px solid #273244;
    border-radius: 16px;
    padding: 16px;
    margin-top: 10px;
    margin-bottom: 10px;
}

.footer-text {
    text-align: center;
    color: #94a3b8;
    font-size: 0.9rem;
    margin-top: 18px;
}
</style>
""", unsafe_allow_html=True)

# -----------------------------
# HELPERS
# -----------------------------
def clean_json_text(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


def parse_json(text: str):
    text = clean_json_text(text)
    try:
        return json.loads(text)
    except Exception:
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            return json.loads(match.group(0))
        raise ValueError("Could not parse JSON from model response.")


def normalize_item(item):
    if isinstance(item, str):
        return item.strip()

    if isinstance(item, dict):
        for key in ["tip", "description", "point", "text", "question", "line", "content"]:
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()

        parts = []
        for value in item.values():
            if isinstance(value, str) and value.strip():
                parts.append(value.strip())
        if parts:
            return " - ".join(parts)

    return str(item).strip()


def safe_list(data, key):
    value = data.get(key, [])
    if not isinstance(value, list):
        return []

    cleaned = []
    for item in value:
        normalized = normalize_item(item)
        if normalized:
            cleaned.append(normalized)
    return cleaned


def safe_string(data, key, default=""):
    value = data.get(key, default)

    if isinstance(value, str):
        return value.strip() if value.strip() else default

    if isinstance(value, dict):
        normalized = normalize_item(value)
        return normalized if normalized else default

    return default


def call_llm(prompt, max_tokens=220):
    url = base_url.rstrip("/") + "/chat/completions"

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Return only valid JSON. "
                    "No markdown. No code fences. No extra text. "
                    "All list items must be plain strings."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.1,
        "max_tokens": max_tokens
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    response = requests.post(url, headers=headers, json=payload, timeout=90)
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]


# -----------------------------
# AI FUNCTIONS
# -----------------------------
def analyze_core(text, mode, audience, tone):
    prompt = f"""
Return ONLY valid JSON in this exact format:

{{
  "simplified_explanation": ["string", "string"],
  "key_points": ["string", "string", "string"]
}}

Rules:
- simplified_explanation must be very clear and easy to understand
- simplified_explanation should help the presenter explain clearly
- key_points must be meaningful and specific
- key_points should capture the most important ideas from the text
- all list items must be plain strings
- no extra text

Mode: {mode}
Audience: {audience}
Tone: {tone}

Text:
{text[:400]}
"""
    return parse_json(call_llm(prompt, max_tokens=180))


def analyze_delivery(text, mode, audience, tone):
    prompt = f"""
Return ONLY valid JSON in this exact format:

{{
  "presenter_tips": ["string", "string"],
  "opening_line": "string",
  "closing_line": "string",
  "audience_questions": ["string", "string"]
}}

Rules:
- presenter_tips must be practical and actionable
- presenter_tips should help explain ideas in simple words first, then technical words if needed
- opening_line must be one engaging sentence
- closing_line must be one confident sentence
- audience_questions must contain exactly 2 realistic questions
- all list items must be plain strings
- no extra text

Mode: {mode}
Audience: {audience}
Tone: {tone}

Text:
{text[:400]}
"""
    return parse_json(call_llm(prompt, max_tokens=200))


# -----------------------------
# UI
# -----------------------------
st.title("🎤 PrepSlide AI")
st.subheader("Make presentations clearer, smarter, and easier to deliver")
st.caption("AI coach that helps you understand, structure, and present better")

with st.sidebar:
    st.header("Presentation Settings")

    mode = st.selectbox(
        "Presentation Mode",
        ["General Explain", "Pitch", "Teaching", "Viva / Academic"]
    )

    audience = st.selectbox(
        "Audience Level",
        ["Beginner", "Intermediate", "Expert"]
    )

    tone = st.selectbox(
        "Speaking Tone",
        ["Professional", "Confident", "Simple"]
    )

    st.markdown("---")
    st.caption("Keep input short for faster results")

text = st.text_area(
    "Paste presentation text",
    height=240,
    placeholder="Paste your content here..."
)

if st.button("🚀 Analyze Presentation", use_container_width=True):
    if not text.strip():
        st.warning("Paste some text first.")
    else:
        try:
            with st.spinner("Analyzing..."):
                core_result = analyze_core(text, mode, audience, tone)
                delivery_result = analyze_delivery(text, mode, audience, tone)

            simplified = safe_list(core_result, "simplified_explanation")
            key_points = safe_list(core_result, "key_points")
            presenter_tips = safe_list(delivery_result, "presenter_tips")
            opening_line = safe_string(delivery_result, "opening_line", "No opening line generated.")
            closing_line = safe_string(delivery_result, "closing_line", "No closing line generated.")
            questions = safe_list(delivery_result, "audience_questions")

            st.success("Ready to present!")

            tab1, tab2, tab3, tab4 = st.tabs([
                "🧠 Simplified",
                "📌 Key Points",
                "🎯 Presenter Tips",
                "💬 Script"
            ])

            with tab1:
                st.markdown('<div class="card">', unsafe_allow_html=True)
                for item in simplified:
                    st.markdown(f"- {item}")
                st.markdown('</div>', unsafe_allow_html=True)

            with tab2:
                st.markdown('<div class="card">', unsafe_allow_html=True)
                for item in key_points:
                    st.markdown(f"- {item}")
                st.markdown('</div>', unsafe_allow_html=True)

            with tab3:
                st.markdown('<div class="card">', unsafe_allow_html=True)
                for item in presenter_tips:
                    st.markdown(f"- {item}")
                st.markdown('</div>', unsafe_allow_html=True)

            with tab4:
                st.markdown('<div class="card">', unsafe_allow_html=True)

                st.markdown("**🎤 Opening Line**")
                st.write(opening_line)

                st.markdown("**✅ Closing Line**")
                st.write(closing_line)

                st.markdown("**💬 Questions**")
                for q in questions:
                    st.markdown(f"- {q}")

                st.markdown('</div>', unsafe_allow_html=True)

            st.markdown("---")
            st.markdown(
                '<div class="footer-text">PrepSlide AI+ • AI Presentation Coach</div>',
                unsafe_allow_html=True
            )

        except requests.exceptions.Timeout:
            st.error("The model took too long. Try shorter text.")

        except requests.HTTPError as e:
            st.error(f"HTTP error: {e}")
            try:
                st.code(e.response.text)
            except Exception:
                pass

        except Exception as e:
            st.error(f"Something went wrong: {e}")
