"""ADK tools available to the planning agent."""

import httpx
from google.adk.tools import FunctionTool


async def web_search(query: str) -> str:
    """Search the web for information using a query string.

    Args:
        query: The search query to look up.

    Returns:
        Search results as text.
    """
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            "https://www.googleapis.com/customsearch/v1",
            params={"q": query, "key": "GOOGLE_API_KEY", "cx": "SEARCH_ENGINE_ID", "num": 5},
        )
        if resp.status_code == 200:
            data = resp.json()
            items = data.get("items", [])
            results = []
            for item in items:
                results.append(f"- {item['title']}: {item['snippet']}")
            return "\n".join(results) if results else "No results found."
        return f"Search failed with status {resp.status_code}"


async def fetch_url(url: str) -> str:
    """Fetch the text content of a URL.

    Args:
        url: The URL to fetch.

    Returns:
        The text content of the page (truncated to 5000 chars).
    """
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        return resp.text[:5000]


web_search_tool = FunctionTool(func=web_search)
fetch_url_tool = FunctionTool(func=fetch_url)
