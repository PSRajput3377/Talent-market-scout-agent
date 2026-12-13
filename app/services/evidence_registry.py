from app.services.confidence import resolve_skill_confidence
from app.schemas.combined_intelligence import (
    CombinedIntelligence,
)


def build_evidence_registry(
    intelligence: CombinedIntelligence,
) -> dict[str, dict]:

    market = intelligence.market

    demand = market.demand

    salary = market.salary

    skills = intelligence.skills

    evidence = {
        "demand.matching_jobs": {
            "value": demand.total_matching_jobs,
            "sample_size": demand.sample_size,
            "window_days": demand.search_window_days,
            "confidence": demand.confidence.level,
            "description": (
                "Provider-reported matching "
                "job advertisements."
            ),
        },

        "demand.sample": {
            "value": demand.sample_size,
            "confidence": demand.confidence.level,
            "description": (
                "Unique collected job postings."
            ),
        },

        "demand.employers": {
            "value": demand.unique_employers,
            "sample_size": demand.sample_size,
            "confidence": demand.confidence.level,
            "description": (
                "Unique employers identified "
                "in the collected sample."
            ),
        },

        "demand.concentration": {
            "value": demand.top_employer_share,
            "unit": "percent",
            "confidence": demand.confidence.level,
            "description": (
                "Share of postings attributed "
                "to the leading employer."
            ),
        },

        "salary.disclosure": {
            "disclosed_count": salary.disclosed_count,
            "sample_size": salary.sample_size,
            "disclosure_rate": salary.disclosure_rate,
            "comparable_count": salary.comparable_count,
            "comparable_rate": salary.comparable_rate,
            "confidence": salary.confidence.level,
            "description": (
                "Non-predicted disclosures and comparable salary coverage."
            ),
        },

        "salary.excluded_predictions": {
            "value": salary.predicted_count,
            "description": (
                "Provider-predicted salaries "
                "excluded from the benchmark."
            ),
        },
    }

    if salary.median_salary is not None:

        evidence["salary.median"] = {
            "value": salary.median_salary,
            "currency": salary.currency,
            "period": salary.salary_period,
            "evidence_count": salary.comparable_count if salary.comparable_count is not None else salary.disclosed_count,
            "posting_ids": salary.salary_posting_ids,
            "confidence": salary.confidence.level,
        }

    if (
        salary.percentile_25 is not None
        and salary.percentile_75 is not None
    ):

        evidence["salary.quartiles"] = {
            "percentile_25": salary.percentile_25,
            "percentile_75": salary.percentile_75,
            "currency": salary.currency,
            "period": salary.salary_period,
            "evidence_count": salary.comparable_count if salary.comparable_count is not None else salary.disclosed_count,
            "posting_ids": salary.salary_posting_ids,
            "confidence": salary.confidence.level,
        }

    if salary.provisional is not None:
        provisional = salary.provisional
        evidence["salary.provisional"] = {
            **provisional.model_dump(mode="json"),
            "confidence": "Low",
            "evidence_count": provisional.count,
            "description": "Exploratory only; not verified annual compensation or an offer recommendation.",
        }

    if skills is not None:

        evidence["skills.coverage"] = {
            "analyzed_postings": skills.analyzed_postings,
            "total_postings": skills.total_postings,
            "coverage": skills.extraction_coverage,
            "confidence": skills.confidence,
        }

        for index, skill in enumerate(
            skills.top_skills,
            start=1,
        ):

            confidence = resolve_skill_confidence(skill, skills)
            evidence[f"skills.{index}"] = {
                "skill": skill.skill,
                "posting_count": skill.posting_count,
                "percentage": skill.percentage,
                "posting_ids": skill.evidence_posting_ids,
                "confidence": confidence.level,
                "confidence_reason": confidence.reason,
                "evidence_count": confidence.evidence_count,
            }

    return evidence
