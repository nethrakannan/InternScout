
import streamlit as st
import pandas as pd

from src.agent import run_agent


# -----------------------------
# PAGE CONFIGURATION
# -----------------------------

st.set_page_config(
    page_title="InternScout",
    page_icon="🔎",
    layout="wide"
)


# -----------------------------
# APPLICATION HEADER
# -----------------------------

st.title("🔎 InternScout")
st.subheader("Your Internship Research Assistant")

st.write(
    "Find internship opportunities by researching "
    "public internship webpages."
)

st.info(
    "InternScout only researches public webpages. "
    "It never submits applications, sends messages, "
    "or makes payments."
)


# -----------------------------
# URL INPUT
# -----------------------------

st.markdown("### Enter Internship Webpage URLs")

url_text = st.text_area(
    "Enter one public webpage URL per line:",
    placeholder="https://example.com/internships",
    height=120
)


# -----------------------------
# RESEARCH BUTTON
# -----------------------------

if st.button("🔎 Start Internship Research", type="primary"):

    urls = [
        url.strip()
        for url in url_text.splitlines()
        if url.strip()
    ]

    if not urls:
        st.warning("Please enter at least one webpage URL.")

    elif len(urls) > 10:
        st.warning("Please enter a maximum of 10 URLs.")

    else:
        try:
            with st.spinner("Researching internship webpages..."):

                internships = run_agent(urls)

            if internships:

                st.success(
                    f"Found {len(internships)} internship record(s)."
                )

                st.markdown("### 📋 Internship Search Results")

                results_df = pd.DataFrame(internships)

                # Display internship records
                st.dataframe(
                    results_df,
                    use_container_width=True,
                    hide_index=True
                )

                # Download results as CSV
                csv_file = results_df.to_csv(
                    index=False
                ).encode("utf-8-sig")

                st.download_button(
                    label="📥 Download Internship Results",
                    data=csv_file,
                    file_name="internscout_results.csv",
                    mime="text/csv"
                )

            else:
                st.warning(
                    "No internship records were extracted. "
                    "Try another public internship webpage."
                )

        except Exception as error:

            st.error(
                "Something went wrong while researching "
                "the webpages."
            )

            st.caption(f"Error details: {error}")


# -----------------------------
# FOOTER
# -----------------------------

st.markdown("---")

st.caption(
    "InternScout | Browser Agent Hackathon 2026"
)
