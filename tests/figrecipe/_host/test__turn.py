"""Two people's figures do not share their settings."""

import threading
import time
from contextlib import suppress

import matplotlib as mpl
import pytest

import figrecipe as fr
from figrecipe._host import _turn
from figrecipe._host._turn import drawing, turn


def _recipe(folder, weight):
    from ruamel.yaml import YAML

    folder.mkdir()
    fig, ax = fr.subplots()
    ax.plot([0, 1], [0, 1], id="line")
    path = folder / "figure.yaml"
    fr.save(  # stx-allow: STX-FM019
        fig, path.with_suffix(".png"), validate=False, verbose=False
    )
    yaml = YAML()
    data = yaml.load(path.read_text())
    data["figure"].setdefault("rcparams", {})["axes.titleweight"] = weight
    with path.open("w") as stream:
        yaml.dump(data, stream)
    return path


def _in_threads(*jobs):
    threads = [threading.Thread(target=job) for job in jobs]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()


@pytest.fixture
def two_people(tmp_path):
    """Each opens their own figure ten times, at the same time."""
    seen = {"bold": set(), "light": set()}
    paths = {weight: _recipe(tmp_path / weight, weight) for weight in seen}
    before = mpl.rcParams["axes.titleweight"]

    def person(weight):
        for _ in range(10):
            fig, _ = fr.reproduce(paths[weight])
            seen[weight].add(fig.fig.axes[0].title.get_weight())

    _in_threads(*(lambda weight=weight: person(weight) for weight in seen))
    yield seen, before


def test_each_figure_has_its_own_settings(two_people):
    # Arrange
    seen, _ = two_people
    # Act
    own = {weight: found == {weight} for weight, found in seen.items()}
    # Assert
    assert all(own.values()), seen


def test_nothing_stays_behind(two_people):
    # Arrange
    _, before = two_people
    # Act
    now = mpl.rcParams["axes.titleweight"]
    # Assert
    assert now == before


def test_settings_return_after_an_error():
    # Arrange
    before = mpl.rcParams["lines.linewidth"]
    # Act
    with suppress(RuntimeError), drawing():
        mpl.rcParams["lines.linewidth"] = 99
        raise RuntimeError
    # Assert
    assert mpl.rcParams["lines.linewidth"] == before


def test_a_turn_can_be_taken_inside_a_turn():
    # Arrange
    reached = []
    # Act
    with turn(), drawing(), turn():
        reached.append(True)
    # Assert
    assert reached == [True]


def test_a_turn_is_free_after_an_error():
    # Arrange
    with suppress(RuntimeError), drawing():
        raise RuntimeError
    got = []

    def other_person():
        with turn():
            got.append(True)

    # Act
    _in_threads(other_person)
    # Assert
    assert got == [True]


def test_turns_come_in_the_order_of_arrival():
    # Arrange
    order, threads = [], []
    queue = _turn._Queue()
    queue.acquire()

    def person(number):
        queue.acquire()
        order.append(number)
        queue.release()

    for number in range(8):
        threads.append(threading.Thread(target=person, args=(number,)))
        threads[-1].start()
        while len(queue._waiting) <= number:
            time.sleep(0.001)
    # Act
    queue.release()
    for thread in threads:
        thread.join()
    # Assert
    assert order == list(range(8))


def test_a_wait_has_an_end():
    # Arrange
    queue, got = _turn._Queue(), []
    queue.acquire()
    # Act
    _in_threads(lambda: got.append(queue.acquire(0.05)))
    # Assert
    assert (got, len(queue._waiting)) == ([False], 0)


def test_the_editor_draws_in_turns_and_reads_without():
    # Arrange
    from figrecipe._django.api_policy import draws

    drawing_views = ("preview", "update_call", "api/switch", "load_recipe", "new_one")
    reading_views = ("ping", "api/files", "api/file-content/a.png", "call/line")
    # Act
    answers = [draws(name) for name in drawing_views + reading_views]
    # Assert
    assert answers == [True] * 5 + [False] * 4


# EOF
