# AI Short-Film Studio

The studio is a separate page at `/studio`; existing VideoExpress projects and their pipeline are unchanged. Film projects are saved as JSON under the app's local `film-studio` data folder and can be reopened from the studio's project list.

## Writing and previewing

Create a film from a premise to get an editable local outline, or choose **Generate screenplay & scenes with AI**. AI generation uses the Groq, Gemini, or Claude provider and key already configured in AutoCreator Settings. Manual/offline providers do not generate AI screenplays; the local starter outline remains editable without an API key. Edit the screenplay, characters, action, dialogue, camera direction, lighting, and duration, then save.

The scene preview is an offline, procedural paper-cutout-style 2D composition aid. It is not a Three.js renderer or a final 3D film. It runs without a network connection.

## Local export

**Render MP4** renders a 1280x720, 24 fps silent animatic locally using Pillow and FFmpeg. Films are limited to 120 seconds and 12 scenes. No narration, soundtrack, sound effects, or generated video footage are included. Install FFmpeg and make it available on `PATH`; Pillow must be installed in the app's Python environment. The MP4 is stored with its project and can be downloaded from the studio.

## Windows executable download on GitHub

The repository's **Build Windows executable** workflow builds `VideoExpressAutoCreator.exe` on Windows. Run it manually to download the executable from the workflow run's **Artifacts**. To publish a persistent download under **GitHub → Releases**, push a version tag matching `v*` after the workflow is on the default branch; the workflow attaches the executable to that release. For example, the current app version is `1.7.0`:

```powershell
git tag v1.7.0
git push origin v1.7.0
```

The first-run AI provider keys and generated film projects remain local to the user's computer; they are not embedded in the executable.
