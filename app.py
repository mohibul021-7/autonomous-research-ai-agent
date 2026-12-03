
import streamlit as st

from research_agent.pdf_export import build_report_pdf
from research_agent.workflow import AutonomousResearchWorkflow
from research_agent.research_agent.pdf_reader import extract_text_from_pdf

from research_agent.history import (
    initialize_database,
    save_research,
    get_research_history,
    get_saved_report,
)


# ----------------------------------
# PAGE CONFIGURATION
# ----------------------------------

st.set_page_config(
    page_title="Autonomous Research AI Agent",
    page_icon="🔍",
    layout="wide",
)


# ----------------------------------
# INITIALIZE SQLITE DATABASE
# ----------------------------------

initialize_database()


# ----------------------------------
# RESEARCH HISTORY SIDEBAR
# ----------------------------------

st.sidebar.title("Research History")

history = get_research_history()

if history:
    for record_id, topic, created_at in history:
        with st.sidebar.expander(topic):
            st.caption(f"Saved: {created_at}")

            saved_report = get_saved_report(record_id)

            if saved_report:
                st.write(
                    saved_report.get(
                        "executive_summary",
                        "No summary available.",
                    )
                )
else:
    st.sidebar.info("No previous research found.")


# ----------------------------------
# HEADER
# ----------------------------------

st.title("🔍 Autonomous Research AI Agent")

st.write(
    """
    An AI-powered research assistant that
    automatically searches the internet,
    evaluates sources and generates
    structured research reports.
    """
)

st.divider()


# ----------------------------------
# USER INPUT
# ----------------------------------

topic = st.text_area(
    "Enter your research topic",
    placeholder=(
        "Example: Impact of Artificial "
        "Intelligence on Healthcare in 2026"
    ),
    height=100,
)


# ----------------------------------
# PDF DOCUMENT UPLOAD
# ----------------------------------

st.subheader("Upload Research Documents")

uploaded_pdf = st.file_uploader(
    "Upload a PDF document",
    type=["pdf"],
)

pdf_text = ""

if uploaded_pdf is not None:
    try:
        pdf_text = extract_text_from_pdf(uploaded_pdf)

        if pdf_text.strip():
            st.success(
                "PDF uploaded and text extracted successfully!"
            )

            st.write("Extracted text preview:")

            st.text_area(
                "PDF Content",
                value=pdf_text[:5000],
                height=250,
            )
        else:
            st.warning(
                "No readable text was found in this PDF."
            )

    except Exception as error:
        st.error(f"PDF processing failed: {error}")


# ----------------------------------
# START AUTONOMOUS RESEARCH
# ----------------------------------

