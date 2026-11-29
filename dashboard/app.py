
import streamlit as st
import pandas as pd

from src.agent import run_preference_search, run_agent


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
    "Discover internship opportunities by researching "
    "selected public internship websites or webpages you provide."
)

st.info(
    "InternScout researches public webpages only. "
    "It never submits applications, sends messages, "
    "creates accounts or makes payments."
)


# -----------------------------
# RESEARCH MODE
# -----------------------------

st.markdown("## 🔍 Choose your research method")

research_mode = st.radio(
    "How would you like to find internships?",
    [
        "Automatic Research",
        "Paste Internship URLs"
    ],
    horizontal=True
)


# -----------------------------
# RESULTS DISPLAY
# -----------------------------

def display_results(internships):

    if internships:

        st.success(
            f"Found {len(internships)} internship record(s)."
        )

        st.markdown("### 📋 Internship Research Results")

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
            "Review each original listing carefully. "
            "Extracted opportunities are not automatically "
            "verified as genuine or fee-free."
        )

    else:

        st.warning(
            "No internship records were extracted."
        )

        st.info(
            "Some websites may block automated browsing, "
            "or may not provide structured internship data. "
            "Try another public webpage."
        )


# -----------------------------
# AUTOMATIC RESEARCH
# -----------------------------

if research_mode == "Automatic Research":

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

        other_domain = st.text_input(
            "Enter your preferred domain",
            disabled=(domain != "Other")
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

            st.session_state[
                "saved_internship_preferences"
            ] = preferences

            try:

                with st.spinner(
                    "🔎 Researching selected public internship websites..."
                ):

                    internships = run_preference_search(
                        preferences
                    )

                display_results(internships)

            except Exception as error:

                st.error(
                    "Something went wrong during internship research."
                )

                st.caption(f"Error details: {error}")


# -----------------------------
# USER-PASTED URL RESEARCH
# -----------------------------

else:

    st.markdown("## 🔗 Research your own internship webpages")

    st.write(
        "Paste public internship webpage URLs below. "
        "Enter one URL per line."
    )

    with st.form("custom_urls_form"):

        pasted_urls = st.text_area(
            "Public internship URLs",
            placeholder=(
                "https://example.com/internship-1\n"
                "https://example.com/internship-2"
            ),
            height=150
        )

        url_submitted = st.form_submit_button(
            "🔎 Research These URLs",
            type="primary",
            use_container_width=True
        )

    if url_submitted:

        if not pasted_urls.strip():

            st.warning(
                "Please paste at least one public webpage URL."
            )

        else:

            try:

                with st.spinner(
                    "🔎 Opening and researching your webpages..."
                ):

                    internships = run_agent(pasted_urls)

                display_results(internships)

            except Exception as error:

                st.error(
                    "Something went wrong while researching the URLs."
                )

                st.caption(f"Error details: {error}")


# -----------------------------
# FOOTER
# -----------------------------

st.markdown("---")

st.caption(
    "InternScout | Browser Agent Hackathon 2026"
)
