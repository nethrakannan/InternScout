
import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="InternScout",
    page_icon="🔎",
    layout="wide"
)

# -----------------------------
# HEADER
# -----------------------------

st.title("🔎 InternScout")
st.subheader("Your Internship Research Assistant")

st.write(
    "Find internship opportunities that match "
    "your interests, skills and preferences."
)

st.info(
    "Tell us what kind of internship you are looking for. "
    "InternScout is designed to research public webpages only."
)

# -----------------------------
# USER PREFERENCES
# -----------------------------

st.markdown("## 🎯 Tell us what you are looking for")

with st.form("internship_preferences"):

    domain = st.selectbox(
        "1. Internship domain",
        [
            "Full Stack Development",
            "Web Development",
            "Python Development",
            "Data Science",
            "Data Analytics",
            "Artificial Intelligence",
            "Machine Learning",
            "Cyber Security",
            "UI/UX Design",
            "Other"
        ]
    )

    other_domain = ""

    if domain == "Other":
        other_domain = st.text_input(
            "Enter your preferred domain"
        )

    skills = st.text_input(
        "2. Preferred skills",
        placeholder="Example: Python, HTML, CSS, SQL"
    )

    duration = st.selectbox(
        "3. Preferred duration",
        [
            "Any duration",
            "1 month",
            "2 months",
            "3 months",
            "6 months"
        ]
    )

    work_mode = st.selectbox(
        "4. Preferred work mode",
        [
            "Any mode",
            "Remote / Online",
            "On-site",
            "Hybrid"
        ]
    )

    stipend = st.selectbox(
        "5. Stipend preference",
        [
            "Any stipend",
            "Paid internship",
            "Unpaid internship",
            "Minimum ₹5,000 per month",
            "Minimum ₹10,000 per month"
        ]
    )

    certificate = st.selectbox(
        "6. Certificate preference",
        [
            "Any",
            "Certificate required",
            "Certificate preferred"
        ]
    )

    experience = st.selectbox(
        "7. Experience level",
        [
            "Beginner / Fresher",
            "Intermediate",
            "Experienced"
        ]
    )

    no_fee = st.checkbox(
        "Only show opportunities where no application or registration fee is required"
    )

    submitted = st.form_submit_button(
        "🔎 Find Matching Internships",
        type="primary",
        use_container_width=True
    )

# -----------------------------
# HANDLE SUBMISSION
# -----------------------------

if submitted:

    selected_domain = (
        other_domain.strip()
        if domain == "Other"
        else domain
    )

    if not selected_domain:
        st.warning("Please enter your preferred internship domain.")

    else:

        preferences = {
            "domain": selected_domain,
            "skills": skills.strip() or "Not specified",
            "duration": duration,
            "work_mode": work_mode,
            "stipend": stipend,
            "certificate": certificate,
            "experience": experience,
            "no_fee_required": no_fee
        }

        st.session_state["internship_preferences"] = preferences

        st.success("Your internship preferences have been saved!")

        st.markdown("### Your Selected Preferences")

        st.dataframe(
            pd.DataFrame(
                [
                    {"Preference": key.replace("_", " ").title(),
                     "Your Choice": str(value)}
                    for key, value in preferences.items()
                ]
            ),
            use_container_width=True,
            hide_index=True
        )

        st.warning(
            "Preference form is ready. Automatic website discovery "
            "and internship searching have not been connected yet. "
            "No internship results have been verified or found by this form."
        )

# -----------------------------
# FOOTER
# -----------------------------

st.markdown("---")

st.caption(
    "InternScout | Browser Agent Hackathon 2026"
)
