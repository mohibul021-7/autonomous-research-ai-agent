
import os
from typing import Any

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate

from research_agent.schemas import (
    ResearchPlan,
    ResearchReport
)

from research_agent.tools import search_web


load_dotenv()


class AutonomousResearchAgent:

    def __init__(self):
        load_dotenv()

        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            raise ValueError(
                "GROQ_API_KEY is missing from .env"
            )

        model_name = os.getenv(
            "GROQ_MODEL",
            "openai/gpt-oss-20b"
        )

    
        self.llm = ChatGroq(
            model=model_name,
            temperature=0,
            api_key=api_key,
            max_tokens=4096
        )

        self.max_results = int(
            os.getenv("MAX_SEARCH_RESULTS", 5)
        )

        self.max_queries = int(
            os.getenv("MAX_RESEARCH_QUERIES", 4)
        )


    # ----------------------------------
    # STEP 1: RESEARCH PLANNING
    # ----------------------------------

    def create_research_plan(self, topic: str):

        prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                """
                You are an expert research planner.

                Break the user's topic into useful
                research questions.

                Create specific search queries that
                will retrieve reliable and relevant
                information from the internet.

                Avoid duplicate queries.
                Keep the plan focused.
                """
            ),
            (
                "human",
                "Research topic: {topic}"
            )
        ])

        
        plan_chain = (
            prompt
            | self.llm.with_structured_output(
                ResearchPlan,
                method="json_schema",
                strict=True
            )
        )

        plan = plan_chain.invoke(
            {"topic": topic}
        )

        plan.search_queries = list(
            dict.fromkeys(plan.search_queries)
        )[:self.max_queries]

        return plan

    # ----------------------------------
    # STEP 2: SOURCE EVALUATION
    # ----------------------------------

    def evaluate_source(
        self,
        source: dict[str, Any]
    ) -> dict[str, Any]:

        url = source.get("url", "").lower()

        content = source.get("content", "")

        search_score = float(
            source.get("score", 0)
        )

        trusted_domains = (
            ".gov",
            ".edu",
            "who.int",
            "nature.com",
            "science.org",
            "pubmed.ncbi.nlm.nih.gov"
        )

        domain_bonus = any(
            domain in url
            for domain in trusted_domains
        )

        content_bonus = min(
            len(content) / 2000,
            1
        )

        # Transparent heuristic score.
        quality_score = (
            search_score * 0.60
            + content_bonus * 0.20
            + (0.20 if domain_bonus else 0)
        )

        quality_score = min(
            quality_score,
            1.0
        )

        source["quality_score"] = round(
            quality_score,
            3
        )

        source["source_type"] = (
            "Potentially authoritative domain"
            if domain_bonus
            else "Other web source"
        )

        return source

    # ----------------------------------
    # STEP 3: INTERNET RESEARCH
    # ----------------------------------

    def collect_research(
        self,
        search_queries: list[str]
    ):

        all_sources = {}

        for query in search_queries:

            search_results = search_web(
                query=query,
                max_results=self.max_results
            )

            for result in search_results:

                url = result.get("url")

                if not url:
                    continue

                if url not in all_sources:

                    all_sources[url] = result

        sources = list(
            all_sources.values()
        )

        evaluated_sources = [
            self.evaluate_source(source)
            for source in sources
        ]

        evaluated_sources.sort(
            key=lambda item: item["quality_score"],
            reverse=True
        )

        # Assign source IDs after sorting.
        for index, source in enumerate(
            evaluated_sources,
            start=1
        ):

            source["id"] = f"S{index}"

        return evaluated_sources

    # ----------------------------------
    # STEP 4: RESEARCH SYNTHESIS
    # ----------------------------------

    def synthesize_research(
        self,
        topic: str,
        plan: ResearchPlan,
        sources: list[dict]
    ):

        source_information = []

        for source in sources:

            source_information.append({
                "id": source["id"],
                "title": source["title"],
                "url": source["url"],
                "content": source["content"][:5000]
            })

        prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                """
                You are an expert research analyst.

                Analyze the provided research information.

                Produce a clear, factual and structured
                research report.

                RULES:

                1. Use only the provided source information.
                2. Never invent facts, statistics or URLs.
                3. Reference supporting sources using
                   their exact IDs, such as S1 or S2.
                4. Do not cite sources that do not support
                   the relevant finding.
                5. Identify conflicting information.
                6. Mention missing information and
                   limitations.
                7. Do not claim that a source is reliable
                   merely because it has a high score.
                8. If evidence is insufficient, say so.
                """
            ),
            (
                "human",
                """
                RESEARCH TOPIC:
                {topic}

                RESEARCH QUESTIONS:
                {questions}

                AVAILABLE SOURCES:
                {sources}

                Create the final research report.
                """
            )
        ])

        report_chain = (
    prompt
    | self.llm.with_structured_output(
        ResearchReport,
        method="json_schema",
        strict=True
    )
)

        report = report_chain.invoke({
            "topic": topic,
            "questions": str(
                plan.research_questions
            ),
            "sources": str(
                source_information
            )
        })

        return report

    # ----------------------------------
    # STEP 5: COMPLETE RESEARCH WORKFLOW
    # ----------------------------------

    def run(self, topic: str):

        if not topic.strip():
            raise ValueError(
                "Research topic cannot be empty."
            )

        # Planning
        plan = self.create_research_plan(
            topic
        )

        # Searching
        sources = self.collect_research(
            plan.search_queries
        )

        if not sources:
            raise RuntimeError(
                "No research sources were found."
            )

        
        # Analysis and report generation
        report = self.synthesize_research(
            topic,
            plan,
            sources
        )

        # Validate source IDs
        valid_source_ids = {
            source["id"] for source in sources
        }

        for finding in report.key_findings:
            finding.source_ids = [
                source_id
                for source_id in finding.source_ids
                if source_id in valid_source_ids
            ]

        return {
            "topic": topic,
            "plan": plan,
            "sources": sources,
            "report": report
        }
