from uuid import uuid4
from pprint import pprint

from langgraph.types import Command

from app.graph.workflow import build_graph
from pathlib import Path

from app.services.report_exporter import (
    export_report,
)

def main():

    graph = build_graph()

    config = {
        "configurable": {
            "thread_id": str(uuid4())
        }
    }

    print("\n=== Talent Market Scout ===\n")

    user_request = input(
        "Enter hiring request: "
    )

    print("\nUnderstanding hiring request...")

    result = graph.invoke(
        {
            "user_request": user_request,
        },
        config=config,
    )

    while result.get("__interrupt__"):

        interruption = result["__interrupt__"][0]

        payload = interruption.value

        print("\nAgent needs clarification:")

        answers = {}

        for field, question in zip(
            payload["fields"],
            payload["questions"],
        ):
            answers[field] = input(
                f"{question}\n> "
            ).strip()

        print("\nResuming agent...\n")

        result = graph.invoke(
            Command(resume=answers),
            config=config,
        )

    print("\n=== Hiring Requirements ===\n")

    for field in [
        "role",
        "location",
        "seniority",
        "work_mode",
        "clarification_count",
        "status",
    ]:
        print(
            f"{field}: {result.get(field)}"
        )

    plan = result.get("search_plan")

    if plan:

        print("\n=== Search Plan ===\n")

        print(
            plan.model_dump_json(indent=2)
        )

    search_result = result.get("search_result")

    if search_result:

        print("\n=== Market Evidence ===\n")

        print(
            search_result.model_dump_json(
                indent=2,
                exclude={"jobs"},
            )
        )

        print("\n=== Sample Jobs ===\n")

        for job in search_result.jobs[:5]:

            print(
                f"{job.title} | "
                f"{job.company} | "
                f"{job.location}"
            )
    combined = result.get(
    "combined_intelligence"
)

    if combined is not None:

        print(
            "\n=== Combined Market Intelligence ===\n"
        )

        print(
            combined.model_dump_json(
                indent=2
            )
        )

        print(
            "\nIntelligence completion:",
            combined.status,
        )

    else:

        print(
            "\nMarket intelligence is unavailable."
        )
    print("\n=== Search History ===\n")

   
    pprint(
        result.get("search_history", [])
    )

    print(
        "\nEvidence sufficient:",
        result.get("evidence_sufficient"),
    )

    if result.get("run_notes"):

        print("\n=== Run Notes ===")

        for note in result["run_notes"]:
            print(f"- {note}")

    if result.get("errors"):

        print("\n=== Errors ===")

        for error in result["errors"]:
            print(f"- {error}")

    brief = result.get(
        "talent_market_brief"
    )

    if brief is not None:

        print(
            "\n=== Talent Market Brief ===\n"
        )

        print("Title:", brief.title)

        print("Report ID:", brief.report_id)

        print("Report status:", brief.status)

        print(
            "Hiring outlook:",
            brief.hiring_outlook.classification,
        )

        print(
            "Outlook confidence:",
            brief.hiring_outlook.confidence,
        )

        if brief.recommendation_analysis:

            print(
                "\nExecutive summary:\n"
            )

            print(
                brief.recommendation_analysis
                .executive_summary
            )

        output_dir = (
            Path("outputs")
            / brief.report_id
        )

        try:

            paths = export_report(
                brief,
                output_dir=output_dir,
            )

            print(
                "\n=== Exported Reports ===\n"
            )

            for file_type, path in paths.items():

                print(
                    f"{file_type.upper()}: "
                    f"{path.resolve()}"
                )

        except OSError as exc:

            print(
                "\nReport generation succeeded, "
                "but file export failed:",
                type(exc).__name__,
            )

    print(
        "\nFinal status:",
        result.get("status"),
    )


if __name__ == "__main__":
    main()