
from typing import TypedDict, Any

from langgraph.graph import StateGraph, START, END

from .agent import AutonomousResearchAgent

import json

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


class AutonomousResearchWorkflow:

    def __init__(self):
        # Reuse your existing Groq-powered agent
        self.agent = AutonomousResearchAgent()

        # Build the LangGraph workflow
        self.graph = self.build_graph()

    # ---------------------------------
    # NODE 1: RESEARCH PLANNER
    # ---------------------------------

    def planner_node(self, state: ResearchState):

        plan = self.agent.create_research_plan(
            state["topic"]
        )

        return {
            "plan": plan
        }

    # ---------------------------------
    # NODE 2: RESEARCHER
    # ---------------------------------

    def researcher_node(self, state: ResearchState):

        sources = self.agent.collect_research(
    state["plan"].search_queries
)
        if not sources:
            raise RuntimeError(
                "No research sources were found."
            )

        return {
            "sources": sources
        }

    # ---------------------------------
    # NODE 3: SOURCE VERIFICATION
    # ---------------------------------

    def verification_node(self, state: ResearchState):

        sources = state["sources"]

        verification_summary = []

        for source in sources:

            issues = []

            title = source.get("title", "")
            url = source.get("url", "")
            content = source.get("content", "")

            if not title:
                issues.append("Missing title")

            if not url.startswith("https://"):
                issues.append(
                    "Missing HTTPS URL or insecure URL"
                )

            if len(content) < 150:
                issues.append(
                    "Insufficient source content"
                )

            published_date = (
                source.get("published_date")
                or source.get("published")
                or source.get("date")
                or "Not provided"
            )

            source["publication_date"] = published_date

            if issues:
                status = "Needs review"
            else:
                status = "Passed basic checks"

            source["verification_status"] = status

            source["verification_notes"] = (
                issues if issues else
                ["Title, HTTPS URL and content checks passed"]
            )

            verification_summary.append({
                "title": title,
                "url": url,
                "status": status,
                "publication_date": published_date,
                "issues": issues
            })

        return {
            "sources": sources,
            "verification_summary": verification_summary
        }

    # ---------------------------------
    # NODE 4: REPORT WRITER
    # ---------------------------------

    def writer_node(self, state: ResearchState):

        report = self.agent.synthesize_research(
            state["topic"],
            state["plan"],
            state["sources"]
        )

        # Validate citation IDs
        valid_source_ids = {
            source["id"]
            for source in state["sources"]
        }

        for finding in report.key_findings:

            finding.source_ids = [
                source_id
                for source_id in finding.source_ids
                if source_id in valid_source_ids
            ]

        return {
            "report": report
        }

    # ---------------------------------
    # NODE 5: REVIEWER AGENT
    # ---------------------------------

   
# ---------------------------------
# NODE 5: REVIEWER AGENT
# ---------------------------------

