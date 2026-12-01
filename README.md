# VideoExpress AutoCreator 3.2

The app offers visual presets for cinematic photorealism, 3D, 2D, watercolor, Stickman, Claymation/stop-motion, chalkboard drawings, whiteboard drawings, paper cutout, comic book, and Mascot Reel Texture. Image and video prompts explicitly prohibit foreign-language writing, invented glyphs, pseudo-text, and other visible lettering; if text is essential, it must be an exact, relevant English phrase. External image/video models can still occasionally ignore instructions. A video can be up to 18 minutes. Individual VideoExpress clips are limited to 10 seconds; scene settings are capped accordingly, and older overlong scenes are split into shorter clips while preserving unaffected rendered clips. VideoExpress exports are limited to 10 minutes each, so longer videos are exported as consecutive segments and joined locally on the user's PC with ffmpeg. Segment URLs and downloaded files are saved in project state so an interrupted export can resume.

Choose 16:9 landscape or 9:16 vertical for each new project. Visual prompts avoid visible writing; when a written element is essential, they restrict it to a short, relevant English phrase and prohibit invented lettering. Uploading narration audio transcribes it with Groq Whisper (requires a Groq API key); the original recording remains on the PC and is used as the finished video's voice track. Audio uploads must be 18 minutes or less.

To join segments, the app uses the ffmpeg binary already used for audio mixing (`imageio-ffmpeg`, or `ffmpeg` on `PATH`). VideoExpress still needs to be available for the browser-driven render and export steps.

Install the Python dependencies with `python -m pip install -r requirements.txt`. Install Playwright's fallback browser once with `python -m playwright install chromium`; the app will prefer the configured Chrome/Edge browser and use this Chromium if it cannot launch that browser.

## Windows executable

Download the Windows x64 executable from [GitHub Releases](https://github.com/eumanity/videoexpress-autocreator/releases). Google Chrome or Microsoft Edge must be installed for VideoExpress browser automation. The app also requires a VideoExpress account and an AI provider key for AI-generated scripts and prompts. On first launch, Windows may show a SmartScreen warning because the executable is not code-signed.

The executable and source are provided under the proprietary terms in [LICENSE](LICENSE): users may download and run the unmodified executable, but may not modify or redistribute it.

To build the executable from source on Windows, run `.\build_windows.ps1`. The executable keeps settings, API keys, browser data, and projects in the user's Documents folder; these are not included in the release.
