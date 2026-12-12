from app.schemas.job_posting import JobPosting
from app.schemas.search_result import SearchResult

from app.schemas.skills import (
    BatchSkillExtraction,
    PostingSkills,
    ExtractedSkill,
)

from app.services.skill_normalizer import (
    normalize_skill,
)

from app.services.skills_analyzer import (
    analyze_skills,
)


def make_result(descriptions):

    jobs = [
        JobPosting(
            title="Data Analyst",
            company="Example Company",
            location="Bangalore",
            currency="INR",
            description=description,
        )
        for description in descriptions
    ]

    return SearchResult(
        query="Data Analyst",
        location="Bangalore",
        country="in",
        currency="INR",
        max_days_old=30,
        retrieved_at="2026-12-12T00:00:00Z",
        total_matching_jobs=len(jobs),
        raw_jobs_retrieved=len(jobs),
        unique_jobs_retrieved=len(jobs),
        jobs=jobs,
        status="success",
    )


def fake_extractor(batch):

    postings = []

    for item in batch:

        skills = []

        if "Python" in item["description"]:

            skills.extend([
                ExtractedSkill(
                    name="Python",
                    evidence="Python",
                ),
                ExtractedSkill(
                    name="python programming",
                    evidence="Python",
                ),
            ])

        if "SQL" in item["description"]:

            skills.append(
                ExtractedSkill(
                    name="SQL",
                    evidence="SQL",
                )
            )

        postings.append(
            PostingSkills(
                posting_id=item["posting_id"],
                skills=skills,
            )
        )

    return BatchSkillExtraction(
        postings=postings
    )


def test_skill_aliases():

    assert normalize_skill("powerbi") == "Power BI"

    assert normalize_skill("MS Excel") == (
        "Microsoft Excel"
    )

    assert normalize_skill("k8s") == "Kubernetes"

    assert normalize_skill("C++") == "C++"


def test_unknown_skill_preserved():

    assert normalize_skill(
        "New Framework"
    ) == "New Framework"


def test_duplicate_skills_counted_once():

    result = make_result([
        "Python and SQL",
        "Python",
    ])

    analysis = analyze_skills(
        result,
        extractor=fake_extractor,
    )

    skills = {
        skill.skill: skill
        for skill in analysis.top_skills
    }

    assert skills["Python"].posting_count == 2

    assert skills["Python"].percentage == 100

    assert skills["SQL"].posting_count == 1

    assert skills["SQL"].percentage == 50


def test_empty_market():

    analysis = analyze_skills(
        make_result([]),
        extractor=fake_extractor,
    )

    assert analysis.analyzed_postings == 0
    assert analysis.batches_attempted == 0
    assert analysis.top_skills == []
    assert analysis.confidence == "Low"


def test_missing_descriptions():

    analysis = analyze_skills(
        make_result(["Python", ""]),
        extractor=fake_extractor,
    )

    assert analysis.total_postings == 2
    assert analysis.eligible_postings == 1
    assert analysis.analyzed_postings == 1
    assert analysis.missing_description_count == 1
    assert analysis.extraction_coverage == 50


def test_batching():

    analysis = analyze_skills(
        make_result(["Python"] * 25),
        batch_size=10,
        extractor=fake_extractor,
    )

    assert analysis.batches_attempted == 3
    assert analysis.analyzed_postings == 25


def test_failed_batch():

    def failing_extractor(batch):
        raise RuntimeError("Simulated API failure")

    analysis = analyze_skills(
        make_result(["Python"] * 5),
        extractor=failing_extractor,
    )

    assert analysis.batches_failed == 1
    assert analysis.failed_postings == 5
    assert analysis.analyzed_postings == 0
    assert analysis.confidence == "Low"


def test_partial_batch_failure():

    def partial_extractor(batch):

        if batch[0]["posting_id"] == "job_1":
            raise RuntimeError("Simulated failure")

        return fake_extractor(batch)

    analysis = analyze_skills(
        make_result(["Python"] * 20),
        batch_size=10,
        extractor=partial_extractor,
    )

    assert analysis.batches_attempted == 2
    assert analysis.batches_failed == 1
    assert analysis.analyzed_postings == 10
    assert analysis.failed_postings == 10
    assert analysis.extraction_coverage == 50


def test_unsupported_evidence_rejected():

    def invalid_extractor(batch):

        return BatchSkillExtraction(
            postings=[
                PostingSkills(
                    posting_id=batch[0]["posting_id"],
                    skills=[
                        ExtractedSkill(
                            name="Kubernetes",
                            evidence="Kubernetes",
                        )
                    ],
                )
            ]
        )

    analysis = analyze_skills(
        make_result(["Python and SQL"]),
        extractor=invalid_extractor,
    )

    assert analysis.top_skills == []
    assert len(analysis.errors) > 0


def test_unexpected_posting_id():

    def invalid_extractor(batch):

        return BatchSkillExtraction(
            postings=[
                PostingSkills(
                    posting_id="unknown_job",
                    skills=[],
                )
            ]
        )

    analysis = analyze_skills(
        make_result(["Python"]),
        extractor=invalid_extractor,
    )

    assert analysis.analyzed_postings == 0
    assert analysis.failed_postings == 1


def test_duplicate_posting_id():

    def duplicate_extractor(batch):

        posting = PostingSkills(
            posting_id=batch[0]["posting_id"],
            skills=[],
        )

        return BatchSkillExtraction(
            postings=[posting, posting]
        )

    analysis = analyze_skills(
        make_result(["Python"]),
        extractor=duplicate_extractor,
    )

    assert analysis.analyzed_postings == 0
    assert analysis.failed_postings == 1


def test_evidence_accounting():

    analysis = analyze_skills(
        make_result(["Python", "SQL", ""]),
        extractor=fake_extractor,
    )

    assert (
        analysis.analyzed_postings
        + analysis.failed_postings
        + analysis.missing_description_count
        == analysis.total_postings
    )