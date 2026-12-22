"""A second wall callback replaces the first one, and play says so."""

import warnings

import pytest

import play
from play.callback.collision_callbacks import WallSide

EVENTS = ["when_touching_wall", "when_stopped_touching_wall"]


def first():
    pass


def second():
    pass


@pytest.mark.parametrize("event", EVENTS)
def test_a_second_callback_for_the_same_walls_warns_once(event):
    ball = play.new_circle()
    getattr(ball, event)(first)

    with pytest.warns(UserWarning) as caught:
        getattr(ball, event)(second)

    assert len(caught) == 1
    message = str(caught[0].message)
    assert f"@sprite.{event}()" in message
    assert "top, bottom, left, right" in message


@pytest.mark.parametrize("with_parentheses", [True, False])
def test_the_warning_points_at_the_line_of_the_second_callback(with_parentheses):
    ball = play.new_circle()
    ball.when_touching_wall(first)

    with pytest.warns(UserWarning) as caught:
        if with_parentheses:
            ball.when_touching_wall()(second)
        else:
            ball.when_touching_wall(second)

    assert caught[0].filename == __file__


def test_the_warning_names_only_the_walls_that_are_replaced():
    ball = play.new_circle()
    ball.when_touching_wall(first)

    with pytest.warns(UserWarning, match=r"these walls: left\."):
        ball.when_touching_wall(second, wall=WallSide.LEFT)


def _different_walls(ball):
    ball.when_touching_wall(first, wall=WallSide.LEFT)
    ball.when_touching_wall(second, wall=WallSide.RIGHT)


def _different_events(ball):
    ball.when_touching_wall(first)
    ball.when_stopped_touching_wall(second)


def _different_sprites(ball):
    ball.when_touching_wall(first)
    play.new_circle().when_touching_wall(second)


def _the_same_function(ball):
    ball.when_touching_wall(first)
    ball.when_touching_wall(first)


def _key_and_click_callbacks_that_both_run(ball):
    play.when_key_pressed("a")(first)
    play.when_key_pressed("a")(second)
    ball.when_clicked(first)
    ball.when_clicked(second)


@pytest.mark.parametrize(
    "register",
    [
        _different_walls,
        _different_events,
        _different_sprites,
        _the_same_function,
        _key_and_click_callbacks_that_both_run,
    ],
)
def test_callbacks_that_do_not_replace_another_do_not_warn(register):
    ball = play.new_circle()

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        register(ball)


def test_restarting_physics_does_not_repeat_the_warning():
    ball = play.new_circle()
    ball.when_touching_wall(first)
    with pytest.warns(UserWarning):
        ball.when_touching_wall(second)

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        ball.start_physics()


@pytest.mark.parametrize("restart", [False, True])
def test_the_last_callback_runs_and_the_first_keeps_its_other_walls(restart):
    ball = play.new_circle(x=300, y=0, radius=10)
    ran = []
    ball.when_touching_wall(lambda wall: ran.append(("first", wall)))
    with pytest.warns(UserWarning):
        ball.when_touching_wall(
            lambda wall: ran.append(("second", wall)), wall=WallSide.LEFT
        )
    if restart:
        ball.start_physics()
    ball.start_physics(x_speed=600, obeys_gravity=False)
    frames = [0]

    @play.repeat_forever
    def step():
        frames[0] += 1
        if frames[0] == 120:
            play.stop_program()

    play.start_program()

    assert ran[:2] == [("first", WallSide.RIGHT), ("second", WallSide.LEFT)]
