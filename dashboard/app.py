
import streamlit as st
import pandas as pd

from src.agent import run_domain_search

st.set_page_config(
    page_title="InternScout",
    page_icon="🔎",
    layout="wide"
)

st.title("🔎 InternScout")
st.subheader("Your Internship Research Assistant")

st.write(
    "Discover internship opportunities from publicly accessible "
    "websites using your preferred domain."
)

st.info(
    "InternScout researches public webpages only. "
    "It does not submit applications, create accounts, or make payments."
)

st.divider()

st.header("Find Internship Opportunities")

domain = st.text_input(
    "Enter your interested domain",
    placeholder="e.g. Python Development, Data Science, AI/ML, Cybersecurity"
)

max_results = st.slider(
    "Maximum number of results to collect",
    min_value=10,
    max_value=100,
    value=30,
    step=10
)

st.caption(
    "The number of results depends on accessible websites and "
    "the availability of public internship listings."
)

search_clicked = st.button(
    "🔍 Search Internships",
    type="primary",
    use_container_width=True
)

if search_clicked:

    if not domain.strip():
        st.warning("Please enter an internship domain.")
    else:

        with st.spinner(
            f"Searching public websites for {domain.strip()} internships..."
        ):

            try:
                results = run_domain_search(
                    domain=domain.strip(),
                    max_results=max_results
                )

                st.session_state["internscout_results"] = results
                st.session_state["internscout_domain"] = domain.strip()

            except Exception as error:
                st.error(f"Search failed: {error}")
                st.session_state["internscout_results"] = []

if "internscout_results" in st.session_state:

    results = st.session_state["internscout_results"]
    searched_domain = st.session_state.get(
        "internscout_domain", "your selected domain"
    )

    st.divider()
    st.header(f"Internship Results: {searched_domain}")

    if results:

        st.success(
            f"Found {len(results)} internship record(s) for "
            f"{searched_domain}."
        )

        for index, internship in enumerate(results, start=1):

            title = internship.get("title", "Title not specified")
            company = internship.get("company", "Company not specified")

            with st.container(border=True):

                st.subheader(f"{index}. {title}")
                st.write(f"**Company:** {company}")

                col1, col2 = st.columns(2)

                with col1:
                    st.write(
                        f"**Location:** "
                        f"{internship.get('location', 'Not specified')}"
                    )
                    st.write(
                        f"**Stipend:** "
                        f"{internship.get('stipend', 'Not specified')}"
                    )
                    st.write(
                        f"**Duration:** "
                        f"{internship.get('duration', 'Not specified')}"
                    )

                with col2:
                    st.write(
                        f"**Eligibility:** "
                        f"{internship.get('eligibility', 'Not specified')}"
                    )
                    st.write(
                        f"**Application fee:** "
                        f"{internship.get('fee_status', 'Fee unclear')}"
                    )
                    st.write(
                        f"**Verification:** "
                        f"{internship.get('verification_status', 'Needs review')}"
                    )

                st.write(
                    f"**Source:** "
                    f"{internship.get('source_url', 'Not available')}"
                )

                source_url = internship.get("source_url", "")

                if source_url.startswith(("https://", "http://")):
                    st.markdown(
                        f"[Open original internship listing]({source_url})"
                    )

        dataframe = pd.DataFrame(results)

        st.download_button(
            label="⬇️ Download All Results as CSV",
            data=dataframe.to_csv(index=False).encode("utf-8"),
            file_name="internscout_results.csv",
            mime="text/csv",
            use_container_width=True
        )

    else:

        st.warning(
            "No matching internship records were extracted."
        )

        st.write(
            "Try another domain or check whether the websites "
            "allow access to their public internship listings."
        )

st.divider()

st.caption(
    "InternScout | Browser Agent Hackathon | "
    "Public webpage research only"
)
