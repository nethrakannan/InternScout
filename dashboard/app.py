
import streamlit as st
import pandas as pd

from src.agent import (
    run_agent,
    run_preference_search
)


st.set_page_config(
    page_title="InternScout",
    page_icon="🔎",
    layout="wide"
)


# -------------------------------
# PAGE HEADER
# -------------------------------

st.title("🔎 InternScout")

st.subheader("Your Internship Research Assistant")

st.write(
    "Find internship opportunities by researching "
    "public internship webpages."
)

st.info(
    "InternScout researches public webpages only. "
    "It does not submit applications, make payments, "
    "or bypass website restrictions."
)


# -------------------------------
# DISPLAY RESULTS
# -------------------------------

def display_results(internships):

    if internships:

        st.success(
            f"Successfully extracted {len(internships)} "
            "internship record(s)."
        )

        dataframe = pd.DataFrame(internships)

        preferred_columns = [
            "title",
            "company",
            "location",
            "stipend",
            "duration",
            "eligibility",
            "fee_status",
            "verification_status",
            "source_url"
        ]

        columns = [
            column
            for column in preferred_columns
            if column in dataframe.columns
        ]

        st.subheader("📋 Internship Results")

        st.dataframe(
            dataframe[columns],
            use_container_width=True,
            hide_index=True
        )

        csv_data = dataframe.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            label="⬇️ Download Results as CSV",
            data=csv_data,
            file_name="internscout_results.csv",
            mime="text/csv"
        )

    else:

        st.warning(
            "No internship records were extracted."
        )

        st.write(
            "Possible reasons:"
        )

        st.markdown(
            """
            - The webpage does not contain readable internship details.
            - The website restricts automated browsing.
            - The page does not provide the expected information.
            - The extractor could not identify a valid internship record.
            """
        )

        st.info(
            "Try another public internship detail page. "
            "Only supported and accessible webpages can be processed."
        )


# -------------------------------
# RESEARCH MODE
# -------------------------------

st.divider()

st.header("Find Internship Opportunities")

research_mode = st.radio(
    "Select Research Mode",
    [
        "Automatic Research",
        "Paste Internship URLs"
    ],
    horizontal=True,
    key="research_mode"
)


# -------------------------------
# MODE 1: AUTOMATIC RESEARCH
# -------------------------------

if research_mode == "Automatic Research":

    st.subheader("🎯 Internship Preferences")

    st.write(
        "Choose your preferences to filter the "
        "internship opportunities found."
    )

    with st.form("automatic_research_form"):

        col1, col2 = st.columns(2)

        with col1:

            domain = st.selectbox(
                "Preferred Domain",
                [
                    "Any domain",
                    "Python Development",
                    "Web Development",
                    "Data Science",
                    "Data Analysis",
                    "Artificial Intelligence",
                    "Machine Learning",
                    "Cyber Security",
                    "Other"
                ]
            )

            duration = st.selectbox(
                "Preferred Duration",
                [
                    "Any duration",
                    "1 month",
                    "2 months",
                    "3 months",
                    "6 months"
                ]
            )

            work_mode = st.selectbox(
                "Work Mode",
                [
                    "Any mode",
                    "Remote / Online",
                    "Onsite",
                    "Hybrid"
                ]
            )

            stipend = st.selectbox(
                "Stipend Preference",
                [
                    "Any stipend",
                    "Paid internship",
                    "Unpaid internship"
                ]
            )

        with col2:

            skills = st.multiselect(
                "Your Skills",
                [
                    "Python",
                    "HTML",
                    "CSS",
                    "JavaScript",
                    "SQL",
                    "Excel",
                    "Data Analysis",
                    "Machine Learning",
                    "Communication",
                    "Git and GitHub"
                ]
            )

            experience = st.selectbox(
                "Experience Level",
                [
                    "Any experience",
                    "Beginner",
                    "Intermediate",
                    "Experienced"
                ]
            )

            certificate = st.selectbox(
                "Certificate Preference",
                [
                    "Any",
                    "Certificate required",
                    "Certificate not required"
                ]
            )

        no_fee_required = st.checkbox(
            "I only want internships with no application fee"
        )

        submitted = st.form_submit_button(
            "🔍 Find Matching Internships",
            use_container_width=True
        )

    if submitted:

        preferences = {
            "domain": domain,
            "skills": skills,
            "duration": duration,
            "work_mode": work_mode,
            "stipend": stipend,
            "experience": experience,
            "certificate": certificate,
            "no_fee_required": no_fee_required
        }

        with st.spinner(
            "Researching public internship webpages..."
        ):

            try:

                results = run_preference_search(
                    preferences
                )

                st.session_state[
                    "internscout_results"
                ] = results

            except Exception as error:

                st.error(
                    f"Research failed: {error}"
                )

                st.session_state[
                    "internscout_results"
                ] = []

    if "internscout_results" in st.session_state:

        display_results(
            st.session_state["internscout_results"]
        )


# -------------------------------
# MODE 2: USER-SUPPLIED URLS
# -------------------------------

elif research_mode == "Paste Internship URLs":

    st.subheader("🌐 Research Public Internship Pages")

    st.write(
        "Paste individual public internship listing URLs below. "
        "Enter one URL per line."
    )

    with st.form("url_research_form"):

        url_text = st.text_area(
            "Public Internship URLs",
            placeholder=(
                "https://example.com/internship/python-intern\n"
                "https://example.com/internship/data-analyst"
            ),
            height=160
        )

        url_submitted = st.form_submit_button(
            "🔍 Research These URLs",
            use_container_width=True
        )

    if url_submitted:

        if not url_text.strip():

            st.warning(
                "Please enter at least one public internship URL."
            )

        else:

            with st.spinner(
                "Opening and researching the supplied webpages..."
            ):

                try:

                    results = run_agent(
                        url_text
                    )

                    st.session_state[
                        "internscout_url_results"
                    ] = results

                except Exception as error:

                    st.error(
                        f"Research failed: {error}"
                    )

                    st.session_state[
                        "internscout_url_results"
                    ] = []

    if "internscout_url_results" in st.session_state:

        display_results(
            st.session_state["internscout_url_results"]
        )


# -------------------------------
# FOOTER
# -------------------------------

st.divider()

st.caption(
    "InternScout | Browser Agent Hackathon | "
    "Public webpage research only"
)
