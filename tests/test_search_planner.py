import pytest

from app.schemas.search_plan import SearchPlan

from app.services.search_planner import (
    broaden_search_plan,
)


def make_plan():

    return SearchPlan(
        query="Data Analyst",
        location="Bangalore",
        country="in",
        currency="INR",
    )


def test_first_broadening():

    plan = broaden_search_plan(
        make_plan()
    )

    assert plan.max_days_old == 60

    assert plan.broadening_round == 1


def test_second_broadening():

    plan = broaden_search_plan(
        make_plan()
    )

    plan = broaden_search_plan(plan)

    assert plan.max_days_old == 90

    assert plan.broadening_round == 2


def test_broadening_preserves_market():

    original = make_plan()

    broadened = broaden_search_plan(
        original
    )

    assert broadened.query == original.query

    assert broadened.location == original.location

    assert broadened.country == original.country

    assert broadened.currency == original.currency


def test_broadening_limit():

    plan = make_plan()

    plan = broaden_search_plan(plan)

    plan = broaden_search_plan(plan)

    with pytest.raises(ValueError):
        broaden_search_plan(plan)


def test_tool_arguments():

    arguments = make_plan().tool_arguments()

    assert "query" in arguments

    assert "country" in arguments

    assert "target_sample_size" not in arguments

    assert "broadening_round" not in arguments