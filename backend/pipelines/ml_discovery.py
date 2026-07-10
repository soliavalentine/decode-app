"""
ML Discovery pipeline — BERTopic + sentence-transformers.

Takes the bias signal phrases already extracted by the rule-based pipeline,
embeds them with all-MiniLM-L6-v2, clusters with BERTopic (HDBSCAN under
the hood), then compares the discovered clusters against our 5 predefined
categories to surface agreement / divergence.

Runs 100% locally — no API calls needed.

First call downloads ~80 MB model to ~/.cache/huggingface (cached thereafter).
"""

import logging
from dataclasses import dataclass, field

import numpy as np

logger = logging.getLogger(__name__)

CATEGORIES = [
    "credential_inflation",
    "exclusionary_language",
    "socioeconomic_gatekeeping",
    "gendered_language",
    "hidden_qualifiers",
]

# Lazy-loaded so startup stays fast
_st_model = None


def _get_st_model():
    global _st_model
    if _st_model is None:
        from sentence_transformers import SentenceTransformer
        _st_model = SentenceTransformer("all-MiniLM-L6-v2")
    return _st_model


# ---------------------------------------------------------------------------
# Data structures (plain dataclasses — converted to Pydantic in schemas.py)
# ---------------------------------------------------------------------------

@dataclass
class DiscoveredCluster:
    cluster_id: int
    label: str                                # representative signal phrase
    signals: list[str] = field(default_factory=list)
    source_categories: list[str] = field(default_factory=list)


@dataclass
class CategoryAlignment:
    category: str
    status: str                               # "agrees" | "diverges" | "noise" | "insufficient"
    cluster_ids: list[int] = field(default_factory=list)


@dataclass
class MLDiscoveryResult:
    clusters: list[DiscoveredCluster]
    category_alignments: list[CategoryAlignment]
    total_signals: int
    model_used: str = "all-MiniLM-L6-v2"


# ---------------------------------------------------------------------------
# Main entry point (sync — run via run_in_executor)
# ---------------------------------------------------------------------------

def run_ml_discovery(rule_signals: dict[str, list[str]]) -> MLDiscoveryResult:
    """
    rule_signals: { "credential_inflation": ["rockstar", ...], ... }
    Returns cluster structure + per-category agreement/divergence.
    """
    # Flatten + deduplicate while preserving source category
    seen: set[str] = set()
    signals: list[str] = []
    signal_cats: list[str] = []

    for cat in CATEGORIES:
        for sig in rule_signals.get(cat, []):
            key = sig.lower().strip()
            if key and key not in seen:
                seen.add(key)
                signals.append(sig.strip())
                signal_cats.append(cat)

    _insufficient = MLDiscoveryResult(
        clusters=[],
        category_alignments=[
            CategoryAlignment(cat, "insufficient") for cat in CATEGORIES
        ],
        total_signals=len(signals),
    )

    if len(signals) < 3:
        return _insufficient

    # Embed
    try:
        embeddings = _get_st_model().encode(signals, show_progress_bar=False)
    except Exception as exc:
        logger.warning("sentence-transformers embedding failed: %s", exc)
        return _insufficient

    # Cluster (BERTopic when we have enough signals, sklearn fallback otherwise)
    try:
        labels = _cluster(signals, embeddings)
    except Exception as exc:
        logger.warning("Clustering failed: %s", exc)
        return _insufficient

    # Build cluster objects
    clusters_map: dict[int, DiscoveredCluster] = {}
    for sig, cat, cid in zip(signals, signal_cats, labels):
        if cid not in clusters_map:
            clusters_map[cid] = DiscoveredCluster(cluster_id=cid, label=sig)
        clusters_map[cid].signals.append(sig)
        if cat not in clusters_map[cid].source_categories:
            clusters_map[cid].source_categories.append(cat)

    # Visible clusters (exclude HDBSCAN noise label -1)
    visible_clusters = [
        c for cid, c in sorted(clusters_map.items()) if cid != -1
    ]

    # Per-category alignment
    alignments: list[CategoryAlignment] = []
    for cat in CATEGORIES:
        cat_cids = list({
            cid
            for sig, c, cid in zip(signals, signal_cats, labels)
            if c == cat
        })
        real_cids = [c for c in cat_cids if c != -1]

        if not cat_cids:
            status = "insufficient"
        elif not real_cids:
            status = "noise"
        elif len(real_cids) == 1:
            status = "agrees"
        else:
            status = "diverges"

        alignments.append(CategoryAlignment(
            category=cat,
            status=status,
            cluster_ids=real_cids,
        ))

    return MLDiscoveryResult(
        clusters=visible_clusters,
        category_alignments=alignments,
        total_signals=len(signals),
    )


# ---------------------------------------------------------------------------
# Clustering helpers
# ---------------------------------------------------------------------------

def _cluster(signals: list[str], embeddings: np.ndarray) -> list[int]:
    if len(signals) >= 8:
        try:
            return _bertopic_cluster(signals, embeddings)
        except Exception as exc:
            logger.warning("BERTopic failed (%s) — using AgglomerativeClustering", exc)
    return _agglomerative_cluster(embeddings, n_clusters=max(2, min(3, len(signals) // 2)))


def _bertopic_cluster(signals: list[str], embeddings: np.ndarray) -> list[int]:
    from bertopic import BERTopic
    from hdbscan import HDBSCAN
    from umap import UMAP

    n = len(signals)
    topic_model = BERTopic(
        umap_model=UMAP(
            n_neighbors=min(5, n - 1),
            n_components=min(2, n - 1),
            metric="cosine",
            random_state=42,
        ),
        hdbscan_model=HDBSCAN(
            min_cluster_size=2,
            min_samples=1,
            prediction_data=True,
        ),
        min_topic_size=2,
        verbose=False,
        calculate_probabilities=False,
    )
    topics, _ = topic_model.fit_transform(signals, embeddings)
    return [int(t) for t in topics]


def _agglomerative_cluster(embeddings: np.ndarray, n_clusters: int) -> list[int]:
    from sklearn.cluster import AgglomerativeClustering
    n_clusters = max(2, min(n_clusters, len(embeddings) - 1))
    return AgglomerativeClustering(
        n_clusters=n_clusters, metric="cosine", linkage="average"
    ).fit_predict(embeddings).tolist()
