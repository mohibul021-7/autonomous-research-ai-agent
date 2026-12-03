
import os

from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()


def get_search_client():
    api_key = os.getenv("TAVILY_API_KEY")

    if not api_key:
        raise ValueError("TAVILY_API_KEY is missing.")

    return TavilyClient(api_key=api_key)



def search_web(query: str, max_results: int = 5):
    """
    Search the internet using Tavily.
    Returns relevant webpages and their content.
    """

    client = get_search_client()

    # Validate and clean the search query
    query = str(query).strip()

    if not query:
        raise ValueError("Search query cannot be empty.")

    # Validate the number of results
    try:
        max_results = int(max_results)
    except (TypeError, ValueError):
        max_results = 5

    max_results = max(1, min(max_results, 20))

    # Diagnostic information (does not print API keys)
    print("\n--- TAVILY SEARCH DEBUG ---")
    print("Query:", repr(query))
    print("Query length:", len(query))
    print("Maximum results:", max_results)

    try:
        response = client.search(
            query=query,
            search_depth="advanced",
            max_results=max_results,
            include_answer=False
        )

    except Exception as error:
        print("TAVILY ERROR:", str(error))

        error_response = getattr(error, "response", None)

        if error_response is not None:
            print("TAVILY ERROR DETAILS:", error_response.text)

        raise

    results = []

    for item in response.get("results", []):
        results.append({
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "content": item.get("content", ""),
            "score": item.get("score", 0)
        })

    return results

