import asyncio
import importlib
import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import brain
import planner
import project

_PACKAGE = "_videoexpress_test_package"
_SPEC = importlib.util.spec_from_file_location(
    _PACKAGE, Path(__file__).with_name("__init__.py"),
    submodule_search_locations=[str(Path(__file__).parent)],
)
_MODULE = importlib.util.module_from_spec(_SPEC)
sys.modules[_PACKAGE] = _MODULE
_SPEC.loader.exec_module(_MODULE)
screenplay = importlib.import_module(f"{_PACKAGE}.screenplay")
pipeline = importlib.import_module(f"{_PACKAGE}.pipeline")


class ExportPartitionTests(unittest.TestCase):
    def test_scene_settings_are_capped_at_videoexpress_clip_limit(self):
        settings = project.normalise_scene_bounds({
            "scene_min": 12,
            "scene_target": 18,
            "scene_max": 21,
        })

        self.assertEqual(
            (settings["scene_min"], settings["scene_target"], settings["scene_max"]),
            (10, 10, 10),
        )

    def test_scene_planner_caps_requested_clip_lengths(self):
        parts = [{"text": "A long sentence continues.", "duration": 25, "pauses": []}]

        scenes = planner.plan_scenes(parts, target=21, min_len=3, max_len=21)

        self.assertTrue(all(scene["len"] <= 10 for scene in scenes))
        self.assertEqual(sum(scene["len"] for scene in scenes), 25)

    def test_legacy_overlong_scene_is_split_without_discarding_other_clips(self):
        scenes = [
            {
                "n": 1, "start": 0, "len": 11, "t_start": 0, "t_end": 11,
                "text": "A scene continues.", "image": "A character walks.",
                "status": "failed", "tries": 3, "img": "old-image",
            },
            {"n": 2, "start": 11, "len": 4, "status": "done", "ref": {"lib": 23}},
        ]

        repaired, split_count = planner.split_overlong_scenes(scenes)

        self.assertEqual(split_count, 1)
        self.assertEqual([scene["len"] for scene in repaired], [6, 5, 4])
        self.assertEqual([scene["n"] for scene in repaired], [1, 2, 3])
        self.assertEqual([scene["start"] for scene in repaired], [0, 6, 11])
        self.assertEqual(repaired[0]["status"], "pending")
        self.assertNotIn("img", repaired[0])
        self.assertTrue(repaired[1]["continue"])
        self.assertIn("next moment", repaired[1]["image"])
        self.assertEqual(repaired[2]["ref"], {"lib": 23})

    def test_narration_exports_keep_parts_and_their_scenes_together(self):
        parts = [{"duration": 350}, {"duration": 280}, {"duration": 400}]
        scenes = [
            {"n": 1, "part": 1},
            {"n": 2, "part": 2},
            {"n": 3, "part": 3},
        ]

        groups = planner.partition_narration_exports(parts, scenes)

        self.assertEqual([g["scene_numbers"] for g in groups], [[1], [2], [3]])
        self.assertTrue(all(g["duration_s"] <= 600 for g in groups))

    def test_short_parts_share_an_export_until_the_cap(self):
        parts = [{"duration": 250}, {"duration": 250}, {"duration": 250}]
        scenes = [{"n": i, "part": i} for i in range(1, 4)]

        groups = planner.partition_narration_exports(parts, scenes)

        self.assertEqual([g["scene_numbers"] for g in groups], [[1, 2], [3]])

    def test_scene_planner_does_not_merge_across_tts_part_boundary(self):
        parts = [
            {"text": "The first part ends here.", "duration": 4, "pauses": []},
            {"text": "The next part starts here.", "duration": 4, "pauses": []},
        ]

        scenes = planner.plan_scenes(parts, target=7, min_len=3, max_len=10)

        self.assertEqual([scene["part"] for scene in scenes], [1, 2])

    def test_dialogue_scenes_are_split_below_export_cap(self):
        scenes = [{"n": i, "len": 200} for i in range(1, 5)]

        groups = planner.partition_scene_exports(scenes)

        self.assertEqual([g["scene_numbers"] for g in groups], [[1, 2, 3], [4]])
        self.assertTrue(all(g["duration_s"] <= 600 for g in groups))

    def test_single_narration_part_over_cap_is_rejected(self):
        with self.assertRaises(ValueError):
            planner.partition_narration_exports([{"duration": 601}], [{"n": 1, "part": 1}])

    def test_new_visual_styles_are_complete_presets(self):
        for key in ("stickman", "claymation", "chalkboard", "whiteboard", "paper_cutout", "comic_book",
                    "mascot_reel_texture"):
            with self.subTest(key=key):
                self.assertTrue(brain.STYLE_PRESETS[key]["label"])
                self.assertTrue(brain.STYLE_PRESETS[key]["style"])
                self.assertTrue(brain.STYLE_PRESETS[key]["motion"])

    def test_uploaded_audio_parts_preserve_transcript_and_measured_duration(self):
        text = " ".join(["A sentence from the uploaded narration"] * 100)

        parts = planner.source_audio_parts(text, 723.456)

        self.assertGreater(len(parts), 1)
        self.assertTrue(all(part["source_audio"] for part in parts))
        self.assertTrue(all(part["text"] for part in parts))
        self.assertAlmostEqual(sum(part["duration"] for part in parts), 723.456, places=3)

    def test_uploaded_audio_transcript_without_sentence_punctuation_is_split_safely(self):
        parts = planner.source_audio_parts(" ".join(["unpunctuated narration"] * 400), 90)

        self.assertGreater(len(parts), 1)
        self.assertTrue(all(len(part["text"]) <= 2200 for part in parts))

    def test_visual_prompts_follow_selected_aspect_and_text_policy(self):
        brain_client = brain.Brain({})
        analysis = {"title": "Test", "tokens": [], "era_setting": "", "safety": ""}
        scene = {"n": 1, "len": 5, "text": "A person enters a room."}

        wide_system, _ = brain_client.scenes_prompt(analysis, [scene], "landscape")
        tall_system, _ = brain_client.scenes_prompt(analysis, [scene], "vertical")
        screenplay_system, screenplay_task = screenplay.screenplay_prompt("", "dialogue", 1, "photoreal", "vertical")
        shots_system, _ = screenplay.shots_prompt({"tokens": [], "beats": []}, [1], 1, "vertical")

        self.assertIn("16:9 landscape", wide_system)
        self.assertIn("9:16 vertical", tall_system)
        self.assertIn("gibberish", tall_system)
        self.assertIn("9:16 vertical", screenplay_task)
        self.assertIn("9:16 vertical", shots_system)
        self.assertIn("every language and writing system", screenplay_system)
        self.assertIn("any language or writing system", tall_system)
        self.assertIn("invented/gibberish", tall_system)
        self.assertIn("one short English phrase stated in", screenplay_system)

    def test_final_image_and_video_prompts_forbid_foreign_or_gibberish_text(self):
        scene = {
            "n": 1, "len": 5, "image": "A person walks past a shop sign.",
            "ctx": "A city street", "shots": [{"camera": "SLOW PUSH-IN", "action": "The person walks forward."}],
        }
        analysis = {"visual_style": "A cinematic illustration.", "tokens": []}
        image_prompt = brain.build_image_prompt(scene, analysis, planner.expand)
        video_prompt = brain.build_video_prompt(
            scene, analysis, "photoreal", planner.expand, planner.shots_text
        )

        for prompt in (image_prompt, video_prompt):
            with self.subTest(prompt=prompt[:40]):
                self.assertIn("every language and writing system", prompt)
                self.assertIn("invented or gibberish glyphs", prompt)
                self.assertIn("one short English phrase stated in", prompt)
                self.assertIn("render no other text", prompt)

    def test_dialogue_video_prompts_share_the_same_text_policy(self):
        scene = {
            "len": 5, "shots": [{"camera": "MEDIUM SHOT", "action": "The character speaks."}],
            "speaker": "HERO", "line": "Hello there.", "delivery": "calm",
        }
        analysis = {"tokens": [{"key": "HERO", "name": "Hero", "look": "A friendly person."}]}

        for voice_mode in ("exact", "ai"):
            prompt = screenplay.shot_video_prompt(
                scene, analysis, "photoreal", planner.expand, voice_mode
            )
            with self.subTest(voice_mode=voice_mode):
                self.assertIn("every language and writing system", prompt)
                self.assertIn("invented or gibberish glyphs", prompt)
                self.assertIn("render no other text", prompt)

    def test_pipeline_passes_project_aspect_to_scene_prompt_generation(self):
        class FakeBrain:
            provider = "groq"

            def __init__(self):
                self.aspect = None

            def scene_prompts(self, analysis, scenes, batch, log, aspect="landscape"):
                self.aspect = aspect
                return {1: {"image": "A scene", "ctx": "", "shots": []}}

        class FakeProject:
            state = {
                "stage": "planned",
                "aspect": "vertical",
                "analysis": {},
                "scenes": [{"n": 1, "image": ""}],
            }

            def save(self):
                pass

        fake_brain = FakeBrain()
        with patch.object(pipeline, "_brain", return_value=fake_brain), \
                patch.object(pipeline.RUN, "log"):
            asyncio.run(pipeline.step_prompts(FakeProject()))

        self.assertEqual(fake_brain.aspect, "vertical")


if __name__ == "__main__":
    unittest.main()
