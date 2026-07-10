from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Literal

BiasCategory = Literal[
    "credential_inflation",
    "exclusionary_language",
    "socioeconomic_gatekeeping",
    "gendered_language",
    "hidden_qualifiers",
]


class AnalyzeRequest(BaseModel):
    jd_text: str = Field(..., min_length=50, max_length=20_000)
    company_name: str = Field(default="", max_length=200)


class CategoryScore(BaseModel):
    score: float = Field(..., ge=0, le=10, description="Merged 0–10 score")
    rule_score: float = Field(..., ge=0, le=10)
    llm_score: float = Field(..., ge=0, le=10)
    signals: list[str] = Field(default_factory=list)


class PipelineWeights(BaseModel):
    rule_based: float
    llm: float


# ---------------------------------------------------------------------------
# ML Discovery schemas
# ---------------------------------------------------------------------------

class DiscoveredCluster(BaseModel):
    cluster_id: int
    label: str                          # representative signal phrase
    signals: list[str]
    source_categories: list[str]        # which predefined categories contributed


class CategoryAlignment(BaseModel):
    category: str
    status: str                         # "agrees" | "diverges" | "noise" | "insufficient"
    cluster_ids: list[int]


class MLDiscoveryResult(BaseModel):
    clusters: list[DiscoveredCluster]
    category_alignments: list[CategoryAlignment]
    total_signals: int
    model_used: str = "all-MiniLM-L6-v2"


# ---------------------------------------------------------------------------
# Top-level response
# ---------------------------------------------------------------------------

class AnalysisResult(BaseModel):
    overall_bias_score: float = Field(..., ge=0, le=100)
    category_scores: dict[str, CategoryScore]
    you_actually_qualify: str
    most_egregious_signal: str
    positive_signals: list[str]
    pipeline_weights: PipelineWeights
    ml_discovery: MLDiscoveryResult | None = None
