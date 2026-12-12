import json

from types import SimpleNamespace

from app.services.report_exporter import (
    format_number,
    format_salary,
    escape_markdown,
    export_report,
)


def test_format_missing_number():

    assert (
        format_number(None)
        == "Not available"
    )


def test_format_integer():

    assert format_number(1586) == "1,586"


def test_format_missing_salary():

    assert (
        format_salary(None, "INR")
        == "Not available"
    )


def test_format_salary_currency():

    assert (
        format_salary(1800000, "INR")
        == "INR 1,800,000.00"
    )


def test_escape_markdown_table():

    assert (
        escape_markdown("Python|SQL\nAWS")
        == "Python\\|SQL AWS"
    )


def test_export_creates_files(
    tmp_path,
    monkeypatch,
):

    brief = SimpleNamespace(
        model_dump_json=lambda **kwargs: (
            json.dumps({
                "report_id": "test-report",
                "status": "complete",
            })
        )
    )

    monkeypatch.setattr(
        "app.services.report_exporter.render_markdown",
        lambda brief: "# Test Report\n",
    )

    paths = export_report(
        brief,
        output_dir=tmp_path / "report",
    )

    assert paths["json"].exists()

    assert paths["markdown"].exists()

    payload = json.loads(
        paths["json"].read_text(
            encoding="utf-8"
        )
    )

    assert (
        payload["report_id"]
        == "test-report"
    )

    assert (
        paths["markdown"].read_text(
            encoding="utf-8"
        )
        == "# Test Report\n"
    )


def test_export_uses_utf8(
    tmp_path,
    monkeypatch,
):

    brief = SimpleNamespace(
        model_dump_json=lambda **kwargs: (
            json.dumps(
                {"currency": "₹"},
                ensure_ascii=False,
            )
        )
    )

    monkeypatch.setattr(
        "app.services.report_exporter.render_markdown",
        lambda brief: "# Salary: ₹18 lakh\n",
    )

    paths = export_report(
        brief,
        output_dir=tmp_path,
    )

    assert "₹" in paths["json"].read_text(
        encoding="utf-8"
    )

    assert "₹" in paths["markdown"].read_text(
        encoding="utf-8"
    )

    