from collections import Counter, defaultdict
from app.services.confidence import individual_skill_confidence
from typing import Callable

from app.schemas.search_result import SearchResult

from app.schemas.skills import (
    BatchSkillExtraction,
    SkillFrequency,
    SkillsAnalysis,
)

from app.services.skill_extractor import (
    extract_skill_batch,
)

from app.services.skill_normalizer import (
    normalize_skill,
)


DEFAULT_BATCH_SIZE = 10
MAX_DESCRIPTION_CHARS = 4000


def analyze_skills(
    result: SearchResult,
    batch_size: int = DEFAULT_BATCH_SIZE,
    extractor: Callable = extract_skill_batch,
) -> SkillsAnalysis:

    if batch_size <= 0:
        raise ValueError(
            "Batch size must be positive."
        )

    total_postings = len(result.jobs)

    prepared_postings = []

    for index, job in enumerate(
        result.jobs,
        start=1,
    ):

        description = (
            job.description or ""
        ).strip()

        if not description:
            continue

        prepared_postings.append({
            "posting_id": f"job_{index}",
            "title": job.title,
            "description": description[
                :MAX_DESCRIPTION_CHARS
            ],
        })

    eligible_postings = len(
        prepared_postings
    )

    missing_description_count = (
        total_postings - eligible_postings
    )

    skill_counts = Counter()

    skill_names = {}

    skill_evidence = defaultdict(list)

    analyzed_postings = 0

    batches_attempted = 0
    batches_failed = 0

    errors = []

    for start in range(
        0,
        eligible_postings,
        batch_size,
    ):

        batch = prepared_postings[
            start:start + batch_size
        ]

        batches_attempted += 1

        batch_lookup = {
            posting["posting_id"]: posting
            for posting in batch
        }

        try:

            extraction = (
                BatchSkillExtraction.model_validate(
                    extractor(batch)
                )
            )

        except Exception as exc:

            batches_failed += 1

            errors.append(
                f"Batch {batches_attempted} failed: "
                f"{type(exc).__name__}"
            )

            continue

        returned_ids = Counter(
            posting.posting_id
            for posting in extraction.postings
        )

        valid_postings_in_batch = 0

        for posting in extraction.postings:

            posting_id = posting.posting_id

            if posting_id not in batch_lookup:
                errors.append(
                    "Unexpected posting ID returned."
                )
                continue

            if returned_ids[posting_id] != 1:
                errors.append(
                    f"Duplicate response for {posting_id}."
                )
                continue

            description = batch_lookup[
                posting_id
            ]["description"].casefold()

            unique_skills = set()

            for skill in posting.skills:

                evidence = skill.evidence.strip()

                if (
                    not evidence
                    or evidence.casefold()
                    not in description
                ):
                    errors.append(
                        f"Unsupported evidence in {posting_id}."
                    )
                    continue

                normalized = normalize_skill(
                    skill.name
                )

                if not normalized:
                    continue

                key = normalized.casefold()

                unique_skills.add(key)

                skill_names.setdefault(
                    key,
                    normalized,
                )

            for key in unique_skills:

                skill_counts[key] += 1

                skill_evidence[key].append(
                    posting_id
                )

            analyzed_postings += 1
            valid_postings_in_batch += 1

        if valid_postings_in_batch != len(batch):

            errors.append(
                f"Batch {batches_attempted} returned "
                f"{valid_postings_in_batch} of "
                f"{len(batch)} expected postings."
            )

        if valid_postings_in_batch == 0:
            batches_failed += 1

    failed_postings = (
        eligible_postings - analyzed_postings
    )

    extraction_coverage = (
        analyzed_postings / total_postings * 100
        if total_postings
        else 0
    )

    top_skills = []

    ranked_skills = sorted(
        skill_counts.items(),
        key=lambda item: (
            -item[1],
            item[0],
        ),
    )

    for key, count in ranked_skills[:15]:

        percentage = (
            count / analyzed_postings * 100
            if analyzed_postings
            else 0
        )

        top_skills.append(
            SkillFrequency(
                skill=skill_names[key],
                posting_count=count,
                percentage=round(
                    percentage,
                    2,
                ),
                evidence_posting_ids=(
                    skill_evidence[key]
                ),
            )
        )

    if (
        analyzed_postings >= 50
        and extraction_coverage >= 90
        and not errors
        and top_skills
        and result.status == "success"
    ):

        confidence = "High"

        confidence_reason = (
            "At least 50 postings analyzed "
            "with at least 90% coverage."
        )

    elif (
        analyzed_postings >= 20
        and extraction_coverage >= 60
        and top_skills
    ):

        confidence = "Medium"

        confidence_reason = (
            "Moderate skill extraction evidence "
            "is available."
        )

    else:

        confidence = "Low"

        confidence_reason = (
            "Limited skill extraction evidence "
            "or incomplete coverage."
        )

    top_skills = [skill.model_copy(update={"confidence": individual_skill_confidence(
        skill.posting_count, analyzed_postings, confidence)}) for skill in top_skills]

    return SkillsAnalysis(
        total_postings=total_postings,
        eligible_postings=eligible_postings,
        analyzed_postings=analyzed_postings,
        missing_description_count=(
            missing_description_count
        ),
        failed_postings=failed_postings,
        batches_attempted=batches_attempted,
        batches_failed=batches_failed,
        extraction_coverage=round(
            extraction_coverage,
            2,
        ),
        top_skills=top_skills,
        confidence=confidence,
        confidence_reason=confidence_reason,
        errors=errors,
    )
