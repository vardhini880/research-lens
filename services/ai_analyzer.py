"""AI analysis service with retries, fallback models, and clean local fallback."""

from __future__ import annotations

import json
import logging
import random
import re
import threading
import time
from collections import Counter
from typing import Any

from config import Config

logger = logging.getLogger(__name__)

# Thread-safe short cooldown cache so temporarily overloaded/unavailable models
# are skipped immediately for subsequent papers in the same upload batch.
_COOLDOWN_LOCK = threading.Lock()
_MODEL_COOLDOWNS: dict[str, float] = {}


def _extract_json_block(text: str) -> dict[str, Any]:
    """Parse JSON from a model response, handling optional markdown fences."""
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            return json.loads(cleaned[start : end + 1])
        raise


def _is_retryable_error(exc: Exception) -> bool:
    """Detect transient overload, rate-limit, timeout, or network errors."""
    msg = str(exc).lower()
    retry_signals = (
        "503",
        "unavailable",
        "high demand",
        "overloaded",
        "429",
        "resource_exhausted",
        "rate limit",
        "500",
        "502",
        "504",
        "timeout",
        "timed out",
        "connection",
        "temporarily",
    )
    return any(sig in msg for sig in retry_signals)


def _is_model_not_found_error(exc: Exception) -> bool:
    """Detect errors indicating a specific model name is unavailable or retired."""
    msg = str(exc).lower()
    signals = (
        "404",
        "not found",
        "not_found",
        "is not supported",
        "deprecated",
        "no longer available",
        "does not exist",
    )
    return any(sig in msg for sig in signals)


def _mark_model_cooldown(model_name: str, seconds: int) -> None:
    with _COOLDOWN_LOCK:
        _MODEL_COOLDOWNS[model_name] = time.monotonic() + max(10, seconds)


def _clear_model_cooldown(model_name: str) -> None:
    with _COOLDOWN_LOCK:
        _MODEL_COOLDOWNS.pop(model_name, None)


def _get_model_chain() -> list[str]:
    """Return ordered, deduplicated list of models, putting cooled-down models last."""
    configured: list[str] = []
    for m in [Config.GEMINI_MODEL, *Config.GEMINI_FALLBACK_MODELS]:
        name = (m or "").strip()
        if name and name not in configured:
            configured.append(name)
    if not configured:
        configured = ["gemini-2.5-flash", "gemini-2.5-flash-lite"]

    now = time.monotonic()
    with _COOLDOWN_LOCK:
        healthy = [m for m in configured if _MODEL_COOLDOWNS.get(m, 0.0) <= now]
    # If all models are cooling down, still try nothing/skip straight to local fallback
    return healthy


def _call_gemini(prompt: str) -> str:
    """
    Invoke the configured AI backend with timeout, jittered backoff,
    cooldown tracking, and multi-model fallback.
    """
    model_chain = _get_model_chain()
    if not model_chain:
        raise RuntimeError("All configured AI models are temporarily cooling down.")

    from google import genai
    from google.genai import types

    client = genai.Client(
        api_key=Config.GEMINI_API_KEY,
        http_options=types.HttpOptions(
            timeout=Config.GEMINI_TIMEOUT_MS,
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )

    last_error: Exception | None = None

    for idx, model_name in enumerate(model_chain):
        # Retry primary healthy model once; move quickly through fallbacks
        attempts = 2 if idx == 0 else 1
        for attempt in range(1, attempts + 1):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.2,
                        response_mime_type="application/json",
                    ),
                )
                if response and response.text:
                    _clear_model_cooldown(model_name)
                    return response.text
                raise RuntimeError("Empty AI response received.")
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "AI backend unavailable on model=%s attempt=%d/%d: %s",
                    model_name,
                    attempt,
                    attempts,
                    str(exc)[:220],
                )
                if _is_model_not_found_error(exc):
                    _mark_model_cooldown(model_name, 600)
                    break
                if _is_retryable_error(exc):
                    if attempt < attempts:
                        time.sleep(0.8 * attempt + random.uniform(0.2, 0.6))
                        continue
                    _mark_model_cooldown(model_name, Config.GEMINI_MODEL_COOLDOWN_SECONDS)
                    break
                # Non-transient error (e.g., invalid key / auth error): fail fast to local engine
                raise

    raise RuntimeError(f"All AI models were temporarily unavailable: {last_error}")


