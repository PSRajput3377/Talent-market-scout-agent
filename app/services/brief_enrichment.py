from datetime import datetime, timezone
from statistics import median
from app.schemas.brief_enrichment import (
    BriefEnrichment, HiringRecommendations, MarketInsight,
    PostingRecency, SalaryBand,
)
from app.schemas.market_intelligence import EvidenceConfidence
from app.schemas.search_result import SearchResult
from app.schemas.combined_intelligence import CombinedIntelligence
from app.services.confidence import demand_confidence



def parse_timestamp(value):
    try:
        dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if dt.tzinfo is None:
            return None
        return dt.astimezone(timezone.utc)
    except (ValueError, TypeError, AttributeError, OverflowError):
        return None


def analyze_recency(result: SearchResult) -> PostingRecency:
    reference = parse_timestamp(result.retrieved_at)
    ages, ids = [], []
    for index, job in enumerate(result.jobs, 1):
        created = parse_timestamp(job.created_at)
        if reference is None or created is None or created > reference:
            continue
        ages.append((reference - created).total_seconds() / 86400)
        ids.append(f'job_{index}')
    count = len(ages)
    confidence = demand_confidence(count, result.status)
    if count < len(result.jobs) * 0.8:
        confidence = EvidenceConfidence(level='Low', evidence_count=count,
            reason='Fewer than 80% of collected postings have usable timestamps.')
    return PostingRecency(valid_count=count, unavailable_count=len(result.jobs)-count,
        within_7_days=sum(age <= 7 for age in ages),
        within_30_days=sum(age <= 30 for age in ages),
        median_age_days=round(median(ages), 2) if ages else None,
        confidence=confidence, posting_ids=ids)


def build_enrichment(role: str, result: SearchResult,
                     intelligence: CombinedIntelligence, registry: dict[str, dict]) -> BriefEnrichment:
    demand, salary = intelligence.market.demand, intelligence.market.salary
    comparable = salary.comparable_count if salary.comparable_count is not None else salary.disclosed_count
    recency = analyze_recency(result)
    registry['demand.recency'] = recency.model_dump(mode='json')
    insights = [MarketInsight(finding=f'Collected {demand.sample_size} unique postings.',
        confidence=demand.confidence, evidence_ids=['demand.sample']),
        MarketInsight(finding=f'Identified {demand.unique_employers} employers.',
        confidence=demand_confidence(demand.known_employer_postings, result.status),
        evidence_ids=['demand.employers']),
        MarketInsight(finding=f'{recency.within_7_days} of {recency.valid_count} dated postings were created within seven days of retrieval.' if recency.valid_count else 'Posting recency is unavailable.',
        confidence=recency.confidence, evidence_ids=['demand.recency']),
        MarketInsight(finding=f'{comparable} of {salary.sample_size} postings provide comparable salaries; {salary.disclosed_count} disclosed non-predicted salaries.',
        confidence=salary.confidence, evidence_ids=['salary.disclosure'])]
    if salary.median_salary is not None:
        insights.append(MarketInsight(finding=f'Observed median salary: {salary.currency} {salary.median_salary:,.2f} ({salary.salary_period} equivalent).',
            confidence=salary.confidence, evidence_ids=['salary.median']))
    if salary.provisional is not None:
        provisional = salary.provisional
        insights.append(MarketInsight(
            finding=f'Provisional median: {provisional.currency} {provisional.median_salary:,.2f}; annual period assumed, not verified.',
            confidence=provisional.confidence, evidence_ids=['salary.provisional']))
    title_ids = [f'job_{i}' for i, job in enumerate(result.jobs, 1)
                 if ' '.join(job.title.casefold().split()) == ' '.join(role.casefold().split())]
    registry['recommendation.title'] = {'value': role, 'posting_ids': title_ids,
        'evidence_count': len(title_ids), 'confidence': 'Low',
        'description': 'Confirmed requested title; exact normalized title matches only.'}
    title_confidence = EvidenceConfidence(level='Low', evidence_count=len(title_ids),
        reason='Uses the confirmed role; exact title matches do not establish title effectiveness.')
    available = (comparable >= 2 and salary.percentile_25 is not None
                 and salary.percentile_75 is not None and 0 < salary.percentile_25 <= salary.percentile_75)
    band = SalaryBand(lower=salary.percentile_25 if available else None,
        upper=salary.percentile_75 if available else None, currency=salary.currency,
        period=salary.salary_period, status='benchmark_only' if available else 'unavailable',
        confidence=salary.confidence, evidence_ids=['salary.quartiles'] if available else ['salary.disclosure'],
        guidance='Use the observed middle 50% as a starting point for salary research; verify pay period, role fit and offer competitiveness before setting a band.' if available else 'Insufficient explicit-period salary observations to suggest a numerical band; any provisional benchmark is research only.')
    jd_skills = []
    skills = intelligence.skills
    if skills is not None:
        for i, skill in enumerate(skills.top_skills[:3], 1):
            if skill.posting_count <= 0:
                continue
            item = MarketInsight(finding=skill.skill,
                confidence=EvidenceConfidence(level=skills.confidence, evidence_count=skill.posting_count,
                    reason='Observed skill mentions; validate relevance before making mandatory.'),
                evidence_ids=[f'skills.{i}'])
            jd_skills.append(item)
            insights.append(item)
    matching = f"The provider reported {demand.total_matching_jobs:,} matching advertisements, and the research" if demand.total_matching_jobs is not None else "The research"
    summary = (f"{matching} collected {demand.sample_size:,} unique job postings across {demand.unique_employers:,} identified employers. "
               f"Non-predicted salaries were disclosed for {salary.disclosed_count:,} of {salary.sample_size:,} postings; {comparable:,} were comparable, with {salary.confidence.level.lower()} confidence in compensation benchmarking. "
               "Job advertisements indicate advertised employer demand, not candidate supply or measured hiring difficulty.")
    if salary.provisional is not None:
        summary = summary.replace("Job advertisements indicate", "A separate provisional salary benchmark assumes an unverified annual period; job advertisements indicate")
    return BriefEnrichment(executive_summary=summary, insights=insights,
        recency=recency, hiring_recommendations=HiringRecommendations(suggested_title=role,
            title_confidence=title_confidence, title_evidence_ids=['recommendation.title'],
            salary_band=band, jd_skills=jd_skills), assumptions=[
            'Only supported explicit salary periods are annualized; unknown periods are excluded from the strict benchmark; missing Adzuna periods may be shown separately under an unverified annual assumption. Currency may be inferred from market country; full-time-equivalent conversions and mixed seniority limit comparability.',
            'Posting age uses timezone-aware provider creation timestamps relative to retrieval, not vacancy opening dates.',
            'Collected postings are a non-random sample; provider matches are not verified unique vacancies.',
            'Confidence and hiring outlook thresholds are engineering heuristics, not calibrated probabilities.',
            'Suggested title preserves the confirmed role; observed skills are starting points for job description design.',
        ])
