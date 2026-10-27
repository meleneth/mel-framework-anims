import unittest
import random

from mel_framework_anims.engine import SceneEngine
from mel_framework_anims.frame import Frame


def solid(levels):
    return [Frame.blank(1, 1).dot(0, 0, level) for level in levels]


class SceneEngineTests(unittest.TestCase):
    def setUp(self):
        scenes = {"a": lambda: iter(solid([10, 20])), "b": lambda: iter(solid([110, 120]))}
        self.engine = SceneEngine("a", lambda name: scenes[name](), transition_frames=2)

    def test_finite_scene_restarts(self):
        self.assertEqual([self.engine.next_frame().pixels[0][0] for _ in range(3)], [10, 20, 10])

    def test_switch_crossfades_live_frames_then_continues_destination(self):
        self.assertEqual(self.engine.next_frame().pixels[0][0], 10)
        self.engine.request("b")
        # The first blend uses the outgoing scene's next frame (20), not its
        # previously displayed frame (10), proving both animations stay live.
        self.assertEqual([self.engine.next_frame().pixels[0][0] for _ in range(3)], [65, 120, 110])

    def test_latest_request_wins(self):
        self.engine.request("b")
        self.engine.request("a")
        self.assertEqual(self.engine.next_frame().pixels[0][0], 10)

    def test_playlist_advances_after_scene_frame_budget(self):
        scenes = {"a": lambda: iter(solid([10])), "b": lambda: iter(solid([110]))}
        engine = SceneEngine(
            "a",
            lambda name: scenes[name](),
            transition_frames=1,
            transition="wipe",
            playlist=("a", "b"),
            scene_frames=2,
        )
        self.assertEqual([engine.next_frame().pixels[0][0] for _ in range(3)], [10, 10, 110])
        self.assertEqual(engine.scene_name, "b")

    def test_transition_style_can_change_live(self):
        self.engine.set_transition("slide")
        self.assertEqual(self.engine.transition_name, "slide")

    def test_shuffle_uses_every_scene_once_and_reshuffles_each_traversal(self):
        scenes = {name: lambda: iter(solid([10])) for name in ("a", "b", "c", "d")}
        engine = SceneEngine(
            "a", lambda name: scenes[name](), playlist=("a", "b", "c", "d"),
            transition_frames=0, shuffle=True, rng=random.Random(7),
        )
        def advance():
            destination = engine.request_next()
            engine.next_frame()
            return destination

        first = [engine.scene_name] + [advance() for _ in range(3)]
        second = [advance() for _ in range(4)]
        self.assertEqual(set(first), {"a", "b", "c", "d"})
        self.assertEqual(set(second), {"a", "b", "c", "d"})
        self.assertNotEqual(first, second)
        self.assertNotEqual(first[-1], second[0])

    def test_random_transition_is_chosen_for_every_switch(self):
        scenes = {"a": lambda: iter(solid([10])), "b": lambda: iter(solid([110]))}
        engine = SceneEngine(
            "a", lambda name: scenes[name](), transition_frames=1,
            random_transitions=True, rng=random.Random(4),
        )
        engine.next_frame()
        chosen = []
        for destination in ("b", "a", "b", "a"):
            engine.request(destination)
            engine.next_frame()
            chosen.append(engine.transition_name)
        self.assertEqual(chosen, ["dissolve", "slide", "crossfade", "wipe"])
