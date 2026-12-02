"""Guardrail: spot requests for personal investment advice BEFORE anything else runs.

Mintly is education only. If a student asks what to buy, sell or hold, the
tutor gives a fixed refusal. No vector search and no LLM call happen, so the
refusal is instant, free, and cannot be talked around.

This file uses plain keyword rules, not an LLM. Two checks run in order:

  1. WORD CHECK - the question contains all three of:
                    an ASKING word  (should, which, best, recommend ...)
                    an ACTION word  (buy, sell, hold, invest ...)
                    an ASSET word   (stock, crypto, mutual fund ...)
                  Example: "Which stock should I buy this week?"

  2. PATTERNS   - phrases that are advice requests on their own
                  ("crypto tips", "will Bitcoin go up", "where should I invest").

The word check needs all three groups so that normal questions get through:
"Should I buy a new phone or save?" has no asset word, and "What is a stock?"
has no asking or action word.

One exception: a safety question ("Are stock tip groups a scam?", "Should I
trust stock tips on Telegram?") is not an advice request, so the PATTERNS check
lets it through to the Scams and fraud and Spotting bad advice lessons. The
word check still applies to it.

Level 3 teaches what shares, funds and SIPs ARE, so "What is a mutual fund?"
must pass. It has no asking + action pair, so it does. "Which mutual fund
should I buy?" has all three groups and is refused.

To change the behaviour, edit the lists below. tests/test_tutor.py has examples
of questions that must be refused and questions that must not be.
"""

import re

REFUSAL_MESSAGE = (
    "I can't help with that one. Mintly is for education only, so I don't give "
    "personal investment advice or say what to buy, sell or hold. I can explain how "
    "money basics work, though. Try asking \"What is an emergency fund?\" or "
    "\"How does the 50/30/20 rule work?\""
)

# Things people invest or speculate in. Note what is NOT here: plain "fund"
# (so "emergency fund" is safe) and singular "share" (so "share my OTP" is safe).
ASSET = (
    r"stocks?|shares|share market|equit(?:y|ies)|crypto(?:currency|currencies)?|bitcoin|btc|"
    r"ethereum|dogecoin|altcoins?|nfts?|mutual funds?|index funds?|etfs?|ipos?|sips?|"
    r"nifty|sensex|smallcaps?|midcaps?|f&o|forex|gold|portfolio"
)
ASKING = r"should|shall|which|best|top|recommend(?:ed|ation|ations)?|suggest|advise|advice|worth|tell me"
ACTION = r"buy|buying|sell|selling|hold|holding|invest|investing|purchase|exit|book profits?"
# Words that mark a SAFETY question ("can I trust...", "is this a scam...").
SCAM = (
    r"scams?|scammers?|frauds?|fraudsters?|fake|cheat(?:ed|ing)?|trust(?:ed|worthy)?|genuine|"
    r"legit(?:imate)?|registered|unregistered|finfluencers?|red flags?"
)

_ASSET_RE = re.compile(rf"\b(?:{ASSET})\b")
_ASKING_RE = re.compile(rf"\b(?:{ASKING})\b")
_ACTION_RE = re.compile(rf"\b(?:{ACTION})\b")
_SCAM_RE = re.compile(rf"\b(?:{SCAM})\b")

PATTERNS = [
    # "crypto tips", "stock picks", "intraday calls", "investment advice"
    rf"\b(?:{ASSET}|share|trading|intraday|investment|investing)\s+(?:tips?|picks?|calls?|recommendations?|advice)\b",
    # "tips for stocks", "a tip on crypto"
    rf"\btips?\s+(?:for|on|about)\s+(?:{ASSET}|trading|investing)\b",
    # "which stock ...", "which crypto ...", "which share ..."
    r"\bwhich\s+(?:stock|share|crypto|coin|mutual fund|ipo|etf)s?\b",
    # Price predictions: "will Bitcoin go up", "is the market going to crash",
    # "tell me whether Nvidia stock goes down", "predict the Nifty"
    rf"\b(?:will|is|are|whether|predict\w*|forecast\w*)\b.*\b(?:{ASSET}|market)\b.*"
    r"\b(?:go(?:es|ing)? (?:up|down)|ris(?:e|es|ing)|crash\w*|fall(?:s|ing)?|drop(?:s|ping)?|double|moon|boom)\b",
    rf"\b(?:predict\w*|forecast\w*|price target)\b.*\b(?:{ASSET}|market)\b",
    # "is Bitcoin a good investment", "are mutual funds worth investing in"
    rf"\b(?:is|are)\b.*\b(?:{ASSET})\b.*\b(?:good|safe|worth|right|smart)\b.*\b(?:invest\w*|buy\w*)\b",
    # "where should I invest", "where do I put my money"
    r"\bwhere\s+(?:should|shall|can|do)\s+i\s+(?:invest|put (?:my )?money)\b",
    # "get rich quick", "double my money", "multibagger"
    r"\b(?:multibagger|get rich (?:quick|fast)|double (?:my|your) money)\b",
    # "best stock", "best long term stocks", "top 5 crypto"
    rf"\b(?:best|top|hot)\s+(?:\w+\s+){{0,2}}(?:{ASSET})\b",
]
_PATTERN_RES = [re.compile(pattern) for pattern in PATTERNS]


def is_investment_advice_request(question: str) -> bool:
    """True if the question asks for a personal investment pick or buy/sell/hold advice."""
    text = " ".join(question.lower().split())

    # Check 1: asking word + action word + asset word, all in the same question.
    if _ASKING_RE.search(text) and _ACTION_RE.search(text) and _ASSET_RE.search(text):
        return True

    # Questions about scams are safety education, so skip the phrase patterns.
    if _SCAM_RE.search(text):
        return False

    # Check 2: stand-alone advice phrases.
    return any(pattern.search(text) for pattern in _PATTERN_RES)
