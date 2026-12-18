"""Run from backend: python -m app.check_investigation --live."""
import argparse
import logging
import os
import time

from app import config  # noqa: F401
from app.ai import interface
from app.ai.providers import AIConfigurationError, AIInvalidResponse, AIProviderError
from app.ai.schemas import ExtractedConceptItem, PassageInput
from app.services.lecture_pipeline import explain_sources

TEXT = (
    "Kruskal's algorithm sorts edges by nondecreasing weight. "
    "It adds an edge only when its endpoints are in different components, "
    "then merges the components. If the endpoints are already connected, adding "
    "the edge would create a cycle. The algorithm stops when the spanning tree "
    "contains n - 1 edges. For a connected graph with four vertices, a spanning "
    "tree contains three edges. The algorithm is justified by the cut property theorem."
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--live', action='store_true', help='Use synthetic lecture text to test the configured AI provider')
    args = parser.parse_args()
    if not args.live:
        print('Use --live to make real provider requests. No user lecture or database is used.')
        return 0
    if os.getenv('AI_MODE', '').strip().lower() != 'live':
        print('AI_MODE must be live in the backend environment.')
        return 1
    logging.basicConfig(level=logging.WARNING, format='%(levelname)s %(name)s: %(message)s')
    passage = PassageInput(passage_id='synthetic-kruskal', page_number=1, text_content=TEXT)
    concept = ExtractedConceptItem(title='Kruskal’s algorithm', summary='Minimum spanning trees.',
        source_passage_ids=[passage.passage_id], page_numbers=[1])
    for name, call in (
        ('investigation', lambda: interface.generate_investigation_round(concept, [passage])),
        ('explanation', lambda: explain_sources(concept.title, [passage])),
    ):
        start = time.monotonic()
        try:
            call()
        except AIConfigurationError:
            print(f'FAIL {name}: provider configuration. Check backend settings.')
            return 1
        except AIProviderError as exc:
            print(f'FAIL {name}: {exc.public_reason}. HTTP status: {exc.status or "transport"}')
            return 1
        except AIInvalidResponse:
            print(f'FAIL {name}: validation exhausted. Inspect the operation-specific warning above.')
            return 1
        print(f'PASS {name} ({time.monotonic()-start:.1f}s)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