if st.button(
    "Start Autonomous Research",
    type="primary",
):

    if not topic.strip():
        st.warning("Please enter a research topic.")

    else:
        try:
            with st.spinner(
                "AI Agent is researching your topic..."
            ):
                agent = AutonomousResearchWorkflow()

                result = agent.run(
                    topic,
                    pdf_text=pdf_text,
                )

            # Save research to SQLite database
            save_research(result)

            st.success("Research completed successfully!")

            # ----------------------------------
            # 1. RESEARCH PLAN
            # ----------------------------------

            st.header("1. Research Plan")

            st.subheader("Research Questions")

            for question in result["plan"].research_questions:
                st.write(f"• {question}")

            st.subheader("Search Queries")

            for query in result["plan"].search_queries:
                st.write(f"• {query}")

            # ----------------------------------
            # 2. RESEARCH SOURCES
            # ----------------------------------

            st.header("2. Research Sources")

            for source in result["sources"]:

                with st.expander(
                    f'{source["id"]}: {source["title"]}'
                ):

                    st.write(
                        source.get(
                            "content",
                            "No content available.",
                        )
                    )

                    st.write(
                        "Source URL:",
                        source.get("url", "Not available"),
                    )

                    st.write(
                        "Search relevance:",
                        source.get("score", "Not available"),
                    )

                    st.write(
                        "Heuristic quality score:",
                        source.get(
                            "quality_score",
                            "Not available",
                        ),
                    )

                    st.write(
                        "Source classification:",
                        source.get(
                            "source_type",
                            "Not available",
                        ),
                    )

            # ----------------------------------
            # 3. FINAL RESEARCH REPORT
            # ----------------------------------

            report = result["report"]

            st.header("3. Final Research Report")

            st.subheader(report.title)

            st.subheader("Executive Summary")
            st.write(report.executive_summary)

            st.subheader("Key Findings")

            for finding in report.key_findings:

                st.markdown(f"### {finding.heading}")

                st.write(finding.explanation)

                st.caption(
                    "Supporting sources: "
                    + ", ".join(finding.source_ids)
                )

            st.subheader("Conclusion")
            st.write(report.conclusion)

            st.subheader("Limitations")

            for limitation in report.limitations:
                st.write(f"• {limitation}")

            # ----------------------------------
            # 4. MARKDOWN REPORT DOWNLOAD
            # ----------------------------------

            findings_text = "\n\n".join(
                f"### {finding.heading}\n\n"
                f"{finding.explanation}\n\n"
                f"Supporting sources: "
                f"{', '.join(finding.source_ids)}"
                for finding in report.key_findings
            )

            limitations_text = "\n".join(
                f"- {item}"
                for item in report.limitations
            )

            references_text = "\n".join(
                f"- [{source['id']}] "
                f"{source['title']}: "
                f"{source.get('url', 'Not available')}"
                for source in result["sources"]
            )

            markdown_report = f"""
# {report.title}

## Research Topic

{topic}

## Executive Summary

{report.executive_summary}

## Key Findings

{findings_text}

## Conclusion

{report.conclusion}

## Limitations

{limitations_text}

## References

{references_text}
"""

            st.download_button(
                label="Download Research Report (Markdown)",
                data=markdown_report,
                file_name="research_report.md",
                mime="text/markdown",
            )

            # ----------------------------------
            # 5. PDF REPORT DOWNLOAD
            # ----------------------------------

            st.subheader("PDF Export")

            try:
                pdf_data = build_report_pdf(result)

                st.download_button(
                    label="Download Research Report (PDF)",
                    data=pdf_data,
                    file_name="research_report.pdf",
                    mime="application/pdf",
                    key="pdf_download",
                )

            except Exception as pdf_error:
                st.error(
                    f"PDF generation failed: {pdf_error}"
                )

            # ----------------------------------
            # 6. SOURCE VERIFICATION
            # ----------------------------------

            st.header("4. Source Verification")

            for item in result.get("verification", []):

                st.write(
                    item.get("title", "Untitled")
                )

                st.write(
                    "Status:",
                    item.get("status", "Not available"),
                )

                st.write(
                    "Publication date:",
                    item.get(
                        "publication_date",
                        "Not provided",
                    ),
                )

                if item.get("issues"):
                    st.warning(
                        "Issues: "
                        + ", ".join(item["issues"])
                    )

            # ----------------------------------
            # 7. REVIEWER FEEDBACK
            # ----------------------------------

            st.header("5. Reviewer Feedback")

            st.write(
                result.get(
                    "review_notes",
                    "No reviewer feedback available.",
                )
            )

            st.write(
                "Review passed:",
                result.get("review_passed", False),
            )

            st.write(
                "Workflow status:",
                result.get("workflow_status", "Unknown"),
            )

        except Exception as error:

            st.error(f"Research failed: {error}")

            st.info(
                "Check your API keys, internet connection "
                "and terminal logs."
            )


# ----------------------------------
# FOOTER
# ----------------------------------

st.divider()

st.caption(
    "Autonomous Research AI Agent | "
    "Python • LangChain • LangGraph • Groq • Tavily"
)
