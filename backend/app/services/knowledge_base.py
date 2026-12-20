"""Grounded Indian MSME, PM Mudra, and GST knowledge retrieval."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from app.config import settings
from app.schemas import EligibilityAssessment


@lru_cache(maxsize=1)
def load_schemes() -> dict[str, Any]:
    with open(settings.DATA_DIR / "schemes.json", "r", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def load_benchmarks() -> dict[str, Any]:
    with open(settings.DATA_DIR / "benchmarks.json", "r", encoding="utf-8") as f:
        return json.load(f)


def match_benchmark(query_text: str) -> dict[str, Any] | None:
    """Find the closest micro-business benchmark based on bilingual keyword overlap, or None if no match."""
    cleaned = (query_text or "").strip().lower()
    if not cleaned:
        return None
    data = load_benchmarks()
    benchmarks: list[dict[str, Any]] = data.get("benchmarks", [])

    best_match: dict[str, Any] | None = None
    best_score = 0
    for item in benchmarks:
        score = sum(1 for kw in item.get("keywords", []) if kw.lower() in cleaned)
        if score > best_score:
            best_score = score
            best_match = item
    return best_match


def recommend_mudra_tier(amount_inr: float) -> tuple[str, str]:
    """Determine official PM Mudra tier from requested capital/loan amount."""
    schemes = load_schemes()
    categories = schemes["pm_mudra_yojana"]["categories"]
    amt = max(0.0, float(amount_inr))
    for cat in categories:
        if amt <= cat["max_inr"]:
            return cat["name"], cat["range_label"]
    return "Stand-Up India / Commercial Term Loan", "Above ₹20 Lakh"


def evaluate_eligibility(
    *,
    annual_turnover_inr: float,
    loan_amount_inr: float,
    state: str = "Rajasthan",
    supply_type: str = "goods",
) -> EligibilityAssessment:
    """Evaluate Udyam, PM Mudra, and GST rules strictly from verified schemes.json."""
    schemes = load_schemes()
    udyam = schemes["udyam_msme_classification"]
    gst = schemes["gst_thresholds"]

    # Udyam category based on April 1, 2025 limits
    udyam_tier = udyam["tiers"][0]
    for tier in udyam["tiers"]:
        if annual_turnover_inr <= tier["max_turnover_inr"]:
            udyam_tier = tier
            break
    else:
        udyam_tier = udyam["tiers"][-1]

    # Mudra tier
    mudra_name, mudra_range = recommend_mudra_tier(loan_amount_inr)

    # GST threshold evaluation
    norm_state = (state or "").strip().lower()
    special_goods_states = {s.lower() for s in gst["goods_only_special_states"]}
    special_svc_states = {s.lower() for s in gst["services_special_states"]}

    if supply_type == "services":
        threshold_inr = (
            gst["services_special_states_inr"]
            if norm_state in special_svc_states
            else gst["services_or_mixed_standard_inr"]
        )
        threshold_label = "₹10 Lakh (Special Category State)" if norm_state in special_svc_states else gst["services_or_mixed_standard_label"]
    else:
        threshold_inr = (
            gst["goods_only_special_states_inr"]
            if norm_state in special_goods_states
            else gst["goods_only_standard_inr"]
        )
        threshold_label = "₹20 Lakh (Specified State)" if norm_state in special_goods_states else gst["goods_only_standard_label"]

    if annual_turnover_inr < threshold_inr:
        gst_status = (
            f"Not mandatory yet at ₹{int(annual_turnover_inr):,}/yr "
            f"(exempt below {threshold_label} for intra-state supply; voluntary registration optional)."
        )
    else:
        gst_status = (
            f"Registration required — estimated turnover ₹{int(annual_turnover_inr):,}/yr "
            f"exceeds {threshold_label}."
        )

    return EligibilityAssessment(
        udyam_category=f"{udyam_tier['category']} Enterprise",
        udyam_rule_summary=(
            f"Eligible under MSME {udyam_tier['category']} tier "
            f"(Investment {udyam_tier['max_investment_label']}, Turnover {udyam_tier['max_turnover_label']}; "
            f"free registration at udyamregistration.gov.in)."
        ),
        mudra_category=f"PMMY {mudra_name}",
        mudra_limit_label=mudra_range,
        mudra_collateral_required=False,
        gst_status=gst_status,
        gst_threshold_label=threshold_label,
        recommended_next_steps=[
            "Complete free Aadhaar + PAN Udyam Registration on udyamregistration.gov.in",
            f"Apply for collateral-free PM Mudra ({mudra_name}) via jansamarth.in or nearest bank/SHG linkage",
            "Note: Obtain FSSAI Basic Registration (₹100/yr) if selling food/packaged items",
            "Keep GST optional until turnover nears threshold or inter-state/marketplace sales begin",
        ],
        citations=schemes["metadata"]["sources"],
    )
