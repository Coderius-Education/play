"""Collision callbacks for sprites."""

from enum import Enum
from functools import partial

from pymunk import Shape, Arbiter

from play.callback.callback_helpers import run_any_async_callback
from play.physics import on_every_collision


class WallSide(Enum):
    """Enum representing the sides of the screen walls."""

    TOP = "top"
    BOTTOM = "bottom"
    LEFT = "left"
    RIGHT = "right"


class CollisionType(Enum):
    SPRITE = 0
    WALL = 1


class CollisionCallbackRegistry:
    """
    A registry for collision callbacks.

    pymunk calls the two handlers below for every collision in the space.
    Each registered shape carries its sprite as ``_play_sprite``, and
    ``callbacks[begin][type][other_type]`` holds the callbacks for a pair,
    in the order they were registered, keyed on the shapes' ``collision_type``.
    ``_contacts`` holds the pairs of shapes that touch now, with or without callbacks.
    """

    def __init__(self):
        self.callbacks = {}
        self._contacts = {}
        self.reset()
        on_every_collision(self._handle_collision, self._handle_end_collision)

    def reset(self):
        """Clear every registered callback.

        Shared with the constructor so tests reset through the same code
        instead of reassigning ``callbacks`` from outside.
        """
        self.callbacks = {True: {}, False: {}}
        self._changed_sprites = set()

    def mark_changed(self, sprite):
        """Note that a contact of *sprite* began or ended."""
        self._changed_sprites.add(sprite)

    def take_changed_sprites(self):
        """Return, and forget, the sprites whose contacts began or ended since the last call."""
        changed, self._changed_sprites = self._changed_sprites, set()
        return changed

    def _callback(self, begin, shape, other_shape):
        """One callback that runs all those of *shape* against *other_shape*, or None."""
        callbacks = (
            self.callbacks[begin]
            .get(shape.collision_type, {})
            .get(other_shape.collision_type)
        )
        return partial(run_any_async_callback, list(callbacks)) if callbacks else None

    def forget(self, shape):
        """Drop every callback registered for or against *shape*.

        Used when a sprite's collision registrations are about to be redone,
        so none of the old ones can fire.
        """
        collision_type = shape.collision_type
        for begin in (True, False):
            self.callbacks[begin].pop(collision_type, None)
            for others in self.callbacks[begin].values():
                others.pop(collision_type, None)
        shape._play_sprite = None

    def _handle_collision(self, arbiter, _, __):
        shape_a, shape_b = arbiter.shapes
        self._contacts[frozenset((shape_a, shape_b))] = shape_a, shape_b
        self._start_touching(shape_a, shape_b)
        return True

    def _join_contact(self, shape, other_shape):
        """Let the callbacks of a pair that touches already take part in that contact."""
        contact = self._contacts.get(frozenset((shape, other_shape)))
        if contact is not None:
            self._start_touching(*contact, is_new=False)

    def _start_touching(self, shape_a, shape_b, is_new=True):
        """Record the contact of two shapes, in pymunk's order, with the sprite that runs it."""
        # Wall collision: one shape has wall_side set by create_wall
        if shape_a.wall_side is not None or shape_b.wall_side is not None:
            if shape_a.wall_side is not None:
                wall_shape, sprite_shape = shape_a, shape_b
            else:
                wall_shape, sprite_shape = shape_b, shape_a
            sprite = sprite_shape._play_sprite
            if sprite is None:
                return
            sprite.events.wall_contact_began(wall_shape)
            callback = self._callback(True, sprite_shape, wall_shape)
            if callback is not None:
                sprite.events.set_touching(
                    wall_shape.collision_type, callback, is_new=is_new
                )
            return

        # Sprite-sprite collision
        if shape_a.collision_id is None or shape_b.collision_id is None:
            return

        sprite_a = shape_a._play_sprite
        if sprite_a is None:
            return

        # Only queue on shape_a's sprite, so the callback runs once. Keyed on
        # the other shape's collision_type: collision_id is always
        # CollisionType.SPRITE, so every pair would share one slot.
        callback = self._callback(True, shape_a, shape_b)
        if callback is None:
            callback = self._callback(True, shape_b, shape_a)
        if callback is not None:
            sprite_a.events.set_touching(
                shape_b.collision_type, callback, shape_b._play_sprite, is_new
            )

    def _handle_end_collision_shape(self, shape_a: Shape, shape_b: Shape):
        """Check and fire the stopped-touching callback for shape_a → shape_b.

        Returns True if the second direction should be skipped:
        - a wall separation was handled here, or
        - a sprite-sprite callback was found and queued.
        Returns False if no relevant callback was found.
        """
        is_wall = shape_b.wall_side is not None
        if not is_wall and (
            shape_a.collision_id is None or shape_b.collision_id is None
        ):
            return False

        sprite_a = shape_a._play_sprite
        if sprite_a is None:
            return False  # let caller try the reverse direction

        if sprite_a.events.get_touching(shape_b.collision_type):
            sprite_a.events.clear_touching(shape_b.collision_type)
        if is_wall and not sprite_a.events.wall_contact_ended(shape_b):
            return True
        callback = self._callback(False, shape_a, shape_b)
        if callback is None:
            return False
        sprite_a.events.set_stopped(shape_b.collision_type, callback)
        return True

    def _handle_end_collision(self, arbiter: Arbiter, _, __):
        shape_a, shape_b = arbiter.shapes
        self._contacts.pop(frozenset((shape_a, shape_b)), None)

        fired_a = self._handle_end_collision_shape(shape_a, shape_b)
        if not fired_a:
            self._handle_end_collision_shape(  # pylint: disable=arguments-out-of-order
                shape_b, shape_a
            )

        return True

    def _register_shape(
        self,
        sprite,
        shape: Shape,
        other_shape: Shape,
        callback,
        collision_type: CollisionType,
        begin: bool = True,
    ):
        shape.collision_id = collision_type
        shape.collision_type = id(shape)
        shape._play_sprite = sprite

        # pymunk always initialises collision_type=0 on every Shape, so it
        # cannot tell us whether play set it.  Use our own sentinel flag to
        # distinguish "we assigned a unique id" from "pymunk defaulted it to 0".
        if not other_shape._play_collision_type_set:
            other_shape.collision_type = id(other_shape)
            other_shape._play_collision_type_set = True

        self.callbacks[begin].setdefault(shape.collision_type, {}).setdefault(
            other_shape.collision_type, []
        ).append(callback)

    def register(
        self,
        sprite_a,
        sprite_b,
        shape_a: Shape,
        shape_b: Shape,
        callback,
        collision_type: CollisionType,
        begin: bool = True,
    ):
        """
        Register a callback with a name.
        """
        self._register_shape(
            sprite_a, shape_a, shape_b, callback, collision_type, begin
        )
        if sprite_b is not None:
            self._register_shape(
                sprite_b, shape_b, shape_a, callback, collision_type, begin
            )
        self._join_contact(shape_a, shape_b)


collision_registry = CollisionCallbackRegistry()
