"""
src/text_utils.py
=================
Shared text processing and normalization utilities for Arabic and English medical queries.
Extracted from extract_symptoms.py and urgency_engine.py to eliminate code duplication
while preserving exact character-level behavioral equivalence.
"""

import re


def normalize_arabic_text(text: str) -> str:
    """
    Cleans and normalizes Arabic and English input strings:
      - Inserts space around Arabic 'و' prefix
      - Normalizes alef variants (إ, أ, آ) -> ا
      - Normalizes teh marbuta (ة) -> ه
      - Normalizes alif maqsura (ى) -> ي
      - Strips Arabic tashkeel / diacritics
      - Replaces punctuation with spaces
      - Collapses whitespace
    """
    if not text:
        return ""
    t = str(text).lower().strip()
    t = re.sub(r"(?:^|\s)و(?=[\u0621-\u064A])", " و ", t)
    t = re.sub(r"[إأآا]", "ا", t)
    t = re.sub(r"ة", "ه", t)
    t = re.sub(r"[يى]", "ي", t)
    t = re.sub(r"[\u064B-\u065F\u0670]", "", t)  # strip tashkeel
    t = re.sub(r"[^\w\s]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def preprocess_compound_negation(text: str) -> str:
    """
    Handles compound negations in Arabic and English:
    e.g. 'مفيش سخونية ولا كحة' -> ' مفيش سخونية مفيش كحة '
         'no fever or cough'    -> ' no fever no cough '
         'without pain or bleed' -> ' without pain without bleed '
    """
    if not text:
        return ""
    t = re.sub(r"(?:مفيش|مافيش|معنديش|مش عندي|بدون|لا يوجد|مش بيعاني من|مش بيعاني)(.+?)\s+(?:ولا|و\s+لا)\s+", r" مفيش \1 مفيش ", text)
    t = re.sub(r"\bno\b(.+?)\s+or\s+", r" no \1 no ", t)
    t = re.sub(r"\bwithout\b(.+?)\s+or\s+", r" without \1 without ", t)
    return t
