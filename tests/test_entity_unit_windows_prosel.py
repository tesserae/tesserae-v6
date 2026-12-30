"""People and Places counts the letter-cut prose windows (id scale 'prosel', 2026-12-29)."""
from backend.entity_index import unit_windows


def test_letter_windows_are_counted_and_shadow_the_fine_ones():
    ids = ['pliny_the_younger.letters.part.4:prosel:0', 'pliny_the_younger.letters.part.4:prosel:1',
           'pliny_the_younger.letters.part.4:fine:0', 'pliny_the_younger.letters.part.4:coarse:0',
           'tacitus.annales.part.1:prosem:3', 'tacitus.annales.part.1:fine:3',
           'vergil.aeneid.part.1:fine:0', 'vergil.aeneid.part.1:coarse:0']
    unit = unit_windows(ids)
    assert unit == {'pliny_the_younger.letters.part.4:prosel:0', 'pliny_the_younger.letters.part.4:prosel:1',
                    'tacitus.annales.part.1:prosem:3', 'vergil.aeneid.part.1:fine:0'}
