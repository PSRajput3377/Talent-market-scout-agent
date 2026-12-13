from pathlib import Path
from app.services.confidence import resolve_skill_confidence

from app.schemas.talent_market_brief import (
    TalentMarketBrief,
)


def format_number(value) -> str:

    if value is None:
        return "Not available"

    if isinstance(value, float):
        return f"{value:,.2f}"

    return f"{value:,}"


def format_salary(
    value: float | None,
    currency: str,
) -> str:

    if value is None:
        return "Not available"

    return f"{currency} {value:,.2f}"


def escape_markdown(value) -> str:

    if value is None:
        return "Not available"

    return (
        str(value)
        .replace("\\", "\\\\")
        .replace("|", "\\|")
        .replace("\r", " ")
        .replace("\n", " ")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def render_markdown(
    brief: TalentMarketBrief,
) -> str:

    requirements = brief.hiring_requirements
    research = brief.research

    demand = brief.intelligence.market.demand
    salary = brief.intelligence.market.salary
    skills = brief.intelligence.skills

    outlook = brief.hiring_outlook
    analysis = brief.recommendation_analysis

    lines = [
        f"# {escape_markdown(brief.title)}",
        "",
        f"**Report ID:** {brief.report_id}",
        f"**Generated at:** {brief.generated_at}",
        f"**Report status:** {brief.status}",
        f"**Data source:** {research.source}",
        "",
        "## 1. Executive Summary",
        "",
    ]

    if brief.enrichment is not None:
        lines.append(escape_markdown(brief.enrichment.executive_summary))
    elif analysis is not None:

        lines.append(
            escape_markdown(
                analysis.executive_summary
            )
        )

    else:

        lines.append(
            "AI-generated recommendations were "
            "unavailable. Verified analytical "
            "results are presented below."
        )

    if brief.enrichment is not None:
        lines.extend(render_enrichment(brief.enrichment))

    lines.extend([
        "",
        "## 2. Hiring Requirements",
        "",
        "| Field | Value |",
        "|---|---|",
        f"| Original request | {escape_markdown(requirements.original_request)} |",
        f"| Role | {escape_markdown(requirements.role)} |",
        f"| Location | {escape_markdown(requirements.location)} |",
        f"| Seniority | {escape_markdown(requirements.seniority)} |",
        f"| Work mode | {escape_markdown(requirements.work_mode)} |",
        f"| Requested currency | {escape_markdown(requirements.requested_currency)} |",
        f"| Clarification rounds | {requirements.clarification_count} |",
        "",
    ])

    if requirements.clarification_history:

        lines.extend([
            "### Clarification History",
            "",
        ])

        for entry in requirements.clarification_history:

            lines.append(
                f"- {escape_markdown(entry)}"
            )

    lines.extend([
        "",
        "## 3. Demand Intelligence",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Provider matching advertisements | {format_number(demand.total_matching_jobs)} |",
        f"| Unique collected postings | {demand.sample_size} |",
        f"| Unique identified employers | {demand.unique_employers} |",
        f"| Search window | {demand.search_window_days} days |",
        f"| Leading employer share | {format_number(demand.top_employer_share)}% |"
        if demand.top_employer_share is not None
        else "| Leading employer share | Not available |",
        f"| Confidence | {demand.confidence.level} |",
        f"| Evidence count | {demand.confidence.evidence_count} |",
        "",
        escape_markdown(demand.confidence.reason),
        "",
        "### Leading Employers",
        "",
        "| Employer | Postings | Sample share |",
        "|---|---:|---:|",
    ])

    for employer in demand.top_employers:

        lines.append(
            f"| {escape_markdown(employer.company)} "
            f"| {employer.posting_count} "
            f"| {employer.percentage:.2f}% |"
        )

    if not demand.top_employers:

        lines.append(
            "| Not available | — | — |"
        )

    lines.extend([
        "",
        "## 4. Compensation Intelligence",
        "",
        f"Currency: **{salary.currency}**",
        "",
        f"Salary period: **{salary.salary_period}**",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Median salary | {format_salary(salary.median_salary, salary.currency)} |",
        f"| 25th percentile | {format_salary(salary.percentile_25, salary.currency)} |",
        f"| 75th percentile | {format_salary(salary.percentile_75, salary.currency)} |",
        f"| Interquartile range | {format_salary(salary.interquartile_range, salary.currency)} |",
        f"| Disclosed salaries | {salary.disclosed_count} of {salary.sample_size} |",
        f"| Disclosure rate | {salary.disclosure_rate:.2f}% |",
        f"| Comparable salaries | {format_number(salary.comparable_count)} |",
        f"| Comparable coverage (%) | {format_number(salary.comparable_rate)} |",
        f"| Unknown period excluded from strict benchmark | {salary.unknown_period_count} |",
        f"| Currency mismatch excluded | {salary.currency_mismatch_count} |",
        f"| Conversion failure excluded | {salary.conversion_failure_count} |",
        f"| Predicted salaries excluded | {salary.predicted_count} |",
        f"| Unknown prediction status | {salary.unknown_prediction_count} |",
        f"| Missing salaries | {salary.missing_salary_count} |",
        f"| Confidence | {salary.confidence.level} |",
        f"| Evidence count | {salary.confidence.evidence_count} |",
        "",
        f"**Methodology:** {escape_markdown(salary.methodology)}",
        "",
        f"**Confidence rationale:** {escape_markdown(salary.confidence.reason)}",
        "",
        "## 5. Skills Intelligence",
        "",
    ])

    if salary.provisional is not None:
        provisional = salary.provisional
        position = lines.index("## 5. Skills Intelligence")
        lines[position:position] = [
            "### Provisional compensation benchmark (not verified annual pay)", "",
            f"- Observations: {provisional.count}; confidence: Low",
            f"- Median: {format_salary(provisional.median_salary, provisional.currency)}",
            f"- Middle 50%: {format_salary(provisional.percentile_25, provisional.currency)} to {format_salary(provisional.percentile_75, provisional.currency)}",
            f"- Assumption: {escape_markdown(provisional.assumption)}",
            "- Evidence: `salary.provisional`; not an offer recommendation.", "",
        ]

    if skills is None:

        lines.append(
            "Skills intelligence is unavailable."
        )

    else:

        lines.extend([
            f"- Analyzed postings: {skills.analyzed_postings}",
            f"- Total postings: {skills.total_postings}",
            f"- Extraction coverage: {skills.extraction_coverage:.2f}%",
            f"- Confidence: {skills.confidence}",
            f"- Confidence rationale: {escape_markdown(skills.confidence_reason)}",
            "",
            "| Rank | Skill | Postings | Frequency | Confidence | Evidence IDs |",
            "|---:|---|---:|---:|---|---|",
        ])

        for index, skill in enumerate(
            skills.top_skills,
            start=1,
        ):

            evidence_ids = ", ".join(
                skill.evidence_posting_ids
            )

            lines.append(
                f"| {index} "
                f"| {escape_markdown(skill.skill)} "
                f"| {skill.posting_count} "
                f"| {skill.percentage:.2f}% "
                f"| {resolve_skill_confidence(skill, skills).level} "
                f"| {escape_markdown(evidence_ids)} |"
            )

        if not skills.top_skills:

            lines.append(
                "| — | No verified skills | — | — | — | — |"
            )

        lines.extend([
            "",
            "Frequencies represent observed skill "
            "mentions in analyzed job descriptions, "
            "not universal role requirements.",
        ])

    lines.extend([
        "",
        "## 6. Hiring Outlook",
        "",
        f"**Classification:** {outlook.classification}",
        "",
        f"**Confidence:** {outlook.confidence}",
        "",
        escape_markdown(outlook.rationale),
        "",
        "### Supporting Evidence",
        "",
    ])

    for evidence_id in outlook.evidence_ids:

        lines.append(
            f"- `{evidence_id}`"
        )

    lines.extend([
        "",
        "## 7. Recruitment Recommendations",
        "",
    ])

    if analysis is None:

        lines.append(
            "AI-generated recommendations "
            "are unavailable for this run."
        )

    else:

        lines.extend([f"Generation method: {analysis.generation_method}", f"Rejected recommendations: {analysis.rejected_count}", ""])
        for reason in analysis.rejection_reasons:
            lines.append(f"- Rejection: {escape_markdown(reason)}")
        lines.append("")

        for index, recommendation in enumerate(
            analysis.recommendations,
            start=1,
        ):

            lines.extend([
                f"### {index}. {recommendation.category}",
                "",
                f"**Priority:** {recommendation.priority}",
                "",
                f"**Action:** {escape_markdown(recommendation.action)}",
                "",
                f"**Rationale:** {escape_markdown(recommendation.rationale)}",
                "",
                f"**Confidence:** {recommendation.confidence}",
                "",
                "**Evidence references:**",
                "",
            ])

            for reference in recommendation.evidence:

                lines.append(
                    f"- `{reference.evidence_id}`"
                )

            lines.append("")

    lines.extend([
        "",
        "## 8. Research Metadata",
        "",
        "| Field | Value |",
        "|---|---|",
        f"| Source | {research.source} |",
        f"| Search query | {escape_markdown(research.query)} |",
        f"| Search location | {escape_markdown(research.location)} |",
        f"| Country | {research.country} |",
        f"| Retrieved at | {research.retrieved_at} |",
        f"| Search window | {research.search_window_days} days |",
        f"| Raw postings | {research.raw_jobs_retrieved} |",
        f"| Unique postings | {research.unique_jobs_retrieved} |",
        f"| Duplicates removed | {research.duplicates_removed} |",
        f"| Invalid records skipped | {research.invalid_records_skipped} |",
        f"| Total API requests | {research.api_requests} |",
        f"| Broadening rounds | {research.broadening_count} |",
        "",
        "## 9. Limitations",
        "",
    ])

    for limitation in brief.limitations:

        lines.append(
            f"- {escape_markdown(limitation)}"
        )

    lines.extend([
        "",
        "## 10. Run Notes",
        "",
    ])

    if brief.run_notes:

        for note in brief.run_notes:

            lines.append(
                f"- {escape_markdown(note)}"
            )

    else:

        lines.append("No additional run notes.")

    lines.extend([
        "",
        "## 11. Errors and Warnings",
        "",
    ])

    warnings = list(brief.errors)

    if skills is not None:

        warnings.extend(skills.errors)

    if warnings:

        for warning in dict.fromkeys(warnings):

            lines.append(
                f"- {escape_markdown(warning)}"
            )

    else:

        lines.append(
            "No recorded errors or warnings."
        )

    lines.extend([
        "",
        "## 12. Evidence Traceability",
        "",
        "The accompanying JSON report contains "
        "the evidence registry and available "
        "posting references for this research run.",
        "",
        f"**Evidence registry entries:** {len(brief.evidence_registry)}",
        "",
        f"**Posting references:** {len(brief.posting_references)}",
        "",
        "---",
        "",
        "Generated by Talent Market Scout Agent.",
        "",
        "Source: Adzuna job advertisements.",
        "",
    ])

    return "\n".join(lines)


def export_report(
    brief: TalentMarketBrief,
    output_dir: str | Path = "outputs",
) -> dict[str, Path]:

    directory = Path(output_dir)

    directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    json_path = directory / "report.json"

    markdown_path = directory / "report.md"

    json_content = brief.model_dump_json(
        indent=2
    )

    markdown_content = render_markdown(
        brief
    )

    json_path.write_text(
        json_content + "\n",
        encoding="utf-8",
    )

    markdown_path.write_text(
        markdown_content,
        encoding="utf-8",
    )

    return {
        "json": json_path,
        "markdown": markdown_path,
    }


def render_enrichment(enrichment) -> list[str]:
    rec = enrichment.recency
    hiring = enrichment.hiring_recommendations
    band = hiring.salary_band
    lines = ["", "### Market insights", "",
        "| Finding | Confidence | Supporting postings | Evidence |",
        "|---|---|---:|---|",
    ]
    for item in enrichment.insights:
        lines.append(f"| {escape_markdown(item.finding)} | {item.confidence.level} | {item.confidence.evidence_count} | {escape_markdown(', '.join(item.evidence_ids))} |")
    lines.extend(["", "### Posting recency", "",
        f"- Valid timestamps: {rec.valid_count}; unavailable: {rec.unavailable_count}",
        f"- Within 7 days: {rec.within_7_days}; within 30 days: {rec.within_30_days}",
        f"- Median age (days): {format_number(rec.median_age_days)}",
        "", "### Suggested hiring parameters", "",
        f"- Job title: {escape_markdown(hiring.suggested_title)} ({hiring.title_confidence.level} confidence; {hiring.title_confidence.evidence_count} exact title matches)",
        f"- Salary benchmark: {format_salary(band.lower, band.currency)} to {format_salary(band.upper, band.currency)} ({band.period} equivalent; {band.confidence.level} confidence; {band.confidence.evidence_count} postings)" if band.lower is not None else "- Salary benchmark: Not available",
        f"- {escape_markdown(band.guidance)}",
        "- JD skills to consider:",
    ])
    for skill in hiring.jd_skills:
        lines.append(f"  - {escape_markdown(skill.finding)} ({skill.confidence.evidence_count} postings; {skill.confidence.level} confidence)")
    if not hiring.jd_skills:
        lines.append("  - No verified skills available.")
    lines.extend(["", "### Assumptions", ""])
    lines.extend(f"- {escape_markdown(a)}" for a in enrichment.assumptions)
    return lines
