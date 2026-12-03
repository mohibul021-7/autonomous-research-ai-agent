from typing import TypedDict, Any
import re

from langgraph.graph import StateGraph, START, END

from .agent import AutonomousResearchAgent


# ==========================================
# WORKFLOW STATE
# ==========================================


class ResearchState(TypedDict, total=False):
    topic: str
    pdf_text: str
    plan: Any
    sources: list
    report: Any
    review_notes: str
    review_passed: bool
    workflow_status: str
    verification_summary: list
    revision_count: int
    max_revisions: int


# ==========================================
# AUTONOMOUS RESEARCH WORKFLOW
# ==========================================


class AutonomousResearchWorkflow:
    def __init__(self):
        self.agent = AutonomousResearchAgent()
        self.graph = self.build_graph()

    # --------------------------------------
    # NODE 1: RESEARCH PLANNER
    # --------------------------------------

    def planner_node(self, state: ResearchState):
        plan = self.agent.create_research_plan(state["topic"])
        return {"plan": plan}

    # --------------------------------------
    # SELECT RELEVANT PDF PAGES
    # --------------------------------------

    def select_pdf_sources(self, pdf_text, plan):
        if not pdf_text or not pdf_text.strip():
            return []

        # Split PDF text into pages if page markers exist.
        if re.search(r"--- Page \d+ ---", pdf_text):
            pages = re.split(r"(?=--- Page \d+ ---)", pdf_text)
        else:
            pages = [pdf_text]

        research_terms = " ".join(
            plan.research_questions + plan.search_queries
        ).lower()

        stop_words = {
            "about", "after", "before", "between", "their",
            "there", "these", "those", "which", "where",
            "what", "when", "with", "from", "that", "this",
            "into", "have", "does", "will", "should", "could",
        }

        keywords = {
            word
            for word in re.findall(r"\b[a-z]{4,}\b", research_terms)
            if word not in stop_words
        }

        ranked_pages = []

        for page_number, page_text in enumerate(pages, start=1):
            page_text = page_text.strip()
            if len(page_text) < 100:
                continue

            page_words = set(
                re.findall(r"\b[a-z]{4,}\b", page_text.lower())
            )
            score = len(keywords.intersection(page_words))

            if score > 0:
                ranked_pages.append((score, page_number, page_text))

        # Select the five most relevant pages.
        ranked_pages.sort(key=lambda item: item[0], reverse=True)
        selected_sources = []

        for index, (_, page_number, page_text) in enumerate(
            ranked_pages[:5], start=1
        ):
            selected_sources.append(
                {
                    "id": f"PDF{index}",
                    "title": f"Uploaded PDF - Page {page_number}",
                    "url": f"uploaded-pdf://document/page/{page_number}",
                    "content": page_text[:5000],
                    "source_type": "uploaded_pdf",
                    "publication_date": "Not provided",
                }
            )

        # If no page matches, use the first page with enough text.
        if not selected_sources:
            for page_number, page_text in enumerate(pages, start=1):
                page_text = page_text.strip()
                if len(page_text) >= 150:
                    selected_sources.append(
                        {
                            "id": "PDF1",
                            "title": f"Uploaded PDF - Page {page_number}",
                            "url": f"uploaded-pdf://document/page/{page_number}",
                            "content": page_text[:5000],
                            "source_type": "uploaded_pdf",
                            "publication_date": "Not provided",
                        }
                    )
                    break

        return selected_sources

    # --------------------------------------
    # NODE 2: RESEARCHER
    # --------------------------------------

    def researcher_node(self, state: ResearchState):
        # Collect information from the web.
        sources = self.agent.collect_research(
    state["plan"].search_queries
)

        # Add relevant pages from the uploaded PDF.
        pdf_text = state.get("pdf_text", "")
        if pdf_text and pdf_text.strip():
            pdf_sources = self.select_pdf_sources(pdf_text, state["plan"])
            sources.extend(pdf_sources)

        if not sources:
            raise RuntimeError(
                "No research sources were found. "
                "Please try another topic or upload a valid PDF."
            )

        return {"sources": sources}

    # --------------------------------------
    # NODE 3: SOURCE VERIFICATION
    # --------------------------------------

    def verification_node(self, state: ResearchState):
        sources = state["sources"]
        verification_summary = []

        for source in sources:
            issues = []
            title = source.get("title", "")
            url = source.get("url", "")
            content = source.get("content", "")
            source_type = source.get("source_type", "web")

            # Check source title.
            if not title:
                issues.append("Missing title")

            # Uploaded PDFs do not require HTTPS URLs.
            if source_type != "uploaded_pdf" and not url.startswith("https://"):
                issues.append("Missing HTTPS URL or insecure URL")

            # Check content length.
            if len(content) < 150:
                issues.append("Insufficient source content")

            # Get publication date if available.
            published_date = (
                source.get("publication_date")
                or source.get("published_date")
                or source.get("published")
                or source.get("date")
                or "Not provided"
            )
            source["publication_date"] = published_date

            # Assign basic verification status.
            if issues:
                status = "Needs review"
            else:
                status = "Passed basic checks"

            source["verification_status"] = status

            if source_type == "uploaded_pdf":
                source["verification_notes"] = (
                    issues
                    if issues
                    else [
                        "Basic title and content checks passed. "
                        "External metadata and document authenticity "
                        "were not independently verified."
                    ]
                )
            else:
                source["verification_notes"] = (
                    issues
                    if issues
                    else [
                        "Title, HTTPS URL and content checks passed. "
                        "These checks do not establish factual accuracy."
                    ]
                )

            verification_summary.append(
                {
                    "title": title,
                    "url": url,
                    "status": status,
                    "publication_date": published_date,
                    "issues": issues,
                }
            )

        return {
            "sources": sources,
            "verification_summary": verification_summary,
        }

    # --------------------------------------
    # NODE 4: REPORT WRITER
    # --------------------------------------

    def writer_node(self, state: ResearchState):
        report = self.agent.synthesize_research(
            state["topic"],
            state["plan"],
            state["sources"],
        )

        # Do not remove invalid citation IDs here.
        # The Reviewer Agent must detect them.
        return {"report": report}

    # --------------------------------------
    # NODE 5: REVIEWER AGENT
    # --------------------------------------

    def reviewer_node(self, state: ResearchState):
        report = state["report"]
        sources = state["sources"]

        valid_source_ids = {
            source["id"]
            for source in sources
            if source.get("id")
        }

        uncited_findings = []
        invalid_citations = []

        # Check citations in every finding.
        for finding in report.key_findings:
            if not finding.source_ids:
                uncited_findings.append(finding.heading)

            for source_id in finding.source_ids:
                if source_id not in valid_source_ids:
                    invalid_citations.append(source_id)

        # Prepare source details for the reviewer.
        source_details = [
    {
        "id": source.get("id"),
        "title": source.get("title"),
        "url": source.get("url"),
        "source_type": source.get("source_type", "web"),
        "verification_status": source.get("verification_status"),
        "content_excerpt": source.get("content", "")[:2500],
    }
    for source in sources
]
        # Ask Groq to review the report.
        prompt = f"""
You are a strict research report reviewer.

Review the report for:

1. Unsupported claims.
2. Weak or insufficient evidence.
3. Missing or incorrect citations.
4. Contradictory findings.
5. Important research limitations.
6. Claims that are not supported by the supplied sources.

Research topic:
{state["topic"]}

Report:
{report.model_dump_json(indent=2)}

Sources:
{source_details}

Important rules:

- Check whether the cited source IDs actually exist.
- Do not assume that a source is reliable just because it passed
  basic title, URL, or content checks.
- Uploaded PDFs have not been independently verified.
- Do not invent evidence or citations.
- If significant issues affect the report, the result must be FAIL.
- If the evidence is insufficient, the result must be FAIL.

At the very beginning of your response, write exactly one of:

REVIEW_STATUS: PASS
REVIEW_STATUS: FAIL

Use PASS only if there are no significant unsupported claims,
weak evidence, missing citations, contradictions, or research
limitations that materially affect the report.

Use FAIL if any significant issue is identified.

Give concise review notes after the status.
"""

        response = self.agent.llm.invoke(prompt)
        review_notes = str(response.content).strip()
        review_lines = review_notes.splitlines()

        # Safely read the first non-empty response line.
        first_line = next(
            (line.strip() for line in review_lines if line.strip()),
            "",
        )
        llm_review_passed = first_line == "REVIEW_STATUS: PASS"

        # A web source must pass basic checks.
        # Uploaded PDFs alone do not count as independently verified.
        has_verified_source = any(
            source.get("verification_status") == "Passed basic checks"
            and source.get("source_type", "web") != "uploaded_pdf"
            for source in sources
        )

        # Apply deterministic review checks.
        review_passed = (
            len(uncited_findings) == 0
            and len(invalid_citations) == 0
            and has_verified_source
            and llm_review_passed
        )

        if uncited_findings:
            review_notes += (
                "\n\nFindings without citations: "
                + ", ".join(uncited_findings)
            )

        if invalid_citations:
            review_notes += (
                "\n\nInvalid citations: "
                + ", ".join(invalid_citations)
            )

        if not has_verified_source:
            review_notes += (
                "\n\nNo independently checked web source passed "
                "the basic verification checks."
            )

        return {
            "review_notes": review_notes,
            "review_passed": review_passed,
        }

    # --------------------------------------
    # NODE 6: FINAL APPROVAL
    # --------------------------------------

    def approved_node(self, state: ResearchState):
        return {"workflow_status": "Passed basic review"}

    # --------------------------------------
    # NODE 7: NEEDS ATTENTION
    # --------------------------------------

    def attention_node(self, state: ResearchState):
        return {"workflow_status": "Needs manual review"}

    # --------------------------------------
    # CONDITIONAL ROUTING
    # --------------------------------------

    def review_router(self, state: ResearchState):
        if state.get("review_passed", False):
            return "approved"
        return "attention"

    # --------------------------------------
    # BUILD LANGGRAPH WORKFLOW
    # --------------------------------------

    def build_graph(self):
        graph = StateGraph(ResearchState)

        graph.add_node("planner", self.planner_node)
        graph.add_node("researcher", self.researcher_node)
        graph.add_node("verification", self.verification_node)
        graph.add_node("writer", self.writer_node)
        graph.add_node("reviewer", self.reviewer_node)
        graph.add_node("approved", self.approved_node)
        graph.add_node("attention", self.attention_node)

        # Define workflow sequence.
        graph.add_edge(START, "planner")
        graph.add_edge("planner", "researcher")
        graph.add_edge("researcher", "verification")
        graph.add_edge("verification", "writer")
        graph.add_edge("writer", "reviewer")

        # Route based on reviewer result.
        graph.add_conditional_edges(
            "reviewer",
            self.review_router,
            {
                "approved": "approved",
                "attention": "attention",
            },
        )

        graph.add_edge("approved", END)
        graph.add_edge("attention", END)

        return graph.compile()

    # --------------------------------------
    # RUN COMPLETE WORKFLOW
    # --------------------------------------

    def run(self, topic, pdf_text=""):
        if not topic or not topic.strip():
            raise ValueError("Research topic cannot be empty.")

        result = self.graph.invoke(
            {
                "topic": topic.strip(),
                "pdf_text": pdf_text or "",
            }
        )

        return {
            "topic": result["topic"],
            "plan": result["plan"],
            "sources": result["sources"],
            "report": result["report"],
            "verification": result.get("verification_summary", []),
            "review_notes": result.get("review_notes", ""),
            "review_passed": result.get("review_passed", False),
            "workflow_status": result.get("workflow_status", "Unknown"),
        }
