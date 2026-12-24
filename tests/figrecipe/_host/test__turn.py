"""Two people's figures do not share their settings."""

import ast
import contextlib
import os
import subprocess
import sys
import threading
import time
from contextlib import nullcontext, suppress
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import pytest

import figrecipe as fr
from figrecipe._host import _turn
from figrecipe._host._hosting import HostRefusal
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


@pytest.fixture
def short_turns():
    """A host whose turns may work for a quarter of a second."""
    names = {"FIGRECIPE_HOSTED": "1", "FIGRECIPE_MAX_DRAW_SECONDS": "0.25"}
    before = {name: os.environ.get(name) for name in names}
    os.environ.update(names)
    try:
        yield
    finally:
        for name, value in before.items():
            os.environ.pop(name)
            os.environ.update({} if value is None else {name: value})


def _draw_for_ever():
    """Work that goes on after every error, as a long list of calls does."""
    with drawing():
        plt.figure()
        mpl.rcParams["lines.linewidth"] = 99
        while True:
            with suppress(Exception):
                sum(range(1000))


def _busy(seconds, inside=nullcontext):
    """Work of that many seconds. A loop belongs in a function: see ``turn``."""
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        with inside():
            pass


def _draw_a_little():
    with drawing():
        pass


def _told(work):
    try:
        work()
    except HostRefusal as refusal:
        return str(refusal)
    return "finished"


def test_a_figure_that_takes_too_long_is_stopped_with_a_message(short_turns):
    # Arrange
    work = _draw_for_ever
    # Act
    told = _told(work)
    # Assert
    assert "longer than 0.25 seconds" in told


def test_a_stopped_figure_leaves_nothing_behind(short_turns):
    # Arrange
    before = (mpl.rcParams["lines.linewidth"], plt.get_fignums())
    # Act
    _told(_draw_for_ever)
    # Assert
    assert (mpl.rcParams["lines.linewidth"], plt.get_fignums()) == before


def test_the_next_person_draws_after_a_stopped_figure(short_turns):
    # Arrange
    got = []
    first = threading.Thread(target=_told, args=(_draw_for_ever,))
    first.start()
    while _turn.LOCK._owner is None:
        time.sleep(0.001)
    # Act
    _in_threads(lambda: got.append(_told(_draw_a_little)))
    first.join()
    # Assert
    assert got == ["finished"]


def test_a_figure_that_ends_at_the_limit_never_blocks_the_turn(short_turns):
    # Arrange
    answers = set()

    def person(seconds):
        def work():
            with drawing():
                _busy(seconds)

        answers.add(_told(work)[:6])
        for _ in range(1000):  # a late stop would arrive here
            time.perf_counter()

    # Act
    for step in range(60):
        _in_threads(lambda step=step: person(0.2485 + step * 0.0001))
    # Assert
    assert (_turn.LOCK._owner, answers <= {"finish", "This f"}) == (None, True)


#: Blocks that were left hard; an error report keeps them alive just like this.
_KEPT = []


def _left_hard(block):
    """Work that is over while the stop is on its way, so ``__exit__`` never runs."""

    def work():
        _KEPT.append(block())
        _KEPT[-1].__enter__()
        fr.subplots()
        mpl.rcParams["lines.linewidth"] = 77.0

    return work


@pytest.mark.parametrize("block", [turn, drawing])
def test_a_turn_that_was_left_hard_is_free_again(short_turns, block):
    # Arrange
    _in_threads(_left_hard(block))
    # Act
    told = _told(_draw_a_little)
    # Assert
    assert told == "finished"


@pytest.mark.parametrize("block", [turn, drawing])
def test_a_turn_that_was_left_hard_leaves_nothing_behind(short_turns, block):
    # Arrange
    before = (mpl.rcParams["lines.linewidth"], plt.get_fignums())
    _in_threads(_left_hard(block))
    # Act
    _told(_draw_a_little)
    # Assert
    assert (mpl.rcParams["lines.linewidth"], plt.get_fignums()) == before


def test_a_turn_inside_a_helper_is_not_taken_for_left(short_turns):
    # Arrange
    @contextlib.contextmanager
    def helper():
        with drawing():
            yield

    def work():
        with helper():
            _busy(1.0)

    # Act
    told = _told(work)
    # Assert
    assert "longer than 0.25 seconds" in told


def _runs_in(filename):
    """Whether a thread whose present line is in ``filename`` may be stopped."""
    names = {"on": True}
    code = compile("def spin():\n    while on:\n        pass\n", filename, "exec")
    exec(code, names)  # noqa: S102 - the line above
    thread = threading.Thread(target=names["spin"])
    thread.start()
    while sys._current_frames()[thread.ident].f_code.co_filename != filename:
        time.sleep(0.001)
    spared = _turn._must_not_stop(thread.ident)
    names["on"] = False
    thread.join()
    return not spared


