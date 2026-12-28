"""App-owned proof for exact reviewed held basketball provenance transitions.

Private data supplies no validator or allowlist. The exact prior public screening,
prior public catalog and replacement must match reviewed hashes. Both old clocks
are required unchanged; no source hold or age evidence can be refreshed here.
"""
from copy import deepcopy
import hashlib
from scripts.snapshot_semantic_guards import canonical

PATH = 'data/ncaa-basketball-intelligence.json'
CATALOG = 'data/catalog-live.json'
BEFORE = 'fc93c9f0059c7fe4ca5ab3f354b48e996e9da6a35963ca20b918368be8dcb5b3'
AFTER = 'ca86740abcaa8b971ff85a241493071f57077bf146f541210292ebdcd0d935b6'
CATALOG_HASH = '77af391ebfc40d9c108a83a17a09346b9416c0b64de8d4d4c897e7f6519d77bc'
# Owner-approved 2026-11-16: only Crown/CBI catalog_source/catalog_version
# advance from 11.2.26 to 11.13.26. Entire documents remain hash-bound.
NOVEMBER_13_TRANSITION = (
    'ca86740abcaa8b971ff85a241493071f57077bf146f541210292ebdcd0d935b6',
    '7d5eed776f8320e42bc7be28e5988c11cc79debd1120b95c5f88b97afc6a1cb7',
    'ca441d155742ff8a4efe92dafd7fe86af79a15d216cc5e7cbbc987c268460a31',
)
# Reviewed December 1 labels; unchanged source/athlete evidence and screening clocks.
# Exclude only the independently polled catalog collection time from this exact pin.
DECEMBER_1_TRANSITION = ('7d5eed776f8320e42bc7be28e5988c11cc79debd1120b95c5f88b97afc6a1cb7', '67e16d1bc100fd914b365ac089eaaecdb373834245d440b0ee8e00b95bb1d07a', '20e97e2406737430d267f47c6a4bbdb211c078d6103eff7f1946212d0731a1ee')
CLOCKS = ('generated_at', 'screening_date')
PROVENANCE = ('catalog_source', 'catalog_version')


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def proven_candidate(previous, candidate, catalog):
    """Prove the exact replacement, never normalize consumer input."""
    if not all(isinstance(value, dict) for value in (previous, candidate, catalog)):
        return None
    exact = (digest(previous), digest(candidate), digest(catalog))
    december = (digest(previous), digest(candidate),
                digest({k: v for k, v in catalog.items() if k != 'generated_at'}))
    if (exact not in ((BEFORE, AFTER, CATALOG_HASH), NOVEMBER_13_TRANSITION)
            and december != DECEMBER_1_TRANSITION):
        return None
    if any(not isinstance(previous.get(key), str) or candidate.get(key) != previous[key] for key in CLOCKS):
        return None
    old_rules, new_rules = previous.get('catalog_special_rules'), candidate.get('catalog_special_rules')
    if not isinstance(old_rules, list) or not isinstance(new_rules, list) or len(old_rules) != len(new_rules):
        return None
    lines = [line for section in catalog.get('sections', [])
             if section.get('sport') == 'NCAA Basketball' for line in section.get('lines', [])]
    stripped = deepcopy(candidate)
    for old, new, restore in zip(old_rules, new_rules, stripped['catalog_special_rules']):
        if (new.get('catalog_line') not in lines
                or new.get('catalog_source') != catalog.get('source_label')
                or new.get('catalog_version') != catalog.get('menu_version')):
            return None
        for key in PROVENANCE:
            restore[key] = old[key]
    if canonical(stripped) != canonical(previous):
        return None
    return deepcopy(candidate)


def retention_baselines(previous, current):
    """Independently prove the transition against restored public history."""
    if PATH not in current:
        return previous
    proved = proven_candidate(previous.get(PATH), current[PATH], previous.get(CATALOG))
    if proved is None:
        return previous
    return {**previous, PATH: proved}
