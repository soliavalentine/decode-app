"""
Score merger: combines rule-based and LLM pipeline outputs into a single result.

Weighting rationale
-------------------
Rule-based pipeline (40%)
  - High precision for exact keyword matches (visa sponsorship, GPA, etc.)
  - No hallucination risk; signals are always explainable
  - But: misses context, can't distinguish ironic/negated use, limited recall

Claude API pipeline (60%)
  - Superior at reading context, tone, and implicit framing
  - Catches bias that has no simple keyword (e.g., "we move fast" culture fit)
  - Higher weight because it generalizes; calibrated confidence adjusts this further

When Claude returns low confidence (< 0.6), we shift weight toward rule-based
to avoid over-relying on uncertain LLM output.
"""

from __future__ import annotations

from models.schemas import AnalysisResult, CategoryScore, PipelineWeights
from pipelines.rule_based import RuleResult
from pipelines.llm_pipeline import LLMResult

CATEGORIES = [
    "credential_inflation",
    "exclusionary_language",
    "socioeconomic_gatekeeping",
    "gendered_language",
    "hidden_qualifiers",
]

# Base weights — adjusted dynamically by LLM confidence
BASE_RULE_WEIGHT = 0.40
BASE_LLM_WEIGHT = 0.60


def _effective_weights(llm_confidence: float) -> tuple[float, float]:
    """
    Shift weight toward rule-based when LLM confidence is low.

    confidence=1.0  → (0.40, 0.60)  — full LLM trust
    confidence=0.5  → (0.65, 0.35)  — lean on rules
    confidence=0.0  → (0.90, 0.10)  — nearly all rules

    Linear interpolation between (base_rule, base_llm) at conf=1.0
    and (0.90, 0.10) at conf=0.0.
    """
    conf = max(0.0, min(1.0, llm_confidence))
    rule_w = BASE_RULE_WEIGHT + (1.0 - conf) * (0.90 - BASE_RULE_WEIGHT)
    llm_w = 1.0 - rule_w
    return round(rule_w, 3), round(llm_w, 3)


def merge(
    rule_results: dict[str, RuleResult],
    llm_result: LLMResult,
    positive_signals: list[str],
) -> AnalysisResult:
    rule_w, llm_w = _effective_weights(llm_result.confidence)

    category_scores: dict[str, CategoryScore] = {}
    weighted_scores: list[float] = []

    for cat in CATEGORIES:
        rule_res = rule_results.get(cat, RuleResult(score=0.0))
        llm_cat = llm_result.category_scores.get(cat, {})
        llm_score = float(llm_cat.get("score", 0.0))
        llm_signals: list[str] = llm_cat.get("signals", [])

        merged_score = round(rule_res.score * rule_w + llm_score * llm_w, 2)
        merged_score = max(0.0, min(10.0, merged_score))

        # De-duplicate signals, rule-based first (they're exact matches)
        seen: set[str] = set()
        combined_signals: list[str] = []
        for sig in rule_res.signals + llm_signals:
            sig_lower = sig.lower()
            if sig_lower not in seen:
                seen.add(sig_lower)
                combined_signals.append(sig)

        category_scores[cat] = CategoryScore(
            score=merged_score,
            rule_score=round(rule_res.score, 2),
            llm_score=round(llm_score, 2),
            signals=combined_signals,
        )
        weighted_scores.append(merged_score)

    # Overall score: average of 5 category scores scaled to 0–100
    overall = round(sum(weighted_scores) / len(weighted_scores) * 10, 1)
    overall = max(0.0, min(100.0, overall))

    return AnalysisResult(
        overall_bias_score=overall,
        category_scores=category_scores,
        you_actually_qualify=llm_result.you_actually_qualify,
        most_egregious_signal=llm_result.most_egregious_signal,
        positive_signals=positive_signals,
        pipeline_weights=PipelineWeights(rule_based=rule_w, llm=llm_w),
    )
