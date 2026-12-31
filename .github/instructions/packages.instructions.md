---
applyTo: "packages/**"
---
# Reviewing a package submission

Check each of these and comment on any that fail. Skip style nits. Cite the rule by its section
heading in AGENTS.md.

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
- A native media app built on ss4s must ship the backends for the oldest release it declares
  (`lgnc` covers webOS 1 to 3). If older releases aren't meant to work, the fix is to raise
  `requirements.webosRelease`.
- An unsupported feature should show a message, not a blank page, a silent exit or a false status.
- Every function must work with the remote's arrows and OK, not only the pointer.

## Platform APIs
- Use webOSTV.js or the documented Luna bridge, not hand-rolled raw Luna or bridge calls that may
  only work on the developer's firmware.

## One app per pull request
- One new app per pull request; an app and its companion package count as one.

## Forks and rebrands
- A modded version of an existing app (a new theme, an interface layered on top, an extension or a
  few patches) is not accepted, even with its own title, ID and icon: its changes go upstream.
- A fork that has become a different app has its own title, ID and icon, and keeps the original's
  licence and attribution.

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
- A closed-source wrapper around a service is fine in `non-free` when it adds something of its
  own, with `NonFreeNet`.
- If the PR description ticks "built with a coding agent", check that it also confirms
  testing on a real webOS TV; ask how the generated code was reviewed if nothing says so.

## Home screens and launchers
- A home screen, launcher or dock must work with Home Chooser (`org.webosbrew.homechooser`);
  this is a hard requirement, with no exception:
  `"appCategory": ["home"]` in its appinfo.json, and with Home Chooser installed it must not
  take over the Home button itself (`disableHome`, its own key filter or Home redirection).
  Its app list should come from Home Chooser's launcher API rather than its own root.
- A launcher must not replace LG's Home app (e.g. a higher-version `com.webos.app.home`, or
  `com.webos.app.fullhome` on 4.5, installed into `/media/system/apps`). If Home Chooser fails the
  TV must still have LG Home; webOS refuses to launch such a copy on most releases, leaving no
  Home, and uninstalling the package does not remove it.

## Changes to the TV
- No needless root or boot hooks: an app that doesn't need root doesn't use it, its data stays in
  its own directory (not `/var/lib`), and nothing starts at boot unless needed. Ask to drop
  `requiredPermissions` the app doesn't use; they are often copied from LG's sample apps.
- Replacing or patching a system app (e.g. LG's home app) is acceptable: check it works on every
  declared release and that store apps still launch and pass their DRM checks.
- An init.d boot entry should be a symlink to a script in the app's own directory, not a
  copy. The script must return quickly and run anything slow in the background: a boot
  script that blocks for long can trip Homebrew Channel's failsafe mode.
- Root changes, boot hooks and patches only after the user asks for them, not on first launch;
  patchers refuse cleanly on unsupported firmware; there is a way to undo the change.
- A patcher identifies a supported TV by model and firmware or the exact files it replaces, not by a
  component version alone (one GStreamer or kernel version spans many models). An untested TV is
  refused, or changed only after the user confirms it is untested.
- What a system change installs (libraries, scripts, state) lives in the app's own directory.
  `/var/lib/webosbrew` belongs to Homebrew Channel; other apps put only their `init.d` link there.
  A file that must live elsewhere, such as a system registry, is reverted by the app's undo.
- Boot hooks must not assume devices are ready at boot; waiting or retrying runs in the background.
- A server on the TV runs only while needed, without root, behind pairing with a code shown on
  the TV, without `Access-Control-Allow-Origin: *`, and with size-limited uploads.
- No self-updating: an app must not download and install code or packages itself, especially as
  root. Updates come through the repository.
- Ask what is left after uninstall (init.d links, mounts, running processes, files outside
  the app's directory), removing the app from Homebrew Channel or `ares-install --remove` without
  the app's own undo first, then restarting. A leftover that causes a problem, such as a dangling
  boot link, a mount over deleted files or a patch still applied, must be fixed.

## Screenshots and description
- Screenshot URLs pinned to a commit or release asset, not a branch. Images at the start or end
  of the description go in `screenshots:`; inline only when part of the text. Real 16:9 screens
  (marketing slides are fine).
- Keep the original project's description wording and structure rather than rewriting it.

## Anti-features
- The pool is only about the licence. Do not ask for `non-free` because of what an app
  connects to or needs; an anti-feature covers that instead.
- Anti-features are the maintainers' call; a submitter may declare them. Don't ask the
  submitter for them: note for the maintainers which `antiFeatures` key applies, with a
  one-line reason naming the service, data or content, when the
  app depends on a closed network service (`NonFreeNet`) or one instance of a service
  (`TetheredNet`), ships non-free assets (`NonFreeAssets`), needs data the user must own
  such as a bought game, or another non-free app (`NonFreeDep`), tracks the user
  (`Tracking`), shows ads (`Ads`), or is mainly NSFW (`NSFW`). Keys are in
  conf/anti-features.yml.

## Groups
- The group is the maintainers' call; a submitter may declare `group: <slug>`. If an app looks
  like another client or fork of an app in conf/groups.yml and has no group, note it for the
  maintainers; don't ask the submitter to change it.
- A submission must not add a group or change a group's lead in conf/groups.yml.

## Protected files
- If the PR changes AGENTS.md, .github/instructions/, conf/ or content/schemas/, say so
  explicitly: these change how submissions are reviewed and need a maintainer's attention.

## Not worth commenting on
- Licence-file layout or formatting.
- OpenGL ES 3.1 fallbacks: TVs ship GLES 2.0, 3.0 or 3.2.
- Trademark worries about a logo.
- Fixes to the package YAML the maintainers can make themselves (screenshot URLs, wording,
  category, `group`, `antiFeatures`). Ask only for what the developer must change: the app, its manifest or its release.
- Fixes that don't exist on webOS, such as SDL message boxes or dialogs.
