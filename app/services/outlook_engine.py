from app.schemas.combined_intelligence import (
    CombinedIntelligence,
)

from app.schemas.hiring_outlook import (
    HiringOutlook,
)


def assess_hiring_outlook(
    intelligence: CombinedIntelligence,
) -> HiringOutlook:

    demand = intelligence.market.demand
    salary = intelligence.market.salary

    limitations = [
        "Candidate supply is not measured.",
        "Applicant volumes and time-to-hire "
        "data are unavailable.",
        "No comparative market baseline is "
        "available for classifying hiring difficulty.",
        "The classification is a conservative "
        "planning assumption, not a measured "
        "prediction of hiring difficulty.",
    ]

    evidence_ids = [
        "demand.sample",
        "salary.disclosure",
    ]

    if demand.total_matching_jobs is not None:

        evidence_ids.append(
            "demand.matching_jobs"
        )

    if demand.sample_size < 30:

        rationale = (
            f"Only {demand.sample_size} unique "
            "postings were collected. Evidence "
            "is insufficient to establish whether "
            "hiring conditions are favourable "
            "or difficult."
        )

    else:

        rationale = (
            f"The collected sample contains "
            f"{demand.sample_size} unique postings "
            f"across {demand.unique_employers} "
            "identified employers. This provides "
            "evidence of advertised recruitment "
            "activity, but not candidate scarcity."
        )

        evidence_ids.append(
            "demand.employers"
        )

    if salary.confidence.level == "Low":

        limitations.append(
            "Limited disclosed salary evidence "
            "reduces compensation benchmarking "
            "reliability."
        )

    return HiringOutlook(
        classification="Competitive",
        confidence="Low",
        rationale=(
            rationale
            + " Competitive is used as a "
            "provisional planning classification "
            "because actual hiring difficulty "
            "cannot be established."
        ),
        evidence_ids=evidence_ids,
        limitations=limitations,
        candidate_supply_available=False,
    )