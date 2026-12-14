import pytest

from app.services.relevance import classify_title, tokens


@pytest.mark.parametrize(('title', 'role', 'variants'), [
    ('Python Backend Developer', 'Python Developer', ['Backend Developer Python']),
    ('Senior Java Developer ID90127', 'Java Developer', []),
    ('Java Developer - Onsite', 'Java Developer', []),
    ('Developer Python', 'Python Developer', []),
    ('Software Engineer II - Python', 'Python Software Engineer', []),
    ('Senior_Data_Analyst', 'Data Analyst', []),
])
def test_equivalent_titles(title, role, variants):
    assert classify_title(title, role, variants) == 'relevant'


@pytest.mark.parametrize('title', [
    'Python Trainer', 'Python SRE Production Support Engineer',
    'Java Angular Developer', 'Python Developer Intern',
    'Python Developer Manager', 'Python Developer Trainee',
])
def test_no_automatic_promotion(title):
    assert classify_title(title, 'Python Developer', []) != 'relevant'


def test_seniority_alias():
    assert classify_title('Sr. Python Developer', 'Python Developer', [], 'Senior') == 'relevant'
    assert classify_title('Junior Python Developer', 'Python Developer', [], 'Senior') == 'uncertain'


def test_technology_tokens():
    assert tokens('C++ / C#') == ['c++', 'c#']
