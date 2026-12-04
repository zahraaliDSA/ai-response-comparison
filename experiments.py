"""Prompt library, experiment construction and offline replay."""
from datetime import datetime, timezone
from pathlib import Path
import json
import random
import uuid

PRESETS = {
    'Coding': 'Write a Python function that takes a list of integers and returns the second-largest distinct value. Handle edge cases and include three tests.',
    'Mathematics': 'A fair coin is tossed four times. Given that at least one toss is heads, what is the probability of exactly two heads? Explain your reasoning.',
    'Scientific reasoning': 'Two stars have the same apparent brightness, but one is twice as far away. How do their luminosities compare? State your assumptions.',
    'Writing': 'Write a short opening paragraph for a story set in an observatory during a power outage. Avoid explaining the mystery directly.',
    'Everyday questions': 'I have 30 minutes, rice, eggs and frozen vegetables. Suggest a simple dinner and a practical cooking order.',
}
CATEGORIES = ['Coding', 'Mathematics', 'Scientific reasoning', 'Writing', 'Everyday questions', 'Custom']
DIMENSIONS = ['Clarity', 'Relevance', 'Perceived accuracy']
DEMO_FILE = Path(__file__).parent / 'data' / 'demo.json'


def demos():
    return json.loads(DEMO_FILE.read_text(encoding='utf-8'))


def new_experiment(prompt, category, responses, blind, mode, source=None, settings=None):
    ordered = list(responses)
    # Shuffle once, before storing the comparison in session state.
    if blind:
        random.SystemRandom().shuffle(ordered)
    return {'id': str(uuid.uuid4()), 'created_at': datetime.now(timezone.utc).isoformat(),
            'prompt': prompt, 'category': category, 'responses': ordered, 'blind': blind,
            'mode': mode, 'source': source, 'settings': settings, 'preference': None, 'ratings': None}


def evaluate(record, preference, ratings):
    if preference not in ('A', 'B', 'Tie', 'Neither'):
        raise ValueError('Choose a preference first.')
    if set(ratings) != {'A', 'B'} or any(set(scores) != set(DIMENSIONS) for scores in ratings.values()):
        raise ValueError('Rate both answers.')
    if any(v is not None and v not in range(1, 6) for scores in ratings.values() for v in scores.values()):
        raise ValueError('Ratings must be 1–5 or unassessed.')
    return {**record, 'preference': preference, 'ratings': ratings}


def position_counts(records):
    # Only randomized comparisons can tell us anything about answer position.
    counts = dict.fromkeys(('A', 'B', 'Tie', 'Neither'), 0)
    for record in records:
        choice = record.get('preference')
        if record.get('blind') and choice in counts:
            counts[choice] += 1
    return counts
