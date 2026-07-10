"""
POST /analyze

Pipeline execution order (optimised for latency):
  1. Rule-based + positive signals + LLM — all start concurrently
  2. Once rule pipeline completes (fast), kick off ML discovery
  3. Await LLM and ML discovery in parallel
  4. Merge everything and return

ML discovery runs alongside the LLM call so it adds zero latency when
the LLM is the bottleneck (which it always is).
"""

import asyncio

from fastapi import APIRouter, HTTPException
from models.schemas import AnalyzeRequest, AnalysisResult, MLDiscoveryResult, DiscoveredCluster, CategoryAlignment
from pipelines.rule_based import run_rule_pipeline, find_positive_signals
from pipelines.llm_pipeline import run_llm_pipeline
from pipelines.ml_discovery import run_ml_discovery
from pipelines.merger import merge

router = APIRouter()


def _to_pydantic_ml(result) -> MLDiscoveryResult:
    """Convert ml_discovery dataclasses → Pydantic models for serialization."""
    return MLDiscoveryResult(
        clusters=[
            DiscoveredCluster(
                cluster_id=c.cluster_id,
                label=c.label,
                signals=c.signals,
                source_categories=c.source_categories,
            )
            for c in result.clusters
        ],
        category_alignments=[
            CategoryAlignment(
                category=a.category,
                status=a.status,
                cluster_ids=a.cluster_ids,
            )
            for a in result.category_alignments
        ],
        total_signals=result.total_signals,
        model_used=result.model_used,
    )


@router.post("/analyze", response_model=AnalysisResult)
async def analyze(req: AnalyzeRequest) -> AnalysisResult:
    try:
        loop = asyncio.get_event_loop()

        # Phase 1: rule-based, positive signals, and LLM all start together
        rule_task = loop.run_in_executor(None, run_rule_pipeline, req.jd_text)
        positive_task = loop.run_in_executor(None, find_positive_signals, req.jd_text)
        llm_task = loop.run_in_executor(None, run_llm_pipeline, req.jd_text, req.company_name)

        # Rule pipeline is CPU-bound regex — completes in milliseconds
        # Await it first so we can immediately start ML discovery
        rule_results, positive_signals = await asyncio.gather(rule_task, positive_task)

        # Phase 2: ML discovery starts while LLM is still running
        signal_dict = {cat: res.signals for cat, res in rule_results.items()}
        ml_task = loop.run_in_executor(None, run_ml_discovery, signal_dict)

        # Phase 3: wait for both LLM and ML to finish
        llm_result, ml_result_raw = await asyncio.gather(llm_task, ml_task)

        result = merge(rule_results, llm_result, positive_signals)
        result.ml_discovery = _to_pydantic_ml(ml_result_raw)
        return result

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
