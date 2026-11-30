
import json

import pandas as pd
import streamlit as st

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
    "It does not submit applications, create accounts, or make payments. "
    "Extracted information must be checked against the original listing."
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
    "the availability of individual public internship listings."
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
                st.session_state["internscout_domain"] = domain.strip()


def display_evidence(evidence):
    """Display extracted field evidence when available."""

    if isinstance(evidence, str):
        try:
            evidence = json.loads(evidence)
        except (json.JSONDecodeError, TypeError):
            evidence = {}

    if not isinstance(evidence, dict) or not evidence:
        st.caption("No field-level evidence was provided by the extractor.")
        return

    for field, details in evidence.items():

        st.markdown(f"**{field.replace('_', ' ').title()}**")

        if isinstance(details, dict):
            excerpt = details.get("excerpt", "")
            source = details.get("source", "")

            if excerpt:
                st.write(f"Evidence: {excerpt}")
            else:
                st.write("No supporting excerpt available.")

            if source:
                st.caption(f"Evidence source: {source}")

        elif isinstance(details, str):
            st.write(details)

        else:
            st.write("Evidence format is unavailable.")


if "internscout_results" in st.session_state:

    results = st.session_state["internscout_results"]

    searched_domain = st.session_state.get(
        "internscout_domain",
        "your selected domain"
    )

    st.divider()
    st.header(f"Internship Results: {searched_domain}")

    if results:

        st.success(
            f"Collected {len(results)} internship record(s) for "
            f"{searched_domain}."
        )

        st.warning(
            "Needs review does not mean verified. Check the original "
            "listing before applying. Missing information is not assumed."
        )

        for index, internship in enumerate(results, start=1):

            title = internship.get("title", "Not stated on source")
            company = internship.get("company", "Not stated on source")

            with st.container(border=True):

                st.subheader(f"{index}. {title}")
                st.write(f"**Company:** {company}")

                col1, col2 = st.columns(2)

                with col1:
                    st.write(
                        f"**Location:** "
                        f"{internship.get('location', 'Not stated on source')}"
                    )

                    st.write(
                        f"**Stipend:** "
                        f"{internship.get('stipend', 'Not stated on source')}"
                    )

                    st.write(
                        f"**Duration:** "
                        f"{internship.get('duration', 'Not stated on source')}"
                    )

                    st.write(
                        f"**Application deadline:** "
                        f"{internship.get('deadline', 'Not stated on source')}"
                    )

                with col2:
                    st.write(
                        f"**Eligibility:** "
                        f"{internship.get('eligibility', 'Not stated on source')}"
                    )

                    st.write(
                        f"**Application fee:** "
                        f"{internship.get('fee_status', 'Not stated on source')}"
                    )

                    st.write(
                        f"**Verification status:** "
                        f"{internship.get('verification_status', 'Needs review')}"
                    )

                    st.write(
                        f"**Domain match:** "
                        f"{internship.get('match_status', 'Needs review')}"
                    )

                if internship.get("match_notes"):
                    st.caption(internship["match_notes"])

                source_url = internship.get("source_url", "")

                if source_url.startswith(("https://", "http://")):
                    st.markdown(
                        f"[Open original internship listing]({source_url})"
                    )
                else:
                    st.write("**Source:** Not available")

                with st.expander("View extracted evidence"):
                    display_evidence(internship.get("evidence", {}))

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
            "No matching individual internship records were extracted."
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
