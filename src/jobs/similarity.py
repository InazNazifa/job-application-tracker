"""Rough text overlap between a resume and a job text (AC16): TF-IDF cosine similarity.

It only says whether two texts use the same words. It is not a hiring score.
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def text_overlap(text_a: str, text_b: str) -> float:
    """Return the cosine similarity of the two texts' TF-IDF vectors, from 0 to 1."""
    # Fitted on just these two texts, so a word in both counts less than a word in one.
    # Common English words ("the", "and") are left out so they do not inflate the overlap.
    vectorizer = TfidfVectorizer(stop_words="english")
    try:
        vectors = vectorizer.fit_transform([text_a, text_b])
    except ValueError:
        # Neither text has a single word left after removing common words.
        return 0.0
    similarity = float(cosine_similarity(vectors[0], vectors[1])[0, 0])
    # Rounding can give 1.0000000002 for identical texts; keep it inside 0-1.
    return min(max(similarity, 0.0), 1.0)
