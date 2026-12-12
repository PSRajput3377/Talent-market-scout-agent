from types import SimpleNamespace

import pytest

from app.services.outlook_engine import (
    OutlookThresholds,
    normalize_monthly_demand,
    calculate_employer_coverage,
    assess_hiring_outlook,
)


def make_intelligence(
    matching_jobs=4073,
    sample_size=60,
    employers=24,
    known_employer_postings=None,
    days=30,
    demand_confidence="High",
    salary_confidence="Low",
):

    if known_employer_postings is None:

        known_employer_postings = sample_size

    return SimpleNamespace(
        market=SimpleNamespace(
            demand=SimpleNamespace(
                total_matching_jobs=matching_jobs,

                sample_size=sample_size,

                unique_employers=employers,

                known_employer_postings=(
                    known_employer_postings
                ),

                search_window_days=days,

                confidence=SimpleNamespace(
                    level=demand_confidence
                ),
            ),

            salary=SimpleNamespace(
                confidence=SimpleNamespace(
                    level=salary_confidence
                )
            ),
        )
    )


@pytest.mark.parametrize(
    "matching_jobs, days, expected",
    [
        (1000, 30, 1000.0),
        (2000, 60, 1000.0),
        (3000, 90, 1000.0),
        (0, 30, 0.0),
        (None, 30, None),
        (-100, 30, None),
        (1000, 0, None),
        (1000, -30, None),
    ],
)
def test_monthly_demand_normalization(
    matching_jobs,
    days,
    expected,
):

    assert normalize_monthly_demand(
        matching_jobs,
        days,
    ) == expected


@pytest.mark.parametrize(
    "known, sample, expected",
    [
        (60, 60, 100.0),
        (48, 60, 80.0),
        (30, 60, 50.0),
        (0, 0, 0.0),
        (-1, 60, 0.0),
        (70, 60, 0.0),
    ],
)
def test_employer_coverage(
    known,
    sample,
    expected,
):

    assert calculate_employer_coverage(
        known,
        sample,
    ) == expected


def test_elevated_pressure_outlook():

    result = assess_hiring_outlook(
        make_intelligence()
    )

    assert result.classification == "Hard to fill"

    assert result.confidence == "Low"

    assert "4,073" in result.rationale


def test_moderate_advertisement_count():

    result = assess_hiring_outlook(
        make_intelligence(
            matching_jobs=213,
            sample_size=59,
            employers=53,
        )
    )

    assert result.classification == "Competitive"


def test_sparse_sample_blocks_elevated_pressure():

    result = assess_hiring_outlook(
        make_intelligence(
            matching_jobs=5000,
            sample_size=5,
            employers=5,
        )
    )

    assert result.classification == "Competitive"

    assert "insufficient" in result.rationale.lower()


def test_zero_postings_not_favourable():

    result = assess_hiring_outlook(
        make_intelligence(
            matching_jobs=0,
            sample_size=0,
            employers=0,
            demand_confidence="Low",
        )
    )

    assert result.classification == "Competitive"

    assert result.candidate_supply_available is False


def test_low_demand_confidence_blocks_elevated_pressure():

    result = assess_hiring_outlook(
        make_intelligence(
            demand_confidence="Low"
        )
    )

    assert result.classification == "Competitive"


def test_medium_demand_confidence_blocks_elevated_pressure():

    result = assess_hiring_outlook(
        make_intelligence(
            demand_confidence="Medium"
        )
    )

    assert result.classification == "Competitive"


def test_insufficient_employer_diversity():

    result = assess_hiring_outlook(
        make_intelligence(
            employers=5
        )
    )

    assert result.classification == "Competitive"


def test_low_employer_coverage():

    result = assess_hiring_outlook(
        make_intelligence(
            known_employer_postings=20
        )
    )

    assert result.classification == "Competitive"

    assert any(
        "coverage is below" in limitation
        for limitation in result.limitations
    )


def test_missing_matching_count():

    result = assess_hiring_outlook(
        make_intelligence(
            matching_jobs=None
        )
    )

    assert result.classification == "Competitive"

    assert (
        "demand.matching_jobs"
        not in result.evidence_ids
    )


def test_invalid_search_window():

    result = assess_hiring_outlook(
        make_intelligence(
            days=0
        )
    )

    assert result.classification == "Competitive"


def test_broadened_search_is_normalized():

    result = assess_hiring_outlook(
        make_intelligence(
            matching_jobs=2000,
            days=60,
        )
    )

    assert result.classification == "Hard to fill"

    assert "1,000" in result.rationale


def test_broadened_search_below_threshold():

    result = assess_hiring_outlook(
        make_intelligence(
            matching_jobs=2000,
            days=90,
        )
    )

    assert result.classification == "Competitive"


def test_exact_threshold_boundary():

    result = assess_hiring_outlook(
        make_intelligence(
            matching_jobs=1000,
            sample_size=50,
            employers=20,
            known_employer_postings=40,
        )
    )

    assert result.classification == "Hard to fill"


def test_sample_below_elevated_threshold():

    result = assess_hiring_outlook(
        make_intelligence(
            sample_size=49
        )
    )

    assert result.classification == "Competitive"


def test_custom_thresholds():

    thresholds = OutlookThresholds(
        elevated_monthly_advertisements=5000
    )

    result = assess_hiring_outlook(
        make_intelligence(),
        thresholds=thresholds,
    )

    assert result.classification == "Competitive"


def test_salary_confidence_limitation():

    result = assess_hiring_outlook(
        make_intelligence(
            salary_confidence="Low"
        )
    )

    assert any(
        "compensation benchmarking" in limitation
        for limitation in result.limitations
    )


def test_candidate_supply_is_not_invented():

    result = assess_hiring_outlook(
        make_intelligence()
    )

    assert result.candidate_supply_available is False

    assert any(
        "Candidate supply is not measured"
        in limitation
        for limitation in result.limitations
    )


def test_evidence_references():

    result = assess_hiring_outlook(
        make_intelligence()
    )

    assert set(result.evidence_ids) == {
        "demand.sample",
        "demand.employers",
        "demand.matching_jobs",
        "salary.disclosure",
    }


def test_rationale_is_single_line():

    result = assess_hiring_outlook(
        make_intelligence()
    )

    assert "\n" not in result.rationale

    assert len(result.rationale) < 250


def test_threshold_assumptions_are_disclosed():

    result = assess_hiring_outlook(
        make_intelligence()
    )

    assert any(
        "uncalibrated engineering heuristics"
        in limitation
        for limitation in result.limitations
    )


def test_high_salary_confidence_does_not_prove_supply():

    result = assess_hiring_outlook(
        make_intelligence(
            salary_confidence="High"
        )
    )

    assert result.confidence == "Low"

    assert result.candidate_supply_available is False