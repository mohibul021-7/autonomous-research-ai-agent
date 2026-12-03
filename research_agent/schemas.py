
from pydantic import BaseModel, Field


class ResearchPlan(BaseModel):
    research_questions: list[str] = Field(
        description="Important questions to investigate"
    )

    search_queries: list[str] = Field(
        description="Specific internet search queries"
    )


class ResearchFinding(BaseModel):
    heading: str = Field(
        description="Short finding heading"
    )

    explanation: str = Field(
        description="Explanation supported by research sources"
    )

    source_ids: list[str] = Field(
        description="Source IDs supporting this finding"
    )


class ResearchReport(BaseModel):
    title: str
    executive_summary: str

    key_findings: list[ResearchFinding]

    conclusion: str

    limitations: list[str] = Field(
        description="Limitations or information gaps"
    )