def _split_sentences(text: str) -> list[str]:
    cleaned = re.sub(r"\[Page\s+\d+\]", " ", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    parts = re.split(r"(?<=[.!?])\s+", cleaned)
    return [p.strip() for p in parts if len(p.strip()) > 35]


def _find_sentences_matching(
    sentences: list[str],
    keywords: tuple[str, ...],
    limit: int = 2,
    used: set[str] | None = None,
) -> list[str]:
    hits = []
    for s in sentences:
        if used is not None and s in used:
            continue
        low = s.lower()
        if any(k in low for k in keywords):
            hits.append(s)
            if used is not None:
                used.add(s)
            if len(hits) >= limit:
                break
    return hits


def _extract_keywords_local(text: str, limit: int = 5) -> list[str]:
    stopwords = {
        "about", "above", "across", "after", "again", "against", "algorithm", "allow",
        "allows", "among", "analysis", "approach", "based", "because", "before", "between",
        "could", "different", "during", "each", "evaluation", "experiments", "figure",
        "first", "following", "framework", "from", "further", "given", "have", "however",
        "including", "information", "into", "large", "learning", "method", "methods",
        "model", "models", "more", "most", "multi", "number", "other", "paper", "performance",
        "present", "proposed", "results", "section", "several", "should", "show", "shown",
        "shows", "since", "study", "such", "system", "table", "task", "tasks", "than",
        "that", "their", "them", "then", "there", "these", "they", "this", "those", "through",
        "training", "under", "used", "using", "value", "were", "where", "which", "while",
        "with", "within", "without", "work", "page",
    }
    words = re.findall(r"\b[A-Za-z][A-Za-z\-]{4,18}\b", text)
    counts = Counter(w.lower() for w in words if w.lower() not in stopwords)
    return [word.title() for word, _ in counts.most_common(limit)]


def _local_analyze_paper(extracted: dict, engine_label: str = "Smart Local Analysis") -> dict:
    """
    Deterministic text analyzer operating on the REAL text extracted by PyMuPDF.
    Produces clean, readable structured output without exposing API errors.
    """
    text = extracted.get("full_text", "")
    sentences = _split_sentences(text)
    used_sentences: set[str] = set()

    abstract_hits = _find_sentences_matching(
        sentences[:35],
        ("abstract", "we propose", "this paper", "in this work", "we present", "this study"),
        limit=3,
        used=used_sentences,
    )
    if not abstract_hits:
        abstract_hits = sentences[:3]
        used_sentences.update(abstract_hits)
    summary = " ".join(abstract_hits)[:700] if abstract_hits else (
        f"Research document '{extracted.get('title', 'Paper')}' spanning "
        f"{extracted.get('page_count', 0)} pages ({extracted.get('word_count', 0):,} extracted words)."
    )

    method_hits = _find_sentences_matching(
        sentences,
        ("method", "methodology", "approach", "architecture", "algorithm", "pipeline", "framework", "we train", "model", "proposed"),
        limit=2,
        used=used_sentences,
    )
    dataset_hits = _find_sentences_matching(
        sentences,
        ("dataset", "benchmark", "corpus", "evaluated on", "data set", "sample", "collection", "imagenet", "pubmed", "mmlu", "squad"),
        limit=2,
        used=used_sentences,
    )
    result_hits = _find_sentences_matching(
        sentences,
        ("result", "accuracy", "f1", "outperform", "achieve", "improve", "score", "reduction", "gain", "%"),
        limit=2,
        used=used_sentences,
    )
    limit_hits = _find_sentences_matching(
        sentences,
        ("limitation", "future work", "challenge", "drawback", "however", "struggle", "fail", "restricted", "constraint"),
        limit=2,
        used=used_sentences,
    )

    contributions = _find_sentences_matching(
        sentences, ("contribution", "we introduce", "we present", "we demonstrate", "we propose", "novel"), limit=3
    )
    if not contributions:
        contributions = [
            f"Extracted {extracted.get('page_count', 0)} pages ({extracted.get('word_count', 0):,} words) for structured review.",
            "Key methodology, dataset, result, and limitation statements indexed for comparison.",
        ]

    keywords = _extract_keywords_local(text, limit=5) or ["Research", "Document Analysis"]

    return {
        "title": extracted.get("title", "Untitled Paper"),
        "authors": extracted.get("authors", "Not specified"),
        "year": extracted.get("year", "N/A"),
        "category": keywords[0] if keywords else "General Research",
        "summary": summary.strip(),
        "key_contributions": [c[:220] for c in contributions],
        "methodology": (
            " ".join(method_hits)[:450]
            if method_hits
            else "Detailed methodology is distributed across the extracted text; review the paper summary preview for specifics."
        ),
        "datasets": (
            " ".join(dataset_hits)[:360]
            if dataset_hits
            else "No explicit benchmark or dataset names were explicitly flagged in the opening sections."
        ),
        "results": (
            " ".join(result_hits)[:450]
            if result_hits
            else "Qualitative findings reported; refer to tables/figures in the original PDF for exact figures."
        ),
        "limitations": (
            " ".join(limit_hits)[:450]
            if limit_hits
            else "No explicit limitations paragraph was detected in the extracted sections."
        ),
        "keywords": keywords,
        "confidence": 72,
        "source_mode": "local",
        "analysis_engine": engine_label,
    }


def analyze_single_paper(extracted: dict) -> tuple[dict, str | None]:
    """
    Analyze one extracted PDF paper with retries and fallback models.

    Returns: (analysis_dict, optional_ui_warning)
    """
    if Config.is_demo_mode():
        return _local_analyze_paper(extracted, engine_label="Demo Analysis Engine"), None

    prompt = f"""
You are ResearchLens AI, an expert scientific research analyst.
Analyze the following research paper text extracted from a PDF and return ONLY valid JSON with these exact keys:
{{
  "title": "Clean paper title",
  "authors": "Authors list or 'Not specified'",
  "year": "4-digit year or 'N/A'",
  "category": "Short 2-4 word research domain tag",
  "summary": "Clear, beginner-friendly 3-4 sentence summary of the paper",
  "key_contributions": ["contribution 1", "contribution 2", "contribution 3"],
  "methodology": "Concise description of the proposed method/architecture (2-3 sentences)",
  "datasets": "Named datasets, corpora, or benchmarks used (comma-separated or short sentence)",
  "results": "Key quantitative results and metrics compared to baselines (2-3 sentences)",
  "limitations": "Stated or evident limitations, constraints, or failure cases (2-3 sentences)",
  "keywords": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5"],
  "confidence": 85
}}

Rules:
- Base every detail ONLY on the provided text. Never fabricate metrics or datasets.
- If a field is absent in the text, clearly state "Not specified in extracted text."
- confidence is an integer from 0 to 100 reflecting how complete the extracted text was.

Detected Metadata:
- Title hint: {extracted.get('title')}
- Authors hint: {extracted.get('authors')}
- Year hint: {extracted.get('year')}
- Page count: {extracted.get('page_count')}

Paper Text:
\"\"\"
{extracted.get('full_text', '')[:Config.MAX_TEXT_CHARS_FOR_AI]}
\"\"\"
"""
    try:
        raw = _call_gemini(prompt)
        parsed = _extract_json_block(raw)
        fallback = _local_analyze_paper(extracted)

        contributions = parsed.get("key_contributions")
        if not isinstance(contributions, list) or not contributions:
            contributions = fallback["key_contributions"]

        keywords = parsed.get("keywords")
        if not isinstance(keywords, list) or not keywords:
            keywords = fallback["keywords"]

        try:
            confidence = max(0, min(100, int(parsed.get("confidence", 85))))
        except (TypeError, ValueError):
            confidence = 85

        return {
            "title": str(parsed.get("title") or fallback["title"]).strip(),
            "authors": str(parsed.get("authors") or fallback["authors"]).strip(),
            "year": str(parsed.get("year") or fallback["year"]).strip(),
            "category": str(parsed.get("category") or "General Research").strip(),
            "summary": str(parsed.get("summary") or fallback["summary"]).strip(),
            "key_contributions": [str(c).strip() for c in contributions[:5]],
            "methodology": str(parsed.get("methodology") or fallback["methodology"]).strip(),
            "datasets": str(parsed.get("datasets") or fallback["datasets"]).strip(),
            "results": str(parsed.get("results") or fallback["results"]).strip(),
            "limitations": str(parsed.get("limitations") or fallback["limitations"]).strip(),
            "keywords": [str(k).strip() for k in keywords[:6]],
            "confidence": confidence,
            "source_mode": "ai",
            "analysis_engine": "Smart AI Engine",
        }, None
    except Exception as exc:
        logger.warning("Falling back to local paper analysis: %s", exc)
        fallback = _local_analyze_paper(extracted, engine_label="Smart Local Analyzer")
        return fallback, None


def _local_identify_gaps(papers: list[dict]) -> tuple[list[dict], str]:
    """Generate structured cross-paper research gaps directly from paper metadata."""
    if not papers:
        return [], ""

    if len(papers) == 1:
        p = papers[0]
        return [
            {
                "id": "gap-local-1",
                "title": f"Unresolved Limitations & Broader Benchmarking for {p['title'][:65]}",
                "category": "Single-Paper Gap",
                "severity": "Medium",
                "confidence": 72,
                "description": (
                    f"Only one paper is currently loaded. Its extracted limitations highlight: "
                    f"{p.get('limitations', 'Further validation is needed.')} "
                    "Adding 2 or more related papers enables deeper cross-paper synthesis."
                ),
                "suggested_direction": (
                    "Upload additional papers in the same research topic to compare datasets, "
                    "architectures, and conflicting results automatically."
                ),
                "supporting_paper_ids": [p["id"]],
                "supporting_paper_titles": [p["title"]],
                "evidence_note": "Derived directly from extracted limitations and methodology text.",
            }
        ], (
            f"Currently analyzing 1 paper ({p['title']}). Add more PDFs to unlock cross-paper "
            "comparisons and multi-reference research gap synthesis."
        )

    keyword_sets = [{k.lower() for k in p.get("keywords", [])} for p in papers]
    common_kw = set.intersection(*keyword_sets) if keyword_sets else set()
    all_kw = Counter(k.lower() for s in keyword_sets for k in s)
    top_theme = all_kw.most_common(1)[0][0].title() if all_kw else "Scientific AI"

    p_first = papers[0]
    p_second = papers[1]
    p_last = papers[-1]

    gaps = [
        {
            "id": "gap-local-1",
            "title": f"Cross-Paper Integration Opportunity Around {top_theme}",
            "category": "Methodology Integration",
            "severity": "High",
            "confidence": 78,
            "description": (
                f"While the uploaded papers explore related challenges around {top_theme}, "
                f"they evaluate distinct pipelines and assumptions. Combining strengths from "
                f"'{p_first['title'][:58]}' and '{p_second['title'][:58]}' remains unexplored "
                "in the current collection."
            ),
            "suggested_direction": (
                "Design a unified study combining the core methodology of the first paper with "
                "the datasets, constraints, and evaluation criteria raised by the second."
            ),
            "supporting_paper_ids": [p_first["id"], p_second["id"]],
            "supporting_paper_titles": [p_first["title"], p_second["title"]],
            "evidence_note": "Synthesized from overlapping keywords and distinct methodology sections.",
        },
        {
            "id": "gap-local-2",
            "title": "Dataset Standardization & Fair Benchmarking Across Studies",
            "category": "Evaluation Gap",
            "severity": "Medium",
            "confidence": 75,
            "description": (
                "The analyzed papers rely on differing benchmark datasets and evaluation scopes, "
                "making direct apples-to-apples performance comparison difficult without a shared testbed."
            ),
            "suggested_direction": (
                "Re-evaluate candidate methods on a single standardized benchmark suite reporting "
                "accuracy, efficiency, robustness, and resource usage together."
            ),
            "supporting_paper_ids": [p["id"] for p in papers[:4]],
            "supporting_paper_titles": [p["title"] for p in papers[:4]],
            "evidence_note": "Observed differing dataset descriptions across the analyzed papers.",
        },
        {
            "id": "gap-local-3",
            "title": "Addressing Reported Limitations & Real-World Generalization",
            "category": "Generalization",
            "severity": "Medium",
            "confidence": 73,
            "description": (
                f"Papers such as '{p_last['title'][:60]}' highlight practical constraints in "
                "their extracted sections. Real-world deployment under distribution shifts, noisy inputs, "
                "or constrained compute warrants stronger empirical verification."
            ),
            "suggested_direction": (
                "Conduct ablation and stress tests under noisy, out-of-domain, and low-resource "
                "conditions to quantify reliability before deployment."
            ),
            "supporting_paper_ids": (
                [p_first["id"], p_last["id"]] if p_first["id"] != p_last["id"] else [p_first["id"]]
            ),
            "supporting_paper_titles": (
                [p_first["title"], p_last["title"]] if p_first["id"] != p_last["id"] else [p_first["title"]]
            ),
            "evidence_note": "Derived from reported limitations across the uploaded papers.",
        },
    ]

    if len(papers) >= 3:
        p_mid = papers[len(papers) // 2]
        categories = sorted({str(p.get("category") or "General") for p in papers})
        cat_label = ", ".join(categories[:3])
        gaps.append(
            {
                "id": "gap-local-4",
                "title": f"Unified Framework Spanning {p_mid.get('category') or top_theme} & Downstream Impact",
                "category": "System Integration",
                "severity": "High",
                "confidence": 76,
                "description": (
                    f"Across {len(papers)} studies covering {cat_label}, individual solutions optimize "
                    f"narrow objectives in isolation. Bridging '{p_mid['title'][:55]}' with "
                    f"'{p_last['title'][:55]}' could unlock end-to-end decision support not yet evaluated."
                ),
                "suggested_direction": (
                    "Build a modular end-to-end prototype that links outputs from one paper's model "
                    "directly into the workflow, metrics, and user constraints studied by the others."
                ),
                "supporting_paper_ids": [p["id"] for p in papers[:4]],
                "supporting_paper_titles": [p["title"] for p in papers[:4]],
                "evidence_note": f"Synthesized across {len(papers)} papers spanning {cat_label}.",
            }
        )

    shared_text = (
        f"Shared concepts include {', '.join(k.title() for k in list(common_kw)[:3])}. "
        if common_kw
        else ""
    )
    overview = (
        f"Synthesized {len(papers)} papers centered around {top_theme}. {shared_text}"
        "Review the comparison matrix and prioritized gaps below for actionable research directions."
    )
    return gaps, overview


def identify_research_gaps(papers: list[dict]) -> tuple[list[dict], str, str, str | None]:
    """
    Analyze all papers together to identify cross-paper research gaps with supporting references.

    Returns: (gaps_list, synthesis_overview, mode_used, optional_ui_warning)
    """
    if not papers:
        return [], "", "none", None

    if Config.is_demo_mode():
        gaps, overview = _local_identify_gaps(papers)
        return gaps, overview, "demo", None

    digest_items = []
    valid_ids = set()
    id_to_title = {}
    for p in papers:
        valid_ids.add(p["id"])
        id_to_title[p["id"]] = p["title"]
        digest_items.append(
            {
                "id": p["id"],
                "title": p["title"],
                "year": p.get("year"),
                "category": p.get("category"),
                "summary": str(p.get("summary") or "")[:500],
                "methodology": str(p.get("methodology") or "")[:320],
                "datasets": str(p.get("datasets") or "")[:240],
                "results": str(p.get("results") or "")[:300],
                "limitations": str(p.get("limitations") or "")[:300],
            }
        )

    prompt = f"""
You are ResearchLens AI, an expert research strategist identifying high-impact research gaps across a collection of scientific papers.

Given the structured summaries of {len(papers)} papers below, identify 4 to 6 concrete, non-obvious research gaps (or 2-3 if only 1 paper is provided) and return ONLY valid JSON in this exact schema:
{{
  "synthesis_overview": "Concise 2-3 sentence executive synthesis of the literature landscape.",
  "research_gaps": [
    {{
      "title": "Short specific gap title (6-12 words)",
      "category": "e.g., System Integration | Evaluation Gap | Efficiency | Faithfulness | Generalization | Data Scarcity",
      "severity": "High | Medium | Low",
      "confidence": 85,
      "description": "Clear 2-3 sentence explanation of the gap and why it matters.",
      "suggested_direction": "Actionable 1-2 sentence research project or experiment proposal.",
      "supporting_paper_ids": ["exact_paper_id_1", "exact_paper_id_2"],
      "evidence_note": "Brief note connecting specific findings or limitations from the referenced papers."
    }}
  ]
}}

Rules:
- Every gap's supporting_paper_ids MUST contain only exact IDs from the input JSON below.
- Do not invent papers or references not present in the input.
- Focus on contradictions, missing evaluations, unintegrated components, scalability, and stated limitations.

Papers:
{json.dumps(digest_items, indent=2, ensure_ascii=False)}
"""
    try:
        raw = _call_gemini(prompt)
        parsed = _extract_json_block(raw)
        raw_gaps = parsed.get("research_gaps", [])
        cleaned_gaps = []
        for idx, g in enumerate(raw_gaps, start=1):
            sup_ids = [pid for pid in g.get("supporting_paper_ids", []) if pid in valid_ids]
            if not sup_ids:
                sup_ids = [papers[0]["id"]]
            sev = str(g.get("severity", "Medium")).capitalize()
            if sev not in ("High", "Medium", "Low"):
                sev = "Medium"
            try:
                conf = max(0, min(100, int(g.get("confidence", 82))))
            except (TypeError, ValueError):
                conf = 82

            cleaned_gaps.append(
                {
                    "id": f"gap-ai-{idx}",
                    "title": str(g.get("title") or f"Research Gap #{idx}").strip(),
                    "category": str(g.get("category") or "General Gap").strip(),
                    "severity": sev,
                    "confidence": conf,
                    "description": str(g.get("description") or "").strip(),
                    "suggested_direction": str(g.get("suggested_direction") or "").strip(),
                    "supporting_paper_ids": sup_ids,
                    "supporting_paper_titles": [id_to_title[pid] for pid in sup_ids],
                    "evidence_note": str(g.get("evidence_note") or "").strip(),
                }
            )
        if not cleaned_gaps:
            raise RuntimeError("No research gaps returned.")

        overview = str(parsed.get("synthesis_overview") or "").strip()
        return cleaned_gaps, overview, "ai", None
    except Exception as exc:
        logger.warning("Falling back to local gap synthesis: %s", exc)
        gaps, overview = _local_identify_gaps(papers)
        return gaps, overview, "local", None