@pytest.mark.parametrize(
    "filename, may",
    [("drawing.py", True), (contextlib.__file__, False), (threading.__file__, False)],
)
def test_a_block_that_is_being_left_is_not_stopped(filename, may):
    """A stop on the first line of ``__exit__`` would leave the turn taken."""
    # Arrange
    # Act
    stopped = _runs_in(filename)
    # Assert
    assert stopped is may


def test_a_researchers_own_figure_has_no_working_limit():
    # Arrange
    before = os.environ.get("FIGRECIPE_MAX_DRAW_SECONDS")
    os.environ["FIGRECIPE_MAX_DRAW_SECONDS"] = "0.05"

    def work():
        with drawing():
            time.sleep(0.2)

    # Act
    told = _told(work)
    os.environ.pop("FIGRECIPE_MAX_DRAW_SECONDS")
    os.environ.update({} if before is None else {"FIGRECIPE_MAX_DRAW_SECONDS": before})
    # Assert
    assert told == "finished"


def test_the_turn_is_free_after_many_stops_inside_nested_turns(short_turns):
    """Nothing but nested turns inside, so that a stop often meets one."""

    # Arrange
    def nested():
        with turn():
            _busy(5, turn)

    answers = []
    # Act
    for number in range(150):
        os.environ["FIGRECIPE_MAX_DRAW_SECONDS"] = str(0.001 + number * 5e-5)
        _in_threads(lambda: answers.append(_told(nested)[:6]))
        _in_threads(lambda: answers.append(_turn.LOCK.acquire(5)))
        _turn.LOCK.release()
    # Assert
    assert answers == ["This f", True] * 150


def _loops_in_a_turn(tree):
    """Lines of loops written in the block of a turn, not in a function it calls."""
    turns = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.With)
        and any(
            ast.unparse(item.context_expr).endswith(("turn()", "drawing()"))
            for item in node.items
        )
    ]
    return [
        loop.lineno
        for block in turns
        for loop in ast.walk(block)
        if isinstance(loop, (ast.For, ast.While))
    ]


def test_no_turn_of_the_package_has_a_loop_in_its_block():
    """Python 3.12 and later can miss a stop there: see ``turn``."""
    # Arrange
    root = Path(fr.__file__).parent
    # Act
    found = {
        str(path.relative_to(root)): lines
        for path in root.rglob("*.py")
        if (lines := _loops_in_a_turn(ast.parse(path.read_text(encoding="utf-8"))))
    }
    # Assert
    assert found == {}


def test_a_figure_is_stopped_while_a_debugger_watches():
    """In a process of its own: Python 3.11 never came back from this."""
    # Arrange
    code = """
import sys
from figrecipe._host._turn import HostTookTooLong, drawing

def work():
    while True:
        sum(range(1000))

def watch(frame, event, arg):
    return watch

sys.settrace(watch)
try:
    with drawing():
        work()
except HostTookTooLong:
    print("told")
"""
    names = {"FIGRECIPE_HOSTED": "1", "FIGRECIPE_MAX_DRAW_SECONDS": "0.25"}
    # Act
    done = subprocess.run(
        [sys.executable, "-c", code],
        env={**os.environ, **names},
        capture_output=True,
        text=True,
        timeout=120,
    )
    # Assert
    assert done.stdout.strip() == "told", done.stderr


def test_a_stop_that_a_garbage_collection_swallows_is_sent_again():
    """In a process of its own: Python 3.12 waited for the lost one for ever."""
    # Arrange
    code = """
import gc, threading
from figrecipe._host._turn import _receive_stop

gc.set_threshold(20)
for number in range(20000):
    thread = threading.Thread()
    thread.itself = thread  # only a collection removes it from threading's WeakSet
    kept = [[] for _ in range(number % 20)]
    _receive_stop(60)
print("all came back")
"""
    # Act
    done = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, timeout=50
    )
    # Assert
    assert done.stdout.strip() == "all came back", done.stderr


def test_waiting_for_a_stop_has_an_end_and_says_so(caplog):
    # Arrange
    no_time = 0
    # Act
    with caplog.at_level("CRITICAL", logger=_turn.__name__):
        _turn._receive_stop(no_time)
    # Assert
    assert "did not arrive within 0 seconds" in caplog.text


def test_a_stop_that_became_another_error_is_told_as_a_stop(short_turns):
    # Arrange
    def work():
        with drawing():
            try:
                while True:
                    sum(range(1000))
            finally:
                raise OSError("closed twice")

    # Act
    told = _told(work)
    # Assert
    assert "longer than 0.25 seconds" in told


# EOF