def reviewer_node(self, state: ResearchState):

    report = state["report"]
    sources = state["sources"]

    # Create a lookup of all available sources.
    sources_by_id = {
        source["id"]: source
        for source in sources
    }

    uncited_findings = []
    invalid_citations = []
    unverified_citations = []

    # ---------------------------------
    # 1. CHECK CITATIONS
    # ---------------------------------

    for finding in report.key_findings:

        if not finding.source_ids:
            uncited_findings.append(finding.heading)
            continue

        for source_id in finding.source_ids:

            if source_id not in sources_by_id:
                invalid_citations.append(source_id)
                continue

            source = sources_by_id[source_id]

            if source.get("verification_status") != "Passed basic checks":
                unverified_citations.append(source_id)

    # ---------------------------------
    # 2. PREPARE SOURCE EVIDENCE
    # ---------------------------------

    source_evidence = []

    for source in sources:

        source_evidence.append({
            "id": source.get("id"),
            "title": source.get("title"),
            "url": source.get("url"),
            "verification_status": source.get(
                "verification_status",
                "Not verified"
            ),
            "content_excerpt": str(
                source.get("content", "")
            )[:1800]
        })

    # ---------------------------------
    # 3. ASK GROQ TO REVIEW THE REPORT
    # ---------------------------------

    prompt = f"""
You are a strict academic research report reviewer.

Review the report against the supplied research sources.

Research topic:
{state["topic"]}

Research report:
{report.model_dump_json(indent=2)}

Available research sources and evidence:
{json.dumps(source_evidence, indent=2)}

Check carefully for:

1. Unsupported claims.
2. Weak or insufficient evidence.
3. Missing citations.
4. Invalid source references.
5. Contradictory findings.
6. Claims that do not match the supplied source content.
7. Missing or inadequate research limitations.

IMPORTANT RULES:

- Do not invent evidence.
- Do not assume that a source supports a claim just because its title looks relevant.
- A source passing basic metadata checks does not prove that its content is reliable.
- If a major claim is unsupported, identify it as a critical issue.
- If the supplied source content is insufficient to assess a claim, say so.

Return ONLY valid JSON in this exact format:

{{
    "review_passed": false,
    "critical_issues": [
        "Description of a serious issue"
    ],
    "review_notes": "Concise explanation of the review."
}}

Set review_passed to true only if there are no critical issues.
If there are critical issues, set it to false.
"""

    response = self.agent.llm.invoke(prompt)

    review_notes = ""
    llm_review_passed = False
    critical_issues = []

    # ---------------------------------
    # 4. PARSE GROQ REVIEW RESPONSE
    # ---------------------------------

    try:

        response_text = str(response.content).strip()

        # Handle responses surrounded by Markdown code fences.
        if response_text.startswith("```"):

            response_text = response_text.replace(
                "```json", ""
            ).replace("```", "").strip()

        # Extract the JSON object.
        json_start = response_text.find("{")
        json_end = response_text.rfind("}") + 1

        if json_start == -1 or json_end == 0:
            raise ValueError("No JSON object found in reviewer response.")

        review_data = json.loads(
            response_text[json_start:json_end]
        )

        llm_review_passed = (
            review_data.get("review_passed") is True
        )

        critical_issues = review_data.get(
            "critical_issues", []
        )

        review_notes = review_data.get(
            "review_notes", ""
        )

    except Exception as error:

        review_notes = (
            "AI reviewer response could not be parsed. "
            f"Manual review required. Details: {error}"
        )

        llm_review_passed = False

    # ---------------------------------
    # 5. ADD DETERMINISTIC REVIEW NOTES
    # ---------------------------------

    if uncited_findings:

        review_notes += (
            "\n\nFindings without citations: "
            + ", ".join(uncited_findings)
        )

    if invalid_citations:

        review_notes += (
            "\n\nInvalid source IDs: "
            + ", ".join(sorted(set(invalid_citations)))
        )

    if unverified_citations:

        review_notes += (
            "\n\nCitations to sources that did not pass basic checks: "
            + ", ".join(sorted(set(unverified_citations)))
        )

    if critical_issues:

        review_notes += (
            "\n\nCritical issues identified by AI reviewer: "
            + "; ".join(str(issue) for issue in critical_issues)
        )

    # ---------------------------------
    # 6. FINAL APPROVAL DECISION
    # ---------------------------------

    deterministic_checks_passed = (
        len(uncited_findings) == 0
        and len(invalid_citations) == 0
        and len(unverified_citations) == 0
    )

    review_passed = (
        deterministic_checks_passed
        and llm_review_passed
        and len(critical_issues) == 0
    )

    if review_passed:

        review_notes += (
            "\n\nFinal decision: Report passed the AI and "
            "deterministic review checks."
        )

    else:

        review_notes += (
            "\n\nFinal decision: Report requires revision "
            "or manual review before approval."
        )

    return {
        "review_notes": review_notes,
        "review_passed": review_passed
    }

    # ---------------------------------
    # NODE 7: NEEDS ATTENTION
    # ---------------------------------

    def attention_node(self, state: ResearchState):

        return {
            "workflow_status": "Needs manual review"
        }

    # ---------------------------------
    # CONDITIONAL ROUTING
    # ---------------------------------

    def review_router(self, state: ResearchState):

        if state.get("review_passed", False):
            return "approved"

        return "attention"

    # ---------------------------------
    # BUILD GRAPH
    # ---------------------------------

    def build_graph(self):

        graph = StateGraph(ResearchState)

        graph.add_node(
            "planner",
            self.planner_node
        )

        graph.add_node(
            "researcher",
            self.researcher_node
        )

        graph.add_node(
            "verification",
            self.verification_node
        )

        graph.add_node(
            "writer",
            self.writer_node
        )

        graph.add_node(
            "reviewer",
            self.reviewer_node
        )

        graph.add_node(
            "approved",
            self.approved_node
        )

        graph.add_node(
            "attention",
            self.attention_node
        )

        graph.add_edge(START, "planner")

        graph.add_edge(
            "planner",
            "researcher"
        )

        graph.add_edge(
            "researcher",
            "verification"
        )

        graph.add_edge(
            "verification",
            "writer"
        )

        graph.add_edge(
            "writer",
            "reviewer"
        )

        graph.add_conditional_edges(
            "reviewer",
            self.review_router,
            {
                "approved": "approved",
                "attention": "attention"
            }
        )

        graph.add_edge("approved", END)
        graph.add_edge("attention", END)

        return graph.compile()

    # ---------------------------------
    # RUN COMPLETE WORKFLOW
    # ---------------------------------

    def run(self, topic, pdf_text=""):

        if not topic or not topic.strip():
            raise ValueError("Research topic cannot be empty.")

        result = self.graph.invoke({
            "topic": topic.strip(),
            "pdf_text": pdf_text
        })


        return {
            "topic": result["topic"],
            "plan": result["plan"],
            "sources": result["sources"],
            "report": result["report"],
            "verification": result.get(
                "verification_summary", []
            ),
            "review_notes": result.get(
                "review_notes", ""
            ),
            "review_passed": result.get(
                "review_passed", False
            ),
            "workflow_status": result.get(
                "workflow_status", "Unknown"
            )
        }
