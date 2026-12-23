import re
from urllib.parse import urlparse

from agents import writer_chain, critic_chain
from tools import web_search, scrape_url


def _extract_urls(search_text: str, limit: int = 3) -> list[str]:
    """Extract unique HTTP(S) URLs from Tavily's formatted search output."""
    candidates = re.findall(r"https?://[^\s<>\"']+", search_text or "")
    urls = []
    seen = set()
    for candidate in candidates:
        url = candidate.rstrip(".,);]")
        parsed = urlparse(url)
        if parsed.scheme in {"http", "https"} and parsed.netloc and url not in seen:
            seen.add(url)
            urls.append(url)
        if len(urls) >= limit:
            break
    return urls


def _run_step(step_name: str, operation):
    try:
        return operation()
    except Exception as exc:
        raise RuntimeError(
            f"{step_name} failed ({type(exc).__name__}): {exc}"
        ) from exc


def run_research_pipeline(topic: str) -> dict:
    """Run search, page extraction, report writing, and report critique."""
    if not topic or not topic.strip():
        raise ValueError("Research topic cannot be empty.")

    topic = topic.strip()
    state = {}

    # Call Tavily directly rather than asking the Mistral model to invoke a
    # LangChain tool. This avoids relying on provider tool-calling support.
    state["search_results"] = _run_step(
        "Tavily web search",
        lambda: web_search.invoke({"query": topic}),
    )

    urls = _extract_urls(state["search_results"])
    scraped_pages = []
    for url in urls:
        page_text = _run_step(
            f"Source extraction for {url}",
            lambda url=url: scrape_url.invoke({"url": url}),
        )
        scraped_pages.append(f"Source: {url}\n{page_text}")

    state["scraped_content"] = (
        "\n\n---\n\n".join(scraped_pages)
        if scraped_pages
        else "No source pages could be extracted. Use the search snippets only."
    )

    research_combined = (
        f"SEARCH RESULTS:\n{state['search_results']}\n\n"
        f"EXTRACTED SOURCE CONTENT:\n{state['scraped_content']}"
    )

    state["report"] = _run_step(
        "Mistral report generation",
        lambda: writer_chain.invoke({
            "topic": topic,
            "research": research_combined,
        }),
    )

    state["feedback"] = _run_step(
        "Mistral report review",
        lambda: critic_chain.invoke({"report": state["report"]}),
    )

    return state


if __name__ == "__main__":
    research_topic = input("Enter a research topic: ").strip()
    output = run_research_pipeline(research_topic)
    print("\nFINAL RESEARCH REPORT\n")
    print(output["report"])
    print("\nCRITIC FEEDBACK\n")
    print(output["feedback"])
