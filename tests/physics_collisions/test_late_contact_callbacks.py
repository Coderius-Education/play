"""A function written while the sprite is already touching something takes part right away."""

import pytest

import play
from play.callback.collision_callbacks import collision_registry

WRITTEN_AT = 100
LAST_FRAME = 200


def _box_on_a_floor():
    """A box that lies still on a floor, and the decorator for touching that floor."""
    box = play.new_box(x=0, y=-79, width=20, height=20)
    floor = play.new_box(x=0, y=-100, width=400, height=20)
    floor.start_physics(can_move=False)
    box.start_physics(bounciness=0)
    return box, floor, box.when_touching(floor)


def _box_on_the_bottom_wall():
    """A box that lies still on the bottom of the screen, and the decorator for walls."""
    box = play.new_box(x=0, y=play.screen.bottom + 11, width=20, height=20)
    box.start_physics(bounciness=0)
    return box, None, box.when_touching_wall


ON = {"sprite": _box_on_a_floor, "wall": _box_on_the_bottom_wall}


def _play(at_frame):
    """Run the game; *at_frame* maps a frame number to a function to call in it."""
    frame = [0]

    @play.repeat_forever
    def step():
        frame[0] += 1
        if frame[0] in at_frame:
            at_frame[frame[0]]()
        if frame[0] == LAST_FRAME:
            play.stop_program()

    play.start_program()


@pytest.mark.parametrize("on", ON)
def test_a_second_function_joins_a_contact_that_is_going_on(on):
    _, _, when_touching = ON[on]()
    ran = []
    when_touching(lambda: ran.append("early"))
    before = []

    def write():
        before.extend(ran)
        ran.clear()
        when_touching(lambda: ran.append("late"))

    _play({WRITTEN_AT: write})

    assert len(before) > WRITTEN_AT / 2
    assert len(ran) >= 2 * (LAST_FRAME - WRITTEN_AT)
    assert ran == ["early", "late"] * (len(ran) // 2)
    assert len(ran) <= 2 * (LAST_FRAME - WRITTEN_AT + 1)


@pytest.mark.parametrize("on", ON)
def test_a_first_function_joins_a_contact_that_is_going_on(on):
    _, _, when_touching = ON[on]()
    ran = []

    _play({WRITTEN_AT: lambda: when_touching(lambda: ran.append("late"))})

    assert LAST_FRAME - WRITTEN_AT <= len(ran) <= LAST_FRAME - WRITTEN_AT + 1


def test_a_function_written_on_the_other_sprite_joins_too():
    box, floor, _ = _box_on_a_floor()
    ran = []

    _play({WRITTEN_AT: lambda: floor.when_touching(box)(lambda: ran.append("late"))})

    assert LAST_FRAME - WRITTEN_AT <= len(ran) <= LAST_FRAME - WRITTEN_AT + 1


@pytest.mark.parametrize("on", ON)
@pytest.mark.parametrize("leave", ["move", "hide", "remove"])
def test_a_function_that_joined_stops_when_the_contact_ends(on, leave):
    box, _, when_touching = ON[on]()
    ran = []
    at_the_end = []

    def end_contact():
        if leave == "move":
            box.physics.obeys_gravity = False
            box.y = 100
        else:
            getattr(box, leave)()

    _play(
        {
            WRITTEN_AT: lambda: when_touching(lambda: ran.append("late")),
            150: end_contact,
            155: lambda: at_the_end.extend(ran),
        }
    )

    assert at_the_end
    assert ran == at_the_end


@pytest.mark.parametrize("on", ON)
@pytest.mark.parametrize("with_touching", [True, False])
def test_a_late_stopped_touching_function_runs_once_at_the_end(on, with_touching):
    box, floor, when_touching = ON[on]()
    touching = []
    ran = []

    def write():
        if with_touching:
            when_touching(lambda: touching.append(1))
        if floor is None:
            box.when_stopped_touching_wall(lambda: ran.append("stopped"))
        else:
            box.when_stopped_touching(floor)(lambda: ran.append("stopped"))

    def leave():
        assert not ran
        box.physics.obeys_gravity = False
        box.y = 100

    in_the_end = []
    _play(
        {
            WRITTEN_AT: write,
            150: leave,
            155: lambda: in_the_end.append(len(touching)),
        }
    )

    assert ran == ["stopped"]
    assert in_the_end == [len(touching)]


@pytest.mark.parametrize("end", ["move", "hide", "restart"])
def test_a_function_written_after_a_contact_ended_does_not_run(end):
    box, _, when_touching = _box_on_a_floor()
    ran = []

    def leave():
        box.y = 100
        if end == "hide":
            box.hide()
        if end == "restart":
            box.start_physics(obeys_gravity=False)
        box.physics.obeys_gravity = False

    _play({50: leave, WRITTEN_AT: lambda: when_touching(lambda: ran.append("late"))})

    assert not ran


def test_functions_run_once_per_frame_when_one_is_written_by_a_contact_function():
    _, _, when_touching = _box_on_a_floor()
    frame = [0]
    first_ran, later_ran = [], []
    play.repeat_forever(lambda: frame.__setitem__(0, frame[0] + 1))

    @when_touching
    def first():
        if not first_ran:
            when_touching(lambda: later_ran.append(frame[0]))
        first_ran.append(frame[0])

    _play({})

    assert first_ran == list(range(first_ran[0], LAST_FRAME))
    assert later_ran == first_ran[1:]


@pytest.mark.parametrize("on", ON)
@pytest.mark.parametrize("end", ["hide", "remove", "restart", "reset"])
def test_no_contact_is_remembered_once_the_sprite_has_left(on, end):
    box, _, _ = ON[on]()
    _play({})
    assert collision_registry._contacts

    if end == "restart":
        box.start_physics()
    elif end == "reset":
        play.reset_program()
    else:
        getattr(box, end)()

    assert not collision_registry._contacts
