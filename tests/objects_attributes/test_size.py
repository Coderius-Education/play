"""How a sprite's edges and measurements follow its size and its position."""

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
    right = sprite.right
    renders = []
    monkeypatch.setattr(sprite, "_render", lambda: renders.append(1))
    sprite.update()
    renders.clear()

    for step in range(5):
        sprite.x = step
        _ = sprite.right

    assert not renders
    assert sprite.right == right + 4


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


def test_a_box_measures_its_edges_from_its_exact_width_and_height():
    box = play.new_box(width=101, height=11)

    box.size = 50

    assert (box.left, box.right, box.top, box.bottom) == (-25.25, 25.25, 2.75, -2.75)


def test_turning_a_box_does_not_move_its_edges():
    box = play.new_box(width=100, height=200)

    box.angle = 90

    assert (box.right, box.top) == (50, 100)


@pytest.mark.parametrize("kind", ["box", "circle"])
def test_a_hidden_sprite_has_the_edges_of_its_new_size(kind):
    sprite = SPRITES[kind]()
    sprite.hide()

    sprite.size = 50

    assert sprite.right == 25
    assert sprite.image.get_size() == (0, 0)


def test_moving_a_sprite_does_not_redraw_the_sprites_that_watch_it(monkeypatch):
    box = play.new_box()
    text = play.new_text("hi")

    @text.when_touching(box)
    def do():
        pass

    renders = []
    monkeypatch.setattr(text, "_render", lambda: renders.append(1))
    text.update()
    renders.clear()

    for step in range(1, 6):
        box.x = step
        _ = text.right

    assert not renders


@pytest.mark.parametrize("kind", ["circle", "text", "image"])
def test_placing_an_edge_of_a_drawn_sprite_uses_its_new_size(kind):
    sprite = SPRITES[kind]()
    width, height = sprite.width, sprite.height

    sprite.size = 50
    sprite.left = -200
    sprite.top = 100

    assert sprite.x == pytest.approx(-200 + width / 4, abs=1)
    assert sprite.y == pytest.approx(100 - height / 4, abs=1)


WIDGETS = {
    "checkbox": lambda: play.new_checkbox(label="ok"),
    "button": lambda: play.new_button(width=160, height=50),
    "text_input": lambda: play.new_text_input(width=200, height=40),
    "progress_bar": lambda: play.new_progress_bar(width=200, height=24),
}


@pytest.mark.parametrize("kind", WIDGETS)
def test_the_edges_of_a_widget_follow_a_new_size_straight_away(kind):
    widget = WIDGETS[kind]()
    edges = (widget.left, widget.right, widget.top, widget.bottom)

    widget.size = 50

    assert (widget.left, widget.right, widget.top, widget.bottom) == tuple(
        edge / 2 for edge in edges
    )
