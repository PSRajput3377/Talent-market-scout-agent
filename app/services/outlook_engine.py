from dataclasses import dataclass
from math import isfinite

from app.schemas.combined_intelligence import (
    CombinedIntelligence,
)

from app.schemas.hiring_outlook import (
    HiringOutlook,
)


@dataclass(frozen=True)
class OutlookThresholds:
    """
    Configurable recruitment planning heuristics.

    These thresholds are engineering assumptions,
    not statistically calibrated market benchmarks.
    """

    minimum_sample_size: int = 30

    elevated_pressure_sample_size: int = 50

    elevated_monthly_advertisements: int = 1000

    minimum_unique_employers: int = 20

    minimum_employer_coverage: float = 80.0


DEFAULT_THRESHOLDS = OutlookThresholds()


def normalize_monthly_demand(
    matching_jobs: int | None,
    search_window_days: int,
) -> float | None:
    """
    Normalize provider matching advertisements
    to a comparable 30-day equivalent.

    This is not a measured monthly posting rate.
    """

    if matching_jobs is None:
        return None

    if matching_jobs < 0:
        return None

    if search_window_days <= 0:
        return None

    normalized = (
        matching_jobs
        / search_window_days
        * 30
    )

    if not isfinite(normalized):
        return None

    return round(normalized, 2)


def calculate_employer_coverage(
    known_employer_postings: int,
    sample_size: int,
) -> float:
    """Calculate employer identification coverage."""

    if sample_size <= 0:
        return 0.0

    if (
        known_employer_postings < 0
        or known_employer_postings > sample_size
    ):
        return 0.0

    return round(
        known_employer_postings
        / sample_size
        * 100,
        2,
    )


def assess_hiring_outlook(
    intelligence: CombinedIntelligence,
    thresholds: OutlookThresholds = DEFAULT_THRESHOLDS,
) -> HiringOutlook:
    """
    Generate a directional hiring outlook.

    Advertised demand is used as a recruitment
    pressure proxy, not as a measure of candidate
    scarcity or actual hiring difficulty.
    """

    demand = intelligence.market.demand

    salary = intelligence.market.salary

    monthly_demand = normalize_monthly_demand(
        matching_jobs=demand.total_matching_jobs,
        search_window_days=demand.search_window_days,
    )

    employer_coverage = calculate_employer_coverage(
        known_employer_postings=(
            demand.known_employer_postings
        ),
        sample_size=demand.sample_size,
    )

    limitations = [
        "Candidate supply is not measured.",

        "Applicant volumes and time-to-hire "
        "data are unavailable.",

        "No comparative market baseline is "
        "available for classifying hiring difficulty.",

        "Provider matching advertisements are "
        "not verified unique vacancies.",

        "The hiring outlook is a directional "
        "planning classification, not a measured "
        "prediction of hiring difficulty.",

        "The Favourable classification requires "
        "candidate supply evidence that is not "
        "available from the current data source.",

        "The 30-day equivalent is a simple "
        "normalization of provider matching counts, "
        "not an observed monthly posting rate.",

        (
            "Outlook thresholds are uncalibrated "
            "engineering heuristics: "
            f"minimum sample "
            f"{thresholds.minimum_sample_size}, "
            f"elevated pressure sample "
            f"{thresholds.elevated_pressure_sample_size}, "
            f"30-day equivalent advertisements "
            f"{thresholds.elevated_monthly_advertisements}, "
            f"minimum employers "
            f"{thresholds.minimum_unique_employers}, "
            f"employer identification coverage "
            f"{thresholds.minimum_employer_coverage}%."
        ),
    ]

    evidence_ids = [
        "demand.sample",
        "demand.employers",
        "salary.disclosure",
    ]

    if demand.total_matching_jobs is not None:

        evidence_ids.append(
            "demand.matching_jobs"
        )

    if salary.confidence.level == "Low":

        limitations.append(
            "Limited disclosed salary evidence "
            "reduces compensation benchmarking "
            "reliability."
        )

    if monthly_demand is None:

        limitations.append(
            "A valid normalized advertisement "
            "count could not be calculated."
        )

    if (
        employer_coverage
        < thresholds.minimum_employer_coverage
    ):

        limitations.append(
            "Employer identification coverage "
            "is below the outlook threshold."
        )

    classification = "Competitive"

    if (
        demand.sample_size
        < thresholds.minimum_sample_size
    ):

        rationale = (
            f"Insufficient evidence from "
            f"{demand.sample_size} collected postings; "
            "Competitive is a provisional planning "
            "classification."
        )

    elif (
        demand.confidence.level == "Low"
        or monthly_demand is None
        or employer_coverage
        < thresholds.minimum_employer_coverage
    ):

        rationale = (
            "Evidence quality or coverage is "
            "insufficient for a stronger hiring "
            "outlook, so Competitive remains "
            "provisional."
        )

    elif (
        demand.sample_size
        >= thresholds.elevated_pressure_sample_size

        and monthly_demand
        >= thresholds.elevated_monthly_advertisements

        and demand.unique_employers
        >= thresholds.minimum_unique_employers

        and demand.confidence.level == "High"
    ):

        classification = "Hard to fill"

        rationale = (
            f"Approximately {monthly_demand:,.0f} "
            "matching advertisements per 30-day "
            f"equivalent and {demand.unique_employers} "
            "sampled employers trigger an elevated "
            "recruitment-pressure warning."
        )

        limitations.append(
            "The Hard to fill classification is "
            "triggered by advertised recruitment "
            "pressure, not verified candidate scarcity, "
            "premium pay or longer time-to-hire."
        )

    else:

        rationale = (
            f"The sample contains "
            f"{demand.sample_size} postings across "
            f"{demand.unique_employers} identified "
            "employers, supporting a provisional "
            "Competitive outlook."
        )

    return HiringOutlook(
        classification=classification,
        confidence="Low",
        assessment_type="directional",
        rationale=rationale,
        evidence_ids=evidence_ids,
        limitations=list(
            dict.fromkeys(limitations)
        ),
        candidate_supply_available=False,
    )