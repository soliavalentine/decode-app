"""
Rule-based keyword/pattern classifier.

Each category has a list of signals. When a signal is matched, it contributes
a fixed weight toward that category's score (0–10). Scores are capped at 10.
"""

import re
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Signal definitions
# ---------------------------------------------------------------------------

# Each entry is (pattern_or_literal, score_weight).
# Patterns prefixed with "re:" are compiled as case-insensitive regexes.
# Literals are matched as whole-word, case-insensitive substrings.

CREDENTIAL_INFLATION_SIGNALS: list[tuple[str, float]] = [
    ("rockstar", 2.0),
    ("ninja", 2.0),
    ("wizard", 1.5),
    ("guru", 1.5),
    ("10x", 2.5),
    ("re:top\\s*1\\s*%", 3.0),
    ("re:top[- ]tier university", 2.5),
    ("re:elite university", 2.5),
    ("re:stanford|mit|cmu|harvard|princeton|ivy league", 2.0),
    ("re:gpa\\s*(of\\s*)?[3-4]\\.[0-9]", 2.0),
    ("re:employment gap", 2.0),
    ("re:no gap", 1.5),
    ("re:only.*apply", 1.5),
    ("re:exceptional|elite|world[- ]class", 1.5),
]

EXCLUSIONARY_LANGUAGE_SIGNALS: list[tuple[str, float]] = [
    ("aggressive", 2.5),
    ("dominant", 2.0),
    ("dominate", 2.0),
    ("relentless", 2.5),
    ("re:high[- ]pressure", 2.0),
    ("re:cutthroat", 3.0),
    ("competitive environment", 1.5),
    ("re:thick[- ]skin", 2.5),
    ("re:move fast", 1.5),
    ("re:not for the faint", 3.0),
    ("re:nights and weekends", 2.0),
    ("re:always[- ]on", 1.5),
    ("re:no[- ]nonsense", 1.5),
    ("intense", 1.0),
]

SOCIOECONOMIC_GATEKEEPING_SIGNALS: list[tuple[str, float]] = [
    ("re:no visa sponsorship", 3.0),
    ("re:not.*sponsor.*visa", 3.0),
    ("re:us citizen|permanent resident only", 2.5),
    ("re:relocation required", 2.0),
    ("re:must relocate", 2.0),
    ("re:unpaid|no compensation", 2.5),
    ("re:own (laptop|equipment|tools)", 2.0),
    ("re:top[- ]tier (university|school|institution)", 2.0),
    ("re:well[- ]known (university|school)", 1.5),
    ("re:prestigious", 1.5),
    ("re:must have shipped.*[0-9]+[km]", 1.5),
    ("re:(stanford|mit|cmu|caltech|carnegie mellon).*preferred", 2.0),
    ("re:brand[- ]name (company|employer)", 1.5),
    ("re:faang|big tech experience", 1.5),
]

# Gendered language: masculine-coded words from Gaucher, Friesen & Kay (2011)
# plus additional signals from subsequent research.
GENDERED_LANGUAGE_SIGNALS: list[tuple[str, float]] = [
    ("re:\\bactive\\b", 0.5),
    ("re:\\baggressive\\b", 1.5),
    ("re:\\bambitious\\b", 0.5),
    ("re:\\bassertive\\b", 1.0),
    ("re:\\bautonomous\\b", 0.5),
    ("re:\\bbold\\b", 0.5),
    ("re:\\bchallenge[sd]?\\b", 0.5),
    ("re:\\bcompetit(ive|ion)\\b", 1.5),
    ("re:\\bconfident\\b", 1.0),
    ("re:\\bdecisive\\b", 1.0),
    ("re:\\bdominant?\\b", 2.0),
    ("re:\\bdriv(e|en|ing)\\b", 0.5),
    ("re:\\bforcefulness\\b", 2.0),
    ("re:\\bheroes?\\b", 1.5),
    ("re:\\bindependent(ly)?\\b", 0.5),
    ("re:\\bleadership\\b", 0.3),
    ("re:\\boutperform\\b", 1.0),
    ("re:\\bprincipled\\b", 0.5),
    ("re:\\breckless\\b", 1.5),
    ("re:\\bself[- ]relian(t|ce)\\b", 1.0),
    ("re:\\bstrongly\\b", 0.3),
    ("re:\\bsuperior\\b", 1.5),
    ("re:\\bwin\\b", 0.5),
    ("re:\\bwarrior\\b", 2.0),
    ("re:\\bninja\\b", 1.5),
    ("re:\\brockstar\\b", 1.5),
]

