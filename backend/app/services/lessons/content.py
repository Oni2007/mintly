"""Reads lessons and quizzes from the backend/content/ folder.

A lesson file looks like this:

    ---
    title: "Emergency fund"          <- YAML frontmatter: metadata, key terms,
    level: 1                            sources and the end-of-lesson quiz
    ...
    ---
    ## What is an emergency fund?    <- Markdown body: one "## heading" per section
    ...

The Markdown files are the single source of truth for lesson text. The database
only stores lesson metadata and the searchable chunks made from this text.
"""

import hashlib
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

from app.config import get_settings

# Bump this when chunker.py changes how lessons are split, so that every lesson
# gets a new hash and is re-embedded on the next start.
CHUNKER_VERSION = "2"


@dataclass
class Question:
    question: str
    options: list[str]
    correct: int          # zero-based index into options
    explanation: str
    topic: str = ""       # lesson slug this question belongs to (placement and level quizzes)


@dataclass
class Section:
    anchor: str           # URL fragment, e.g. "where-to-keep-it"
    title: str
    markdown: str


@dataclass
class LessonContent:
    slug: str
    title: str
    level: int
    order: int
    summary: str
    status: str                       # draft | published
    key_terms: list[dict]             # [{"term": ..., "meaning": ...}]
    sources: list[dict]               # [{"title": ..., "url": ..., "licence": ...}]
    quiz: list[Question]
    sections: list[Section]
    content_hash: str


@dataclass
class Quiz:
    title: str
    description: str
    questions: list[Question]


@dataclass
class ContentStore:
    lessons: dict[str, LessonContent] = field(default_factory=dict)   # by slug
    levels: list[dict] = field(default_factory=list)
    placement_quiz: Quiz | None = None
    level_quizzes: dict[int, Quiz] = field(default_factory=dict)      # by level number

    def lessons_for_level(self, level: int, *, published_only: bool = True) -> list[LessonContent]:
        lessons = [
            lesson
            for lesson in self.lessons.values()
            if lesson.level == level and (lesson.status == "published" or not published_only)
        ]
        return sorted(lessons, key=lambda lesson: lesson.order)

    def level_title(self, level: int) -> str:
        for entry in self.levels:
            if entry["level"] == level:
                return entry["title"]
        return f"Level {level}"


def slugify(text: str) -> str:
    """'Where to keep it' -> 'where-to-keep-it'. Used for section anchors."""
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "section"


def _parse_questions(raw: list[dict], *, topic_key: str = "topic") -> list[Question]:
    questions = []
    for item in raw or []:
        options = [str(option) for option in item["options"]]
        correct = int(item["correct"])
        if len(options) != 4 or not 0 <= correct < 4:
            raise ValueError(f"Question needs 4 options and a correct index 0-3: {item['question']!r}")
        questions.append(
            Question(
                question=str(item["question"]),
                options=options,
                correct=correct,
                explanation=str(item.get("explanation", "")),
                topic=str(item.get(topic_key, "")),
            )
        )
    return questions


def _split_sections(body: str) -> list[Section]:
    """Split the Markdown body into sections at every '## ' heading."""
    sections: list[Section] = []
    title, lines = "Overview", []

    def flush() -> None:
        markdown = "\n".join(lines).strip()
        if markdown:
            sections.append(Section(anchor=slugify(title), title=title, markdown=markdown))

    for line in body.splitlines():
        if line.startswith("## "):
            flush()
            title, lines = line[3:].strip(), []
        else:
            lines.append(line)
    flush()
    return sections


def parse_lesson_file(path: Path) -> LessonContent:
    raw = path.read_text(encoding="utf-8")
    if not raw.startswith("---"):
        raise ValueError(f"{path.name}: missing YAML frontmatter")
    _, frontmatter, body = raw.split("---", 2)
    meta = yaml.safe_load(frontmatter)

    # "03-emergency-fund.md" -> "emergency-fund"
    slug = re.sub(r"^\d+-", "", path.stem)
    digest = hashlib.sha256((CHUNKER_VERSION + raw).encode("utf-8")).hexdigest()

    return LessonContent(
        slug=slug,
        title=str(meta["title"]),
        level=int(meta["level"]),
        order=int(meta["order"]),
        summary=str(meta.get("summary", "")),
        status=str(meta.get("status", "draft")),
        key_terms=list(meta.get("key_terms") or []),
        sources=list(meta.get("sources") or []),
        quiz=_parse_questions(meta.get("quiz") or []),
        sections=_split_sections(body),
        content_hash=digest,
    )


def _load_quiz(path: Path, *, topic_key: str) -> Quiz:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return Quiz(
        title=str(data["title"]),
        description=str(data.get("description", "")),
        questions=_parse_questions(data["questions"], topic_key=topic_key),
    )


def load_content(content_dir: str | Path) -> ContentStore:
    root = Path(content_dir)
    store = ContentStore()

    for path in sorted(root.glob("level*/*.md")):
        lesson = parse_lesson_file(path)
        if lesson.slug in store.lessons:
            raise ValueError(f"Two lesson files share the slug {lesson.slug!r}")
        store.lessons[lesson.slug] = lesson

    levels_file = root / "levels.yaml"
    if levels_file.exists():
        store.levels = yaml.safe_load(levels_file.read_text(encoding="utf-8"))["levels"]

    placement_file = root / "placement-quiz.yaml"
    if placement_file.exists():
        store.placement_quiz = _load_quiz(placement_file, topic_key="topic")

    # level1-quiz.yaml, level2-quiz.yaml, ...
    for path in sorted(root.glob("level*-quiz.yaml")):
        level = int(re.search(r"level(\d+)-quiz", path.name).group(1))
        store.level_quizzes[level] = _load_quiz(path, topic_key="lesson")

    return store


@lru_cache
def get_content() -> ContentStore:
    """The content, loaded once per process. Restart the backend after editing content."""
    return load_content(get_settings().content_dir)
