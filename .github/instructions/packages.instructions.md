---
applyTo: "packages/**"
---
# Reviewing a package submission

Check each of these and comment on any that fail. Skip style nits.

## Scope
- Check that the app works on the releases it declares, doesn't harm the TV or the user, and
  doesn't itself deliver pirated or adult content. Don't comment on taste, usefulness, design
  or code style.
- Copyrighted material inside a package is the maintainers' call: mention it, don't ask for
  changes.

## Declared releases
- `requirements.webosRelease` must be the oldest release the app runs on. Flag web features
  newer than that release's Chrome (38 on webOS 3, 53 on 4, 68 on 5, 79 on 6, 87 on 7.x), such
  as module scripts from `file://`, module workers, `Array.prototype.flat`, `globalThis`, CSS
  `aspect-ratio` or `@layer`; Node.js syntax newer than the service runtime (0.12 on webOS 4,
  8 on webOS 5); and native binaries built for ARMv8 or GLES 3 below webOS 4.5.
- An unsupported feature should show a message, not a blank page, a silent exit or a false status.
- Every function must work with the remote's arrows and OK, not only the pointer.

## Package ID
- The file name (without .yml) is the package ID and must equal the `id` in the app's manifest.
- The ID must be reverse-DNS under a domain the submitter owns, or `com.github.<user>.*` /
  `io.github.<user>.*` where `<user>` is the GitHub account publishing the app.
  - Wrong: `com.local.app`, `com.app.player`, `org.webos.tool`, `com.lge.tool`, an upstream
    project's domain on a fork. `org.webosbrew.*` is only for github.com/webosbrew.
  - If the ID must change, say it has to change in the app and its release manifest too,
    not only the file name here.
- The ID needs at least three dot-separated segments; `myapp` and `com.app` are wrong
  (webOS OSE and LuneOS refuse to install apps with shorter IDs).
- Do not ask to rename a package that is already listed on main.

## Content rules
- No piracy, DRM circumvention or unlicensed IPTV. Only legal IPTV services.
- IPTV, torrent and other streaming apps must not ship or point to pirate sources:
  built-in playlists, portal or Xtream hosts, torrent indexers, trackers or scrapers.
  The user adds their own sources.
- A port of another project must follow that project's licence.
- `pool: main` means the source is publicly available; closed source must be `non-free`.
  Source-available licences (e.g. CC BY-NC) are acceptable in `main`.
- If the PR description ticks "built with a coding agent", check that it also confirms
  testing on a real webOS TV; ask how the generated code was reviewed if nothing says so.

## Home screens and launchers
- A home screen, launcher or dock must work with Home Chooser (`org.webosbrew.homechooser`):
  `"appCategory": ["home"]` in its appinfo.json, and with Home Chooser installed it must not
  take over the Home button itself (`disableHome`, its own key filter or Home redirection).
  Its app list should come from Home Chooser's launcher API rather than its own root.

## Changes to the TV
- An init.d boot entry should be a symlink to a script in the app's own directory, not a
  copy. The script must return quickly and run anything slow in the background: a boot
  script that blocks for long can trip Homebrew Channel's failsafe mode.
- Root changes, boot hooks and patches only after the user asks for them, not on first launch;
  patchers refuse cleanly on unsupported firmware; there is a way to undo the change.
- Boot hooks must not assume devices are ready at boot; waiting or retrying runs in the background.
- A server on the TV runs only while needed, without root, behind pairing with a code shown on
  the TV, without `Access-Control-Allow-Origin: *`, and with size-limited uploads.
- No self-updating: an app must not download and install code or packages itself, especially as
  root. Updates come through the repository.
- Ask what is left after uninstall (init.d links, mounts, running processes, files outside
  the app's directory). A leftover that causes a problem, such as a dangling boot link, a
  mount over deleted files or a patch still applied, must be fixed.

## Anti-features
- The pool is only about the licence. Do not ask for `non-free` because of what an app
  connects to or needs; ask for the matching anti-feature instead.
- Ask for `antiFeatures` with a one-line reason naming the service, data or content when the
  app depends on a closed network service (`NonFreeNet`) or one instance of a service
  (`TetheredNet`), ships non-free assets (`NonFreeAssets`), needs data the user must own
  such as a bought game, or another non-free app (`NonFreeDep`), tracks the user
  (`Tracking`), shows ads (`Ads`), or is mainly NSFW (`NSFW`). Keys are in
  conf/anti-features.yml.

## Groups
- An app that is another client or fork of an app in conf/groups.yml should set
  `group: <slug>` and use that group's category.
- A submission must not add a group or change a group's lead in conf/groups.yml.

## Protected files
- If the PR changes AGENTS.md, .github/instructions/, conf/ or content/schemas/, say so
  explicitly: these change how submissions are reviewed and need a maintainer's attention.

## Not worth commenting on
- Licence-file layout or formatting.
- OpenGL ES 3.1 fallbacks: TVs ship GLES 2.0, 3.0 or 3.2.
