"""Splits a lesson into small, searchable chunks for the vector store.

Why chunk at all? An embedding of a whole lesson is a blur of every topic in it.
An embedding of one short passage is sharp, so a student's question lands on the
exact passage that answers it.

How we chunk:
  * each "## section" is split into passages of at most MAX_CHARS characters,
    always breaking between paragraphs, never in the middle of one;
  * each key term becomes its own tiny chunk ("Term: meaning"), which is the
    best possible match for "What is X?" questions.
"""

import re
from dataclasses import dataclass

from app.services.lessons.content import LessonContent

MAX_CHARS = 700
KEY_TERMS_ANCHOR = "key-terms"
KEY_TERMS_TITLE = "Key terms"


@dataclass
class Chunk:
    section_anchor: str
    section_title: str
    text: str


def markdown_to_text(markdown: str) -> str:
    """Remove Markdown symbols so the stored chunk reads as plain text."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", markdown)   # **bold** -> bold
    text = re.sub(r"`(.+?)`", r"\1", text)             # `code` -> code
    return text.strip()


def _pack_paragraphs(paragraphs: list[str]) -> list[str]:
    """Join paragraphs greedily into passages no longer than MAX_CHARS."""
    passages: list[str] = []
    current = ""
    for paragraph in paragraphs:
        if current and len(current) + len(paragraph) + 2 > MAX_CHARS:
            passages.append(current)
            current = paragraph
        else:
            current = f"{current}\n\n{paragraph}" if current else paragraph
    if current:
        passages.append(current)
    return passages


def chunk_lesson(lesson: LessonContent) -> list[Chunk]:
    chunks: list[Chunk] = []

    for term in lesson.key_terms:
        chunks.append(
            Chunk(KEY_TERMS_ANCHOR, KEY_TERMS_TITLE, f"{term['term']}: {term['meaning']}")
        )

    for section in lesson.sections:
        paragraphs = [p.strip() for p in markdown_to_text(section.markdown).split("\n\n") if p.strip()]
        for passage in _pack_paragraphs(paragraphs):
            chunks.append(Chunk(section.anchor, section.title, passage))

    return chunks


def text_for_embedding(lesson_title: str, chunk: Chunk) -> str:
    """What we actually embed: the passage plus where it comes from.

    Adding the lesson and section titles gives short passages the context they
    lack on their own (for example "Where to keep it" says nothing about what
    "it" is without the lesson title "Emergency fund").

    Key terms are embedded as a sentence, "KYC means: ... (Bank accounts and
    UPI)". On the evaluation set this matched "What is KYC?" style questions
    better than the bare "KYC: ..." line (0.69 -> 0.76 for that question).
    """
    if chunk.section_anchor == KEY_TERMS_ANCHOR:
        term, meaning = chunk.text.split(": ", 1)
        return f"{term} means: {meaning} ({lesson_title})"
    return f"{lesson_title}. {chunk.section_title}.\n{chunk.text}"
