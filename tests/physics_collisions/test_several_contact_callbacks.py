"""Every function written for the same contact runs, in the order it was written."""

import pytest

import play

EVENTS = ["when_touching", "when_stopped_touching"]


def _run_frames(frames=60):
    """Run the game loop for *frames* frames, then stop it."""
    counted = [0]

    @play.repeat_forever
    def step():
        counted[0] += 1
        if counted[0] == frames:
            play.stop_program()

    play.start_program()


def _ball_and_paddle():
    """A ball that bounces off a paddle once."""
    ball = play.new_circle(x=0, radius=10)
    paddle = play.new_box(x=100, width=20, height=100)
    paddle.start_physics(can_move=False)
    ball.start_physics(x_speed=300, obeys_gravity=False)
    return ball, paddle


def _once_each(ran):
    """The names in *ran*, without the repeats of a contact that lasts several frames."""
    return list(dict.fromkeys(ran))


@pytest.mark.parametrize("restarted", [None, "ball", "paddle"])
@pytest.mark.parametrize("event", EVENTS)
def test_two_functions_for_the_same_two_sprites_both_run(event, restarted):
    ball, paddle = _ball_and_paddle()
    ran = []
    getattr(ball, event)(paddle)(lambda: ran.append("first"))
    getattr(ball, event)(paddle)(lambda: ran.append("second"))
    if restarted == "ball":
        ball.start_physics(x_speed=300, obeys_gravity=False)
    elif restarted == "paddle":
        paddle.start_physics(can_move=False)

    _run_frames()

    assert _once_each(ran) == ["first", "second"]
    assert ran.count("first") == ran.count("second")


@pytest.mark.parametrize("event", EVENTS)
def test_functions_written_on_either_sprite_both_run(event):
    ball, paddle = _ball_and_paddle()
    ran = []
    getattr(ball, event)(paddle)(lambda: ran.append("ball"))
    getattr(paddle, event)(ball)(lambda: ran.append("paddle"))

    _run_frames()

    assert _once_each(ran) == ["ball", "paddle"]
    assert ran.count("ball") == ran.count("paddle")


def test_two_functions_run_once_each_when_the_contact_ends():
    ball, paddle = _ball_and_paddle()
    ran = []
    ball.when_stopped_touching(paddle)(lambda: ran.append("first"))
    ball.when_stopped_touching(paddle)(lambda: ran.append("second"))

    _run_frames()

    assert ran == ["first", "second"]


def test_an_async_function_does_not_hold_up_the_next_one():
    ball, paddle = _ball_and_paddle()
    ran = []

    @ball.when_stopped_touching(paddle)
    async def slow():
        ran.append("slow starts")
        await play.timer(seconds=60)
        ran.append("slow ends")

    @ball.when_stopped_touching(paddle)
    def quick():
        ran.append("quick")

    _run_frames()

    assert ran == ["slow starts", "quick"]


@pytest.mark.parametrize("event", ["when_touching_wall", "when_stopped_touching_wall"])
def test_two_wall_functions_still_both_run_after_physics_restarts(event):
    ball = play.new_circle(x=300, radius=10)
    ran = []
    getattr(ball, event)(lambda: ran.append("first"))
    getattr(ball, event)(lambda: ran.append("second"))
    ball.start_physics(x_speed=600, obeys_gravity=False)

    _run_frames(40)

    assert ran == ["first", "second"]


def test_a_removed_sprite_runs_none_of_its_functions():
    ball, paddle = _ball_and_paddle()
    ran = []
    ball.when_touching(paddle)(lambda: ran.append("first"))
    ball.when_touching(paddle)(lambda: ran.append("second"))
    paddle.remove()

    _run_frames()

    assert not ran
