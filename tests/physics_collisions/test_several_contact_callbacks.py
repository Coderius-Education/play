"""Every function written for the same contact runs, in the order it was written."""

from functools import partial

import pytest

import play

NAMES = ["first", "second", "third"]
SPRITE_EVENTS = ["when_touching", "when_stopped_touching"]
WALL_EVENTS = ["when_touching_wall", "when_stopped_touching_wall"]


def _run_frames(frames=60):
    """Run the game loop for *frames* frames, then stop it."""
    counted = [0]

    @play.repeat_forever
    def step():
        counted[0] += 1
        if counted[0] == frames:
            play.stop_program()

    play.start_program()


def _start_moving(ball):
    ball.start_physics(x_speed=300, obeys_gravity=False)


def _stand_still(paddle):
    paddle.start_physics(can_move=False)


def _ball_and_paddle():
    """A ball that bounces off a paddle once."""
    ball = play.new_circle(x=0, radius=10)
    paddle = play.new_box(x=100, width=20, height=100)
    _stand_still(paddle)
    _start_moving(ball)
    return ball, paddle


def _write_three(register):
    """Register three functions with *register*; return the list they put their names in."""
    ran = []
    for name in NAMES:
        register(partial(ran.append, name))
    return ran


def _assert_all_ran_in_turn(ran, names):
    assert ran
    assert ran == names * (len(ran) // len(names))


@pytest.mark.parametrize(
    "restart",
    [
        lambda ball, paddle: None,
        lambda ball, paddle: _start_moving(ball),
        lambda ball, paddle: _stand_still(paddle),
    ],
    ids=["no restart", "ball restarts", "paddle restarts"],
)
@pytest.mark.parametrize("event", SPRITE_EVENTS)
def test_three_functions_for_the_same_two_sprites_all_run_in_order(event, restart):
    ball, paddle = _ball_and_paddle()
    ran = _write_three(getattr(ball, event)(paddle))
    restart(ball, paddle)

    _run_frames()

    _assert_all_ran_in_turn(ran, NAMES)


@pytest.mark.parametrize("event", WALL_EVENTS)
@pytest.mark.parametrize("restarts", [0, 1])
def test_three_functions_for_the_same_wall_each_run_once_per_contact(event, restarts):
    ball = play.new_circle(x=300, radius=10)
    _start_moving(ball)
    ran = _write_three(getattr(ball, event))
    for _ in range(restarts):
        _start_moving(ball)

    _run_frames()

    assert ran == NAMES


@pytest.mark.parametrize("event", SPRITE_EVENTS)
def test_functions_written_on_either_sprite_both_run_in_order(event):
    ball, paddle = _ball_and_paddle()
    ran = []
    getattr(paddle, event)(ball)(lambda: ran.append("paddle"))
    getattr(ball, event)(paddle)(lambda: ran.append("ball"))

    _run_frames()

    _assert_all_ran_in_turn(ran, ["paddle", "ball"])


@pytest.mark.parametrize("restarted", ["ball", "paddle"])
def test_functions_written_on_either_sprite_both_run_after_a_restart(restarted):
    ball, paddle = _ball_and_paddle()
    ran = []
    paddle.when_stopped_touching(ball)(lambda: ran.append("paddle"))
    ball.when_stopped_touching(paddle)(lambda: ran.append("ball"))
    if restarted == "ball":
        _start_moving(ball)
    else:
        _stand_still(paddle)

    _run_frames()

    assert sorted(ran) == ["ball", "paddle"]


def test_functions_for_the_start_and_the_end_of_a_contact_stay_apart():
    ball, paddle = _ball_and_paddle()
    ran = []
    ball.when_stopped_touching(paddle)(lambda: ran.append("end"))
    ball.when_touching(paddle)(lambda: ran.append("start"))

    _run_frames()

    assert ran[0] == "start"
    assert ran.count("end") == 1
    assert ran[-1] == "end"


def test_a_function_for_two_sprites_does_not_take_over_those_of_one():
    ball, paddle = _ball_and_paddle()
    far_away = play.new_box(x=-300, y=200, width=20, height=20)
    ran = []
    ball.when_stopped_touching(paddle)(lambda: ran.append("paddle"))
    ball.when_stopped_touching(far_away)(lambda: ran.append("far away"))
    ball.when_stopped_touching(paddle, far_away)(lambda: ran.append("either"))

    _run_frames()

    assert ran == ["paddle", "either"]


@pytest.mark.parametrize("removed", ["ball", "paddle"])
def test_the_next_function_still_runs_when_the_first_removes_a_sprite(removed):
    ball, paddle = _ball_and_paddle()
    score = []
    ball.when_touching(paddle)({"ball": ball, "paddle": paddle}[removed].remove)
    ball.when_touching(paddle)(lambda: score.append(1))

    _run_frames()

    assert score == [1]


def test_async_functions_for_the_same_contact_all_start_without_waiting():
    ball, paddle = _ball_and_paddle()
    ran = []

    def write(name):
        @ball.when_stopped_touching(paddle)
        async def slow():
            ran.append(name)
            await play.timer(seconds=60)
            ran.append(f"{name} ends")

    for name in NAMES:
        write(name)
    ball.when_stopped_touching(paddle)(lambda: ran.append("not async"))

    _run_frames()

    assert ran == [*NAMES, "not async"]


def test_a_function_written_during_a_contact_waits_for_the_next_contact():
    ball = play.new_circle(x=0, radius=10)
    ball.start_physics(x_speed=1200, obeys_gravity=False)
    ran = []

    @ball.when_touching_wall
    def first():
        ran.append("first")
        if len(ran) == 1:
            ball.when_touching_wall(lambda: ran.append("later"))

    _run_frames(80)

    assert ran[:3] == ["first", "first", "later"]


def test_a_removed_sprite_runs_none_of_its_functions():
    ball, paddle = _ball_and_paddle()
    ran = _write_three(ball.when_touching(paddle))
    paddle.remove()

    _run_frames()

    assert not ran
