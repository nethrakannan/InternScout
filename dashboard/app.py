
import streamlit as st

from src.agent import run_agent


st.set_page_config(
    page_title="InternScout",
    page_icon="🔎",
    layout="wide"
)


st.title("🔎 InternScout")
st.subheader("Your Internship Research Assistant")

st.write(
    "Find internship opportunities by researching "
    "public internship webpages."
)

st.info(
    "InternScout only researches public webpages. "
    "It never submits applications or makes payments."
)


st.markdown("### Enter Internship Webpage URLs")

url_text = st.text_area(
    "Enter one public webpage URL per line:",
    placeholder="https://example.com/internships"
)


if st.button("Start Internship Research", type="primary"):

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
        with st.spinner("Researching internship webpages..."):

            internships = run_agent(urls)

        if internships:

            st.success(
                f"Found {len(internships)} internship record(s)."
            )

            st.dataframe(
                internships,
                use_container_width=True
            )

            csv_data = st.session_state.get("results_csv")

            import pandas as pd

            csv_file = pd.DataFrame(internships).to_csv(
                index=False
            )

            st.download_button(
                label="Download Internship Results",
                data=csv_file,
                file_name="internscout_results.csv",
                mime="text/csv"
            )

        else:
            st.warning(
                "No internship records were extracted. "
                "Try another public internship webpage."
            )


st.markdown("---")
st.caption("InternScout | Browser Agent Hackathon 2026")
