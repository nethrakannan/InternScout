
import streamlit as st
import pandas as pd

from src.agent import run_preference_search


# -----------------------------
# PAGE CONFIGURATION
# -----------------------------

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
    "Discover internship opportunities based on "
    "your interests, skills and preferences."
)

st.info(
    "InternScout researches public webpages only. "
    "It never submits applications, sends messages "
    "or makes payments."
)


# -----------------------------
# USER PREFERENCES
# -----------------------------

st.markdown("## 🎯 Tell us what you are looking for")

with st.form("internship_preferences_form"):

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
        "Only show opportunities where no application "
        "or registration fee is required"
    )

    submitted = st.form_submit_button(
        "🔎 Find Matching Internships",
        type="primary",
        use_container_width=True
    )


# -----------------------------
# SEARCH INTERNSHIPS
# -----------------------------

if submitted:

    selected_domain = (
        other_domain.strip()
        if domain == "Other"
        else domain
    )

    if not selected_domain:

        st.warning(
            "Please enter your preferred internship domain."
        )

    else:

        preferences = {
            "domain": selected_domain,
            "skills": skills.strip(),
            "duration": duration,
            "work_mode": work_mode,
            "stipend": stipend,
            "certificate": certificate,
            "experience": experience,
            "no_fee_required": no_fee
        }

        # Use a separate key for storing preferences.
        # Do not use the form's widget key.
        st.session_state["saved_internship_preferences"] = preferences

        try:

            with st.spinner(
                "🔎 Searching public internship webpages..."
            ):

                internships = run_preference_search(
                    preferences
                )

            if internships:

                st.success(
                    f"Found {len(internships)} internship record(s)."
                )

                st.markdown(
                    "### 📋 Internship Research Results"
                )

                results_df = pd.DataFrame(internships)

                st.dataframe(
                    results_df,
                    use_container_width=True,
                    hide_index=True
                )

                csv_file = results_df.to_csv(
                    index=False
                ).encode("utf-8-sig")

                st.download_button(
                    label="📥 Download Internship Results",
                    data=csv_file,
                    file_name="internscout_results.csv",
                    mime="text/csv"
                )

                st.caption(
                    "Please review each original listing. "
                    "Extracted opportunities are not automatically "
                    "verified as genuine or fee-free."
                )

            else:

                st.warning(
                    "No internship records were extracted. "
                    "Try different preferences or search again later."
                )

                st.info(
                    "Some websites may block automated browsing, "
                    "or may not provide structured internship data."
                )

        except Exception as error:

            st.error(
                "Something went wrong during internship research."
            )

            st.caption(
                f"Error details: {error}"
            )


# -----------------------------
# FOOTER
# -----------------------------

st.markdown("---")

st.caption(
    "InternScout | Browser Agent Hackathon 2026"
)
