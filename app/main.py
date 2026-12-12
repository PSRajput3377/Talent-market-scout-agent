from pprint import pprint
from uuid import uuid4

from langgraph.types import Command

from app.graph.workflow import build_graph


def main():
    graph = build_graph()

    # Unique identifier for this execution
    config = {
        "configurable": {
            "thread_id": str(uuid4())
        }
    }

    print("\n=== Talent Market Scout ===\n")

    user_request = input("Enter hiring request: ")

    result = graph.invoke(
        {
            "user_request": user_request,
        },
        config=config,
    )

    # Handle human-in-the-loop interruptions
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

    # Display final result
    print("\n=== Final Agent State ===")

    pprint(result)

    if result.get("status") == "ready_for_search":
        print("\nHiring request is ready for market research.")

    elif result.get("status") == "clarification_failed":
        print("\nUnable to resolve the hiring request.")
    
    elif result.get("status") == "validation_failed":
     print(
        "\nRequest validation could not be completed."
        "\nCheck the LLM configuration, API quota "
        "or network connection."
     )


if __name__ == "__main__":
    main()