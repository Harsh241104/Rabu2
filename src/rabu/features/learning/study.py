"""Read a selected official chapter and build an offline, text-only practice plan."""

import re
from html.parser import HTMLParser
from typing import Any
from urllib.request import HTTPRedirectHandler, build_opener

from rabu.domain.enums import GuidanceMode
from rabu.domain.models import AnalysisResponse, RoadmapStep
from rabu.privacy.redaction import redact_text

CHAPTERS = {
    "Control flow": "https://docs.python.org/3/tutorial/controlflow.html",
    "Data structures": "https://docs.python.org/3/tutorial/datastructures.html",
    "Errors and exceptions": "https://docs.python.org/3/tutorial/errors.html",
    "Modules": "https://docs.python.org/3/tutorial/modules.html",
    "Classes": "https://docs.python.org/3/tutorial/classes.html",
    "Input and output": "https://docs.python.org/3/tutorial/inputoutput.html",
    "JavaScript functions": "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Functions",
    "SQLite SELECT": "https://www.sqlite.org/lang_select.html",
}


class _Direct(HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


class _Sections(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.sections: list[str] = []
        self.title: str | None = None
        self.skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style", "nav", "footer", "aside", "template", "noscript"):
            self.skip += 1
        if not self.skip and len(self.sections) < 8 and tag in ("h2", "h3"):
            self.title = ""

    def handle_data(self, data: str) -> None:
        if not self.skip and self.title is not None:
            self.title += data[: max(0, 256 - len(self.title))]

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style", "nav", "footer", "aside", "template", "noscript"):
            self.skip = max(0, self.skip - 1)
            return
        if not self.skip and tag in ("h2", "h3") and self.title is not None:
            title = re.sub(
                r"^[0-9. ]+", "", " ".join(self.title.replace(chr(182), "").split())
            ).strip()
            if title and len(title) <= 100 and title not in self.sections:
                self.sections.append(redact_text(title))
            self.title = None


def chapter_plan(chapter: str, html: str) -> AnalysisResponse:
    url = CHAPTERS[chapter]
    parser = _Sections()
    parser.feed(html)
    topics = parser.sections[:8]
    if len(topics) < 4:
        raise ValueError("Incomplete tutorial")
    steps = [
        RoadmapStep(
            1,
            "Recall before reading",
            f"Write two questions about {chapter.lower()}. What would a correct example need to demonstrate?",
        )
    ]
    exercise = {
        "SQLite SELECT": "Sketch three input rows. Which result rows should your query return?",
        "JavaScript functions": "Predict a function's return value and which names are visible to it.",
        "Modules": "Predict which names an import makes available. Check with dir() in your own example.",
        "Classes": "Create two instances. Which changes affect both objects?",
        "Input and output": "Predict the exact text including line breaks. Compare with the result.",
    }.get(chapter, "Write a minimal example and predict its output before checking it.")
    for topic in topics:
        steps.append(
            RoadmapStep(
                len(steps) + 1,
                topic,
                f"Read the section on {topic}. {exercise}",
            )
        )
    sql = chapter == "SQLite SELECT"
    for title, question in [
        (
            "Trace by hand",
            "List the rows after each clause. Which clause changes the result?"
            if sql
            else "Make a table of variable values. Which line changes each one?",
        ),
        (
            "Test a boundary",
            "Change the input to an empty or single-item case. What should change?",
        ),
        (
            "Find a counterexample",
            "What input breaks your prediction? Explain the rule you missed.",
        ),
        (
            "Compare concepts",
            f"How does {topics[0]} differ from {topics[1]}? Give one example of each.",
        ),
        (
            "Check your recall",
            "Without the reference, answer the two questions you wrote. What needs another practice session?",
        ),
    ]:
        steps.append(RoadmapStep(len(steps) + 1, title, question))
    plan = AnalysisResponse(
        GuidanceMode.WORKFLOW,
        ("Python practice - " if url.startswith("https://docs.python.org/") else "Practice - ")
        + chapter,
        "Official section outline and local exercises. Source: " + url,
        steps=tuple(steps),
        ignored_features=("Advanced sections beyond the first eight", "External libraries"),
    )
    plan.validate()
    return plan


def fetch_chapter(chapter: str) -> AnalysisResponse:
    url = CHAPTERS[chapter]
    with build_opener(_Direct()).open(url, timeout=10) as response:
        if response.geturl() != url or response.headers.get_content_type() != "text/html":
            raise ValueError("Unexpected tutorial response")
        data = response.read(1_000_001)
    if len(data) > 1_000_000:
        raise ValueError("Tutorial too large")
    return chapter_plan(chapter, data.decode("utf-8"))
