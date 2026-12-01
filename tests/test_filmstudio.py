import importlib.util
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path


_HOME = tempfile.TemporaryDirectory(prefix="filmstudio-tests-")
os.environ["SCRIPTPILOT_HOME"] = _HOME.name
_ROOT = Path(__file__).resolve().parents[1]
_PACKAGE = "_videoexpress_autocreator_test"
_SPEC = importlib.util.spec_from_file_location(
    _PACKAGE, _ROOT / "__init__.py", submodule_search_locations=[str(_ROOT)]
)
_MODULE = importlib.util.module_from_spec(_SPEC)
sys.modules[_PACKAGE] = _MODULE
_SPEC.loader.exec_module(_MODULE)
from _videoexpress_autocreator_test import filmstudio  # noqa: E402


class FilmStudioTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="filmstudio-project-")
        self.old_home = filmstudio.STUDIO_HOME
        filmstudio.STUDIO_HOME = Path(self.temp.name) / "films"

    def tearDown(self):
        filmstudio.STUDIO_HOME = self.old_home
        self.temp.cleanup()

    def test_project_and_scene_edits_persist(self):
        project = filmstudio.create_project("", "A night-shift courier finds a lost key.")
        self.assertEqual(project["visual_style"], "papercraft")
        changed = filmstudio.update_project(project["slug"], {
            "title": "The Lost Key",
            "visual_style": "noir",
            "characters": [{"name": "Mara", "description": "A tired courier in a yellow coat"}],
            "scenes": [{
                "title": "The find",
                "duration": 8,
                "location": "An empty train platform",
                "action": "Mara picks up a brass key.",
                "dialogue": "",
                "camera": "Slow dolly-in",
                "lighting": "Blue dawn light",
                "characters": ["Mara"],
            }],
        })
        reopened = filmstudio.get_project(project["slug"])
        self.assertEqual(changed["title"], "The Lost Key")
        self.assertEqual(reopened["visual_style"], "noir")
        self.assertEqual(reopened["scenes"][0]["characters"], ["Mara"])
        self.assertEqual(filmstudio.list_projects()[0]["slug"], project["slug"])

    def test_invalid_slug_and_overlong_film_are_rejected(self):
        with self.assertRaises(FileNotFoundError):
            filmstudio.get_project("..")
        project = filmstudio.create_project("Runtime check", "A film.")
        scenes = [
            {"title": str(i), "duration": 30, "location": "Room", "action": "Wait"}
            for i in range(5)
        ]
        with self.assertRaisesRegex(ValueError, "cannot exceed"):
            filmstudio.update_project(project["slug"], {"scenes": scenes})
        with self.assertRaisesRegex(ValueError, "visual_style"):
            filmstudio.update_project(project["slug"], {"visual_style": "unrecognized"})

    def test_studio_page_and_project_api(self):
        from _videoexpress_autocreator_test.server import app

        client = app.test_client()
        page = client.get("/studio")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Three.js", page.data)
        page.close()
        renderer = client.get("/studio/vendor/film-preview.js")
        self.assertEqual(renderer.status_code, 200)
        self.assertIn(b"WebGLRenderer", renderer.data)
        renderer.close()
        three = client.get("/studio/vendor/three.module.js")
        self.assertEqual(three.status_code, 200)
        self.assertIn(b"three.core.js", three.data)
        three.close()
        core = client.get("/studio/vendor/three.core.js")
        self.assertEqual(core.status_code, 200)
        self.assertIn(b"REVISION", core.data)
        core.close()
        created = client.post("/api/studio/projects", json={"premise": "A lighthouse keeper hears a song."})
        self.assertEqual(created.status_code, 200)
        slug = created.get_json()["slug"]
        loaded = client.get(f"/api/studio/project/{slug}")
        self.assertEqual(loaded.status_code, 200)
        self.assertEqual(len(loaded.get_json()["scenes"]), 3)

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg is not installed")
    def test_renderer_writes_a_real_mp4(self):
        project = filmstudio.create_project("Render check", "A figure watches the sunrise.")
        filmstudio.update_project(project["slug"], {"scenes": [{
            "title": "Sunrise",
            "duration": 2,
            "location": "Rooftop",
            "action": "A figure watches the sunrise.",
            "dialogue": "",
            "camera": "Push in",
            "lighting": "Amber sunrise",
        }]})
        result = filmstudio.render_mp4(project["slug"])
        path = filmstudio.render_path(project["slug"])
        self.assertGreater(path.stat().st_size, 1000)
        self.assertEqual(result["resolution"], "1280x720")
        self.assertEqual(result["audio"], "none — silent animatic")
        self.assertEqual(path.read_bytes()[4:8], b"ftyp")
        filmstudio.update_project(project["slug"], {
            "scenes": [{**filmstudio.get_project(project["slug"])["scenes"][0], "action": "The figure leaves."}]
        })
        self.assertFalse(path.exists())
        with self.assertRaises(FileNotFoundError):
            filmstudio.render_path(project["slug"])


if __name__ == "__main__":
    unittest.main()
