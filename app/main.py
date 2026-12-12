from pprint import pprint

from app.graph.workflow import build_graph


def main():
    graph = build_graph()

    user_request = input("Enter hiring request: ")

    result = graph.invoke({
        "user_request": user_request,
    })

    print("\nAgent State:")
    pprint(result)


if __name__ == "__main__":
    main()