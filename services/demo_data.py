"""Built-in sample research papers and gap analysis for Demo Mode."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_demo_state() -> dict:
    """Return a realistic, clearly labeled sample dataset for ResearchLens AI."""
    timestamp = _now_iso()

    papers = [
        {
            "id": "demo-paper-1",
            "filename": "Adaptive_RAG_MultiHop_QA_2025.pdf",
            "title": "Adaptive Retrieval-Augmented Generation for Multi-Hop Scientific QA",
            "authors": "A. Patel, L. Chen, M. Alvarez",
            "year": "2025",
            "page_count": 14,
            "word_count": 8420,
            "char_count": 56310,
            "uploaded_at": timestamp,
            "source_mode": "demo",
            "analysis_engine": "Sample Demo Dataset",
            "category": "RAG & Knowledge Systems",
            "summary": (
                "This paper introduces an adaptive retrieval router that dynamically chooses between "
                "zero-retrieval, single-step dense retrieval, and iterative multi-hop graph retrieval "
                "based on query complexity estimation. Evaluated across scientific question-answering "
                "benchmarks, the method cuts unnecessary retrieval calls by 41% while improving exact "
                "match accuracy on complex cross-document queries compared to fixed top-k pipelines."
            ),
            "key_contributions": [
                "Lightweight confidence-aware complexity classifier for routing retrieval depth.",
                "Hybrid dense + citation-graph retrieval loop with early stopping criteria.",
                "Empirical latency-accuracy Pareto frontier analysis across 3 scientific QA datasets.",
            ],
            "methodology": (
                "Two-stage adaptive pipeline: a fine-tuned DeBERTa-v3 query router predicts hop count "
                "(0, 1, or multi-hop), dispatching queries to either a frozen LLM, BM25+BGE hybrid "
                "retriever, or iterative sub-question decomposer with citation-graph expansion."
            ),
            "datasets": "PubMedQA, BioASQ-11, SciFact, and an internal 2.4k multi-hop arXiv QA subset.",
            "results": (
                "Achieved 78.4% F1 on SciFact (+4.2% over fixed RAG), 71.8% accuracy on BioASQ "
                "multi-hop questions, and reduced average end-to-end latency from 3.4s to 1.9s "
                "(41% fewer retrieval calls)."
            ),
            "limitations": (
                "Evaluated exclusively on English biomedical and CS abstracts; router calibration "
                "degrades on noisy OCR PDFs and does not verify numeric table claims accurately."
            ),
            "keywords": ["RAG", "Multi-Hop QA", "Query Routing", "Citation Graph", "Efficiency"],
            "confidence": 92,
            "preview_text": (
                "Abstract: Fixed retrieval-augmented generation (RAG) pipelines retrieve the same "
                "number of passages regardless of question complexity, introducing latency and noise "
                "for simple queries while under-retrieving for multi-hop reasoning tasks..."
            ),
            "warnings": [],
        },
        {
            "id": "demo-paper-2",
            "filename": "LoRA_Quantized_Domain_Adaptation_2024.pdf",
            "title": "Rank-Dynamic Low-Rank Adaptation for Resource-Constrained Domain Tuning",
            "authors": "R. Nakamura, S. Gupta, K. Okafor",
            "year": "2024",
            "page_count": 11,
            "word_count": 6890,
            "char_count": 46120,
            "uploaded_at": timestamp,
            "source_mode": "demo",
            "analysis_engine": "Sample Demo Dataset",
            "category": "Efficient Fine-Tuning",
            "summary": (
                "The authors propose Rank-Dynamic LoRA (RD-LoRA), a parameter-efficient fine-tuning "
                "method that reallocates adapter ranks across transformer layers during training using "
                "gradient sensitivity scores. Combined with 4-bit NormalFloat quantization, RD-LoRA "
                "matches full fine-tuning performance on domain adaptation benchmarks while fitting "
                "within a single 16 GB consumer GPU."
            ),
            "key_contributions": [
                "Sensitivity-driven dynamic rank pruning and growth schedule requiring <0.8% overhead.",
                "Compatibility with 4-bit NF4 quantization for low-memory training workflows.",
                "Ablation showing attention projection layers benefit unevenly from higher ranks.",
            ],
            "methodology": (
                "Trains 7B–13B decoder-only models using 4-bit QLoRA with periodic SVD-free rank "
                "importance scoring every 200 steps, reassigning rank budget from low-sensitivity "
                "FFN blocks to high-sensitivity attention layers under a fixed parameter cap."
            ),
            "datasets": "MedQA-USMLE, FinQA, LegalBench-subset, and MMLU (general retention check).",
            "results": (
                "Outperformed standard LoRA by +2.6% average accuracy across 3 domain benchmarks using "
                "the same parameter count, cut peak VRAM to 13.8 GB for 7B models, and preserved 98.5% "
                "of base MMLU performance."
            ),
            "limitations": (
                "No evaluation on multi-document retrieval contexts exceeding 8k tokens; dynamic rank "
                "hyperparameters require re-tuning for multilingual or low-resource scripts."
            ),
            "keywords": ["LoRA", "QLoRA", "PEFT", "Quantization", "Domain Adaptation"],
            "confidence": 89,
            "preview_text": (
                "Abstract: Uniform rank allocation in Low-Rank Adaptation (LoRA) treats all layers "
                "equally despite heterogeneous gradient energy across transformer depth. We present "
                "RD-LoRA, an adaptive rank-allocation strategy compatible with 4-bit quantization..."
            ),
            "warnings": [],
        },
        {
            "id": "demo-paper-3",
            "filename": "Grounded_FactCheck_Scientific_Summaries_2025.pdf",
            "title": "Claim-Level Grounding and Hallucination Auditing in LLM Literature Reviews",
            "authors": "E. Morales, J. Park, T. Singh",
            "year": "2025",
            "page_count": 16,
            "word_count": 9310,
            "char_count": 62450,
            "uploaded_at": timestamp,
            "source_mode": "demo",
            "analysis_engine": "Sample Demo Dataset",
            "category": "Faithfulness & Evaluation",
            "summary": (
                "This work presents an automated claim-verification framework that decomposes LLM-"
                "generated literature summaries into atomic factual claims and checks each against "
                "cited source passages using natural language inference (NLI) ensembles. Testing across "
                "five frontier and open-weight models reveals that 18%–31% of cross-paper synthesis "
                "statements contain subtle overgeneralizations or misattributed metrics."
            ),
            "key_contributions": [
                "Released SciClaimAudit, a 1,800-claim annotated benchmark for scientific synthesis.",
                "Taxonomy distinguishing unsupported extrapolations, citation swaps, and metric drift.",
                "Human-in-the-loop audit interface raising reviewer verification speed by 2.3x.",
            ],
            "methodology": (
                "Decomposes summaries into atomic claims via prompted LLM, retrieves supporting spans "
                "using sentence-level dense matching, then classifies support/contradiction/neutral "
                "with a calibrated NLI ensemble and cross-checks numeric values with regex parsers."
            ),
            "datasets": "SciClaimAudit (1.8k claims), Multi-XScience, and ACL Anthology subset.",
            "results": (
                "Detected 86.2% of factual hallucinations (AUROC 0.91) and reduced reviewer auditing "
                "time by 56%. Open-weight 8B models exhibited 1.7x higher citation-swap errors than "
                "frontier API models when summarizing more than 5 papers simultaneously."
            ),
            "limitations": (
                "Relies heavily on clean text extraction; fails when critical evidence lives inside "
                "figures, charts, or scanned appendices. Does not benchmark cost-efficient verifier tuning."
            ),
            "keywords": ["Hallucination", "Fact Verification", "NLI", "Scientific Summaries", "Audit"],
            "confidence": 94,
            "preview_text": (
                "Abstract: Large language models are increasingly adopted to synthesize multiple "
                "scientific articles, yet fluent prose frequently masks citation swaps and subtle "
                "numeric inaccuracies. We introduce SciClaimAudit to audit atomic claims..."
            ),
            "warnings": [],
        },
        {
            "id": "demo-paper-4",
            "filename": "Multimodal_DocLayout_Table_Extraction_2024.pdf",
            "title": "Structure-Aware PDF Parsing for Tables and Charts in Scientific Documents",
            "authors": "H. Lindholm, P. Rao, D. Brooks",
            "year": "2024",
            "page_count": 13,
            "word_count": 7640,
            "char_count": 51200,
            "uploaded_at": timestamp,
            "source_mode": "demo",
            "analysis_engine": "Sample Demo Dataset",
            "category": "Document Understanding",
            "summary": (
                "This study addresses information loss caused by plain-text PDF extraction by combining "
                "layout object detection with a lightweight vision-language table parser. Experiments "
                "show that preserving hierarchical table headers and chart legends substantially boosts "
                "downstream metric extraction and cross-paper benchmarking accuracy."
            ),
            "key_contributions": [
                "Unified layout-to-Markdown serializer preserving nested column headers and footnotes.",
                "Benchmark measuring downstream QA degradation from plain-text vs. structure-aware parsing.",
                "Open-source lightweight CPU-friendly pipeline processing 10 pages in 4.2 seconds.",
            ],
            "methodology": (
                "Fine-tunes a YOLOv8-layout detector to crop equations, tables, and figures, routes "
                "tables to a specialized HTML/Markdown transformer, and merges parsed blocks back into "
                "reading order using geometric heuristics."
            ),
            "datasets": "PubTables-1M, DocLayNet, ChartQA, and a 500-paper CS/Bio parsing suite.",
            "results": (
                "Improved table cell TEDS score to 93.1% (+8.7% over baseline PDF text extractors) "
                "and lifted downstream numeric QA accuracy by +14.3% on complex benchmark tables."
            ),
            "limitations": (
                "Does not integrate its structured output into adaptive RAG routers or citation-aware "
                "hallucination verifiers. Struggles with handwritten annotations and rotated slides."
            ),
            "keywords": ["PDF Parsing", "Table Extraction", "Layout Analysis", "Multimodal", "DocAI"],
            "confidence": 90,
            "preview_text": (
                "Abstract: Conventional PDF text extractors flatten multi-column layouts and destroy "
                "table header hierarchies, leading to systematic metric errors in automated literature "
                "review pipelines. We present a structure-aware parsing architecture..."
            ),
            "warnings": [],
        },
    ]

    research_gaps = [
        {
            "id": "gap-1",
            "title": "Structure-Aware Parsing Is Not Integrated into Adaptive RAG Pipelines",
            "category": "System Integration",
            "severity": "High",
            "confidence": 91,
            "description": (
                "Adaptive RAG routers substantially improve text-based scientific QA, yet still fail "
                "on numeric table claims and noisy layouts. Meanwhile, structure-aware PDF parsers "
                "recover table hierarchies with 93.1% TEDS accuracy but have not been coupled with "
                "hop-aware retrieval routers or early-stopping policies."
            ),
            "suggested_direction": (
                "Build a layout-aware adaptive RAG prototype that indexes parsed Markdown tables "
                "separately from narrative prose and teaches the complexity router to trigger table "
                "and figure retrievers only for quantitative queries."
            ),
            "supporting_paper_ids": ["demo-paper-1", "demo-paper-4"],
            "supporting_paper_titles": [
                "Adaptive Retrieval-Augmented Generation for Multi-Hop Scientific QA",
                "Structure-Aware PDF Parsing for Tables and Charts in Scientific Documents",
            ],
            "evidence_note": (
                "Paper 1 explicitly notes failure on numeric table claims and noisy OCR PDFs; "
                "Paper 4 notes its structured output has not been integrated into adaptive RAG routers."
            ),
        },
        {
            "id": "gap-2",
            "title": "Lack of Visual Evidence Auditing for Multimodal Hallucination Detection",
            "category": "Faithfulness & Evaluation",
            "severity": "High",
            "confidence": 88,
            "description": (
                "Current claim-level hallucination auditors verify atomic statements solely against "
                "extracted plain text. As a result, claims summarizing plots, ablation charts, or "
                "multi-row benchmark tables remain largely unverified in automated literature reviews."
            ),
            "suggested_direction": (
                "Extend SciClaimAudit-style NLI verification with chart/table parsers so numeric "
                "claims extracted from summaries are cross-checked directly against structured table "
                "cells and figure legends."
            ),
            "supporting_paper_ids": ["demo-paper-3", "demo-paper-4"],
            "supporting_paper_titles": [
                "Claim-Level Grounding and Hallucination Auditing in LLM Literature Reviews",
                "Structure-Aware PDF Parsing for Tables and Charts in Scientific Documents",
            ],
            "evidence_note": (
                "Paper 3 reports verifier failure when evidence resides inside figures or charts; "
                "Paper 4 offers a 93.1% TEDS table parser that can supply grounded structured spans."
            ),
        },
        {
            "id": "gap-3",
            "title": "No Low-Resource Fine-Tuning Benchmarks for Claim Verification & Routing",
            "category": "Efficiency",
            "severity": "Medium",
            "confidence": 84,
            "description": (
                "Dynamic rank-allocation methods like RD-LoRA lower GPU memory requirements for "
                "general domain QA, but have not been tested on lightweight scientific claim "
                "verifiers or retrieval routers—the exact components where open-weight 8B models "
                "show elevated citation-swap errors."
            ),
            "suggested_direction": (
                "Fine-tune a compact 7B–8B verifier/router using RD-LoRA on SciClaimAudit and evaluate "
                "whether rank-dynamic adaptation closes the 1.7x citation-swap gap against frontier APIs "
                "on a single 16 GB GPU."
            ),
            "supporting_paper_ids": ["demo-paper-2", "demo-paper-3"],
            "supporting_paper_titles": [
                "Rank-Dynamic Low-Rank Adaptation for Resource-Constrained Domain Tuning",
                "Claim-Level Grounding and Hallucination Auditing in LLM Literature Reviews",
            ],
            "evidence_note": (
                "Paper 3 highlights high citation-swap error rates in 8B models and lacks cost-efficient "
                "verifier tuning; Paper 2 demonstrates strong 7B gains within 13.8 GB VRAM."
            ),
        },
        {
            "id": "gap-4",
            "title": "Absence of Long-Context Multi-Document Evaluation (>8k Tokens)",
            "category": "Evaluation Gap",
            "severity": "Medium",
            "confidence": 81,
            "description": (
                "Across the analyzed papers, fine-tuning evaluations cap contexts below 8k tokens, "
                "while multi-paper summarization studies observe rising error rates beyond 5 papers. "
                "Systematic benchmarks stress-testing 10–30 full-length PDFs simultaneously are scarce."
            ),
            "suggested_direction": (
                "Construct a reproducible long-context scientific synthesis benchmark spanning 15+ "
                "full-length papers per topic with gold-standard cross-paper comparison tables and "
                "contradiction annotations."
            ),
            "supporting_paper_ids": ["demo-paper-1", "demo-paper-2", "demo-paper-3"],
            "supporting_paper_titles": [
                "Adaptive Retrieval-Augmented Generation for Multi-Hop Scientific QA",
                "Rank-Dynamic Low-Rank Adaptation for Resource-Constrained Domain Tuning",
                "Claim-Level Grounding and Hallucination Auditing in LLM Literature Reviews",
            ],
            "evidence_note": (
                "Paper 2 omits >8k-token multi-document contexts; Paper 3 shows error spikes above "
                "5 papers; Paper 1 evaluates mainly on short abstracts rather than full papers."
            ),
        },
        {
            "id": "gap-5",
            "title": "English-Only Bias in Scientific Literature Synthesis Tools",
            "category": "Multilingual & Equity",
            "severity": "Low",
            "confidence": 78,
            "description": (
                "Both the adaptive RAG router and domain adaptation experiments focus almost "
                "exclusively on English benchmarks, leaving non-English scientific corpora and "
                "cross-lingual citation alignment underexplored."
            ),
            "suggested_direction": (
                "Evaluate query routers and PEFT adapters on multilingual scientific abstracts "
                "(e.g., Spanish, Mandarin, Hindi, German) to measure calibration drift and cross-lingual "
                "retrieval recall."
            ),
            "supporting_paper_ids": ["demo-paper-1", "demo-paper-2"],
            "supporting_paper_titles": [
                "Adaptive Retrieval-Augmented Generation for Multi-Hop Scientific QA",
                "Rank-Dynamic Low-Rank Adaptation for Resource-Constrained Domain Tuning",
            ],
            "evidence_note": (
                "Paper 1 is restricted to English biomedical/CS abstracts; Paper 2 notes rank "
                "hyperparameters require re-tuning for multilingual or low-resource scripts."
            ),
        },
    ]

    return {
        "is_sample_loaded": True,
        "last_updated": timestamp,
        "last_analysis_mode": "demo",
        "papers": papers,
        "research_gaps": research_gaps,
        "synthesis_overview": (
            "Across the 4 sample AI/scientific-NLP papers, clear progress exists in adaptive retrieval "
            "routing, memory-efficient fine-tuning, automated claim auditing, and table-aware PDF parsing. "
            "However, these innovations remain largely siloed—combining structured parsing with adaptive "
            "RAG and claim-level verification represents the highest-impact opportunity for future work."
        ),
    }


def get_empty_state() -> dict:
    """Return a clean empty workspace state."""
    return deepcopy(
        {
            "is_sample_loaded": False,
            "last_updated": _now_iso(),
            "last_analysis_mode": None,
            "papers": [],
            "research_gaps": [],
            "synthesis_overview": "",
        }
    )