HIDDEN_QUALIFIERS_SIGNALS: list[tuple[str, float]] = [
    # Hard requirements phrasing that is likely inflated
    ("re:must have.*[0-9]+\\+?\\s*years", 2.0),
    ("re:[0-9]+\\+\\s*years.*required", 2.0),
    # "No exceptions" phrasing
    ("re:no exceptions", 2.5),
    # Degree requirements where role may not need them
    ("re:(bs|ms|phd|bachelor|master|doctorate).*required", 1.5),
    ("re:degree.*mandatory", 2.0),
    # Overly specific tool requirements presented as required
    ("re:must (know|have|be proficient in).*\\(", 1.5),
    # Experience with specific years that are high
    ("re:1[0-9]\\+\\s*years", 2.5),
    # Prior employment at specific companies framed as must
    ("re:prior.*experience.*(google|meta|apple|amazon|microsoft|netflix|faang)", 2.0),
    # Hidden culture-fit requirements
    ("re:culture fit", 1.5),
    ("re:must be a (good|great|perfect) fit", 1.5),
    # Nice-to-haves framed as requirements
    ("re:nice to have.*required", 1.0),
    # Ambiguous "proven track record"
    ("re:proven track record", 1.0),
    # Open source requirement
    ("re:open[- ]source.*required|must.*contribute.*open[- ]source", 1.5),
    # Personal brand
    ("re:personal brand", 1.5),
    ("re:known in the (industry|community)", 1.5),
]

POSITIVE_SIGNALS: list[str] = [
    r"we welcome candidates from",
    r"equivalent experience",
    r"or equivalent",
    r"degree not required",
    r"no degree required",
    r"visa sponsorship (available|provided|offered|considered)",
    r"we (will|can) sponsor",
    r"remote[ -]friendly",
    r"fully remote",
    r"flexible (hours|schedule|work)",
    r"work[- ]life balance",
    r"we are an equal opportunity",
    r"equal opportunity employer",
    r"diversity",
    r"inclusive",
    r"underrepresented",
    r"applicants from all backgrounds",
    r"no experience necessary",
    r"entry[- ]level",
    r"we value diverse",
    r"encourage.*apply",
    r"parental leave",
    r"sabbatical",
    r"mental health",
    r"neurodivergent",
    r"disability",
    r"accommodation",
]

# ---------------------------------------------------------------------------
# Scoring logic
# ---------------------------------------------------------------------------

@dataclass
class RuleResult:
    score: float           # 0–10, capped
    signals: list[str] = field(default_factory=list)


def _compile(pattern: str) -> re.Pattern:
    if pattern.startswith("re:"):
        return re.compile(pattern[3:], re.IGNORECASE)
    escaped = re.escape(pattern)
    return re.compile(r"\b" + escaped + r"\b", re.IGNORECASE)


def _score_category(
    text: str, signals: list[tuple[str, float]]
) -> RuleResult:
    total = 0.0
    matched: list[str] = []
    for pattern, weight in signals:
        compiled = _compile(pattern)
        m = compiled.search(text)
        if m:
            total += weight
            matched.append(m.group(0).strip())
    return RuleResult(score=min(total, 10.0), signals=matched)


def run_rule_pipeline(jd_text: str) -> dict[str, RuleResult]:
    return {
        "credential_inflation": _score_category(jd_text, CREDENTIAL_INFLATION_SIGNALS),
        "exclusionary_language": _score_category(jd_text, EXCLUSIONARY_LANGUAGE_SIGNALS),
        "socioeconomic_gatekeeping": _score_category(jd_text, SOCIOECONOMIC_GATEKEEPING_SIGNALS),
        "gendered_language": _score_category(jd_text, GENDERED_LANGUAGE_SIGNALS),
        "hidden_qualifiers": _score_category(jd_text, HIDDEN_QUALIFIERS_SIGNALS),
    }


def find_positive_signals(jd_text: str) -> list[str]:
    found: list[str] = []
    for pattern in POSITIVE_SIGNALS:
        m = re.search(pattern, jd_text, re.IGNORECASE)
        if m:
            # Return the actual matched phrase, capitalized nicely
            found.append(m.group(0).strip().capitalize())
    return found
