# AI Short-Film Studio

The studio is a separate page at `/studio`; existing VideoExpress projects and their pipeline are unchanged. Film projects are saved as JSON under the app's local `film-studio` data folder and can be reopened from the studio's project list.

## Writing and previewing

Create a film from a premise to get an editable local outline, or choose **Generate screenplay & scenes with AI**. AI generation uses the Groq, Gemini, or Claude provider and key already configured in AutoCreator Settings. Manual/offline providers do not generate AI screenplays; the local starter outline remains editable without an API key. Edit the screenplay, characters, action, dialogue, camera direction, lighting, and duration, then save.

The preview uses a vendored Three.js runtime and builds an interactive 3D set from each saved scene: location selects an interior, city, forest, rooftop, or landscape; action and dialogue select simple props; listed characters become figures; camera directions control framing and motion; and lighting notes set key-light color and direction. Choose **Papercraft**, **Film noir**, **Neon night**, **Storybook**, or **Matte miniature** from the visual-preset selector. The selected look is saved with each film and also changes the Canvas preview fallback. Drag the canvas to orbit and scroll to zoom. Because Three.js is bundled locally, previewing needs no CDN or provider; the browser still needs WebGL support. The vendored Three.js license is in `Static/vendor/THREE-LICENSE.txt`.

## Local export

**Render MP4** still uses a separate 1280x720, 24 fps 2D procedural paper-cutout animatic renderer via Pillow and FFmpeg. The visual presets affect the preview only; export does not capture the Three.js scene or apply its selected look. Films are limited to 120 seconds and 12 scenes. No narration, soundtrack, sound effects, or generated video footage are included. Install FFmpeg and make it available on `PATH`; Pillow must be installed in the app's Python environment. The MP4 is stored with its project and can be downloaded from the studio.

## Windows executable download on GitHub

The repository's **Build Windows executable** workflow builds `VideoExpressAutoCreator.exe` on Windows. Run it manually to download the executable from the workflow run's **Artifacts**. To publish a persistent download under **GitHub → Releases**, push a version tag matching `v*` after the workflow is on the default branch; the workflow attaches the executable to that release. For example, the current app version is `1.7.0`:

```powershell
git tag v1.7.0
git push origin v1.7.0
```

The first-run AI provider keys and generated film projects remain local to the user's computer; they are not embedded in the executable.
