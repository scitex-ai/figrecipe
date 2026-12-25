#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Which letter each composed panel gets, as a number: 0 is A, 1 is B, ...

The names in a tiled layout decide when they are letters (or numbers from 1).
Otherwise the panels are counted as one reads the page: rows from the top, and
each row from the left.
"""

from typing import List, Optional, Sequence, Tuple

__all__ = ["number_panels", "numbers_from_names", "reading_order"]

Place = Tuple[float, float, float, float]  # x, y of the top left corner, w, h


def numbers_from_names(names: Sequence[Optional[str]]) -> Optional[List[int]]:
    """The numbers that the names stand for, or None when they are other words."""
    if not names or not all(isinstance(name, str) for name in names):
        return None
    if all(len(n) == 1 and n.isascii() and n.isalpha() for n in names):
        numbers = [ord(n.upper()) - ord("A") for n in names]
    elif all(n.isascii() and n.isdigit() and 1 <= int(n) <= 26 for n in names):
        numbers = [int(n) - 1 for n in names]
    else:
        return None
    return numbers if len(set(numbers)) == len(numbers) else None


def reading_order(places: Sequence[Place]) -> List[int]:
    """The indices of the panels, row by row from the top, each from the left.

    A panel belongs to the row of the highest panel left when its top is less
    than half a panel lower, so panels need not start at exactly one height.
    """
    left = sorted(range(len(places)), key=lambda i: (places[i][1], places[i][0]))
    order: List[int] = []
    while left:
        _, top, _, height = places[left[0]]
        row = [
            i for i in left if places[i][1] - top < 0.5 * min(height, places[i][3])
        ] or left[:1]
        order += sorted(row, key=lambda i: (places[i][0], places[i][1]))
        left = [i for i in left if i not in row]
    return order


def number_panels(
    names: Sequence[Optional[str]], places: Sequence[Place]
) -> List[int]:
    """The number of each panel, in the order in which the panels are given."""
    numbers = numbers_from_names(names)
    if numbers is None:
        numbers = [0] * len(places)
        for number, i in enumerate(reading_order(places)):
            numbers[i] = number
    return numbers


# EOF
