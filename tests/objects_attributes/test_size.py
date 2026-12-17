"""What changing a sprite's size does to its measurements."""

import pytest

import play

SPRITES = {
    "box": lambda: play.new_box(width=100, height=200),
    "circle": lambda: play.new_circle(radius=50),
    "text": lambda: play.new_text("hello", font_size=50),
    "image": lambda: play.new_image("tests/objects_attributes/yellow.jpg"),
}


@pytest.mark.parametrize("kind", SPRITES)
def test_the_edges_follow_a_new_size_straight_away(kind):
    sprite = SPRITES[kind]()
    right, top = sprite.right, sprite.top

    sprite.size = 50

    assert sprite.right == pytest.approx(right / 2, abs=1)
    assert sprite.left == pytest.approx(-right / 2, abs=1)
    assert sprite.top == pytest.approx(top / 2, abs=1)
    assert sprite.bottom == pytest.approx(-top / 2, abs=1)


@pytest.mark.parametrize("kind", ["circle", "text", "image"])
def test_the_width_and_height_follow_a_new_size_straight_away(kind):
    sprite = SPRITES[kind]()
    width, height = sprite.width, sprite.height

    sprite.size = 50

    assert sprite.width == pytest.approx(width / 2, abs=1)
    assert sprite.height == pytest.approx(height / 2, abs=1)


def test_a_box_keeps_the_width_and_height_it_was_given_at_a_new_size():
    box = play.new_box(width=100, height=200)

    box.size = 50

    assert (box.width, box.height) == (100, 200)
    assert (box.right, box.top) == (25, 50)


def test_placing_an_edge_after_a_new_size_uses_the_new_size():
    box = play.new_box(width=100, height=200)

    box.size = 50
    box.left = -200
    box.top = 100

    assert (box.x, box.y) == (-175, 50)


@pytest.mark.parametrize("kind", SPRITES)
def test_reading_an_edge_after_a_move_does_not_redraw_the_sprite(kind, monkeypatch):
    sprite = SPRITES[kind]()
    renders = []
    monkeypatch.setattr(sprite, "_render", lambda: renders.append(1))
    sprite.update()
    renders.clear()

    for step in range(5):
        sprite.x = step
        _ = sprite.right

    assert not renders
    assert sprite.right == pytest.approx(4 + sprite.width / 2, abs=1)


def test_placing_an_edge_does_not_redraw_the_sprite(monkeypatch):
    box = play.new_box(width=100, height=200)
    renders = []
    monkeypatch.setattr(box, "_render", lambda: renders.append(1))
    box.update()
    renders.clear()

    box.left = -200
    box.top = 100

    assert not renders
    assert (box.x, box.y) == (-150, 0)


def test_an_anchored_box_keeps_its_anchored_edge_at_a_new_size():
    box = play.new_box(width=100, height=200, anchor="top-left", x=10, y=10)
    box.update()
    left, top = box.left, box.top

    box.size = 50

    assert (box.left, box.top) == (left, top)


def test_an_anchored_text_keeps_its_anchored_edge_with_new_words():
    text = play.new_text("hi", anchor="top-right", x=10, y=10)
    text.update()
    right = text.right

    text.words = "hello hello hello"

    assert text.right == pytest.approx(right, abs=1)
