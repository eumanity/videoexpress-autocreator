# AI Short-Film Studio delivery tasks

- [x] Add a local-first film project API and save/reopen storage without changing existing VideoExpress projects.
- [x] Support AI screenplay/scene generation through the provider already configured in Settings, plus editable characters and scenes.
- [x] Add a local interactive Three.js scene preview with Papercraft, Film noir, Neon night, Storybook, and Matte miniature looks, plus a separate procedural MP4 animatic export with clear limitations.
- [x] Add focused tests and setup/release documentation.
- [x] Add a Windows executable build and GitHub Release workflow. A version tag (`v*`) publishes `VideoExpressAutoCreator.exe` to that GitHub Release; a manual workflow run provides the executable as a downloadable Actions artifact.

## Release download

The GitHub Release download is created when a version tag is pushed after this workflow is available on the repository's default branch. The tag and source release must be published before the `.exe` appears in the repository's Releases page.
