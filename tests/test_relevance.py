from app.services.relevance import classify_title, filter_relevance
from app.schemas.search_result import SearchResult
from app.schemas.job_posting import JobPosting
from app.schemas.search_plan import SearchPlan
from app.graph.research_nodes import evaluate_evidence, select_best_result


def sample(titles):
    return SearchResult(query="Data Analyst", location="Bangalore", country="in",
        currency="INR", max_days_old=30, retrieved_at="2026-01-01T00:00:00Z",
        total_matching_jobs=100, raw_jobs_retrieved=len(titles),
        unique_jobs_retrieved=len(titles), jobs=[JobPosting(title=t, currency="INR") for t in titles])


def test_exact():
    assert classify_title("Data Analyst", "Data Analyst", []) == "relevant"


def test_modifier():
    assert classify_title("Senior Data Analyst", "Data Analyst", []) == "relevant"


def test_variant():
    assert classify_title("Analytics Specialist", "Data Analyst", ["Analytics Specialist"]) == "relevant"


def test_uncertain():
    assert classify_title("Data Analyst Manager", "Data Analyst", []) == "uncertain"


def test_irrelevant():
    assert classify_title("Sales Executive", "Data Analyst", []) == "irrelevant"


def test_seniority():
    assert classify_title("Junior Data Analyst", "Data Analyst", [], "Senior") == "uncertain"


def test_counts():
    original = sample(["Data Analyst", "Business Analyst", "Sales Executive"])
    result = filter_relevance(original, "Data Analyst", [])
    assert result.relevance == {"collected": 3, "relevant": 1, "uncertain": 1, "irrelevant": 1}
    assert result.unique_jobs_retrieved == len(result.jobs) == 1
    assert result.total_matching_jobs == 100
    assert original.unique_jobs_retrieved == 3


def test_idempotent():
    result = filter_relevance(sample(["Data Analyst"]), "Data Analyst", [])
    assert filter_relevance(result, "Data Analyst", []) is result


def test_sufficiency():
    result = filter_relevance(sample(["Sales Executive"] * 40 + ["Data Analyst"]), "Data Analyst", [])
    plan = SearchPlan(query="Data Analyst", location="Bangalore", country="in", currency="INR")
    assert not evaluate_evidence({"search_result": result, "search_plan": plan})["evidence_sufficient"]


def test_best_relevant_sample():
    first = filter_relevance(sample(["Data Analyst"] * 2), "Data Analyst", [])
    second = filter_relevance(sample(["Sales Executive"] * 40), "Data Analyst", [])
    assert select_best_result(first, second) is first


def test_variants_not_tool_arguments():
    plan = SearchPlan(query="Data Analyst", location="Bangalore", country="in", currency="INR", title_variants=["Analytics Specialist"])
    assert "title_variants" not in plan.tool_arguments()
