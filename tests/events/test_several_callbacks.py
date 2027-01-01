"""Every function written for the same event runs, in the order it was written."""

import pygame
import pytest

import play
from play.io.controllers import controllers
from tests.events.frames import (
    axis_moved,
    button_down,
    button_up,
    key_down,
    key_up,
    mouse_down,
    mouse_move,
    mouse_up,
    play_frames,
)

NAMES = ["first", "second", "third"]

KEY = [[key_down(pygame.K_a)], [key_up(pygame.K_a)]]
BUTTON = [[button_down(1)], [button_up(1)]]
AXIS = [[axis_moved(1, 0.5)]]
RESIZE = [[pygame.event.Event(pygame.VIDEORESIZE, {"w": 900, "h": 700})]]
CLICK = [[mouse_down()], [mouse_up()]]
HOVER = [[mouse_move(300, 200)], [mouse_move()], [mouse_move(300, 200)]]

# The decorator, how many arguments its function takes, and what happens in the game.
EVENTS = {
    "when_program_starts": (lambda: play.when_program_starts, 0, []),
    "repeat_forever": (lambda: play.repeat_forever, 0, []),
    "when_key_pressed": (lambda: play.when_key_pressed("a"), 0, KEY),
    "when_key_released": (lambda: play.when_key_released("a"), 0, KEY),
    "while_key_pressed": (lambda: play.while_key_pressed("a"), 0, KEY),
    "when_any_key_pressed": (lambda: play.when_any_key_pressed, 1, KEY),
    "when_any_key_released": (lambda: play.when_any_key_released, 1, KEY),
    "while_any_key_pressed": (lambda: play.while_any_key_pressed, 1, KEY),
    "when_mouse_clicked": (lambda: play.when_mouse_clicked, 0, CLICK),
    "when_mouse_clicked left": (lambda: play.when_mouse_clicked("left"), 0, CLICK),
    "when_click_released": (lambda: play.when_click_released, 0, CLICK),
    "while_mouse_pressed": (lambda: play.while_mouse_pressed, 0, CLICK),
    "sprite clicked": (lambda: play.new_box().when_clicked, 0, CLICK),
    "sprite released": (lambda: play.new_box().when_click_released, 0, CLICK),
    "checkbox changed": (lambda: play.new_checkbox().when_changed, 1, CLICK),
    "button hover": (lambda: play.new_button().when_hover, 0, HOVER),
    "button unhover": (lambda: play.new_button().when_unhover, 0, HOVER),
    "controller pressed": (lambda: controllers.when_button_pressed(0, 1), 1, BUTTON),
    "controller released": (lambda: controllers.when_button_released(0, 1), 1, BUTTON),
    "controller held": (lambda: controllers.while_button_pressed(0, 1), 1, BUTTON),
    "controller axis": (lambda: controllers.when_axis_moved(0, 1), 2, AXIS),
    "window resized": (lambda: play.screen.when_resized, 0, RESIZE),
}


@pytest.mark.parametrize("event", EVENTS)
def test_three_functions_for_the_same_event_all_run_in_order(event):
    decorator, arguments, frames = EVENTS[event]
    ran = []
    write = [
        lambda name: lambda: ran.append(name),
        lambda name: lambda one: ran.append(name),
        lambda name: lambda one, two: ran.append(name),
    ][arguments]
    register = decorator()
    for name in NAMES:
        register(write(name))

    play_frames(*frames)

    assert ran
    assert ran == NAMES * (len(ran) // 3)
