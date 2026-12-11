# Notes for agents

Guidance for AI agents writing or reviewing package submissions in this repository. The rules for
submitters are in [README.md](README.md); this file adds what a reviewer should check.

GitHub Copilot code review reads this file, and also the shorter checklist in
[.github/instructions/packages.instructions.md](.github/instructions/packages.instructions.md), which it
applies to changes under `packages/`. Keep the two in step when a rule changes.

## Scope of review

Review checks three things: the app works as described on the releases it declares, it does not
harm the TV or the user, and it does not itself deliver pirated or adult content. Do not judge an
app's taste, usefulness, design or code style.

Copyrighted material inside a package, such as game data or artwork from an original product, is
left to the maintainers to decide for each submission. Many restoration and preservation projects
are in this position. Mention it if you see it, but don't request changes for it.

## Declared releases must work

`requirements.webosRelease` must be the oldest release the app actually runs on. Check the app
against that release's engines, not only a current TV:

* Web apps: webOS 3 runs Chrome 38, webOS 4 Chrome 53, webOS 5 Chrome 68, webOS 6 Chrome 79 and
  webOS 22 (7.x) Chrome 87. Common failures are `<script type="module">` loaded from `file://`
  (fails up to webOS 5), module workers, `Array.prototype.flat`, `globalThis`, and CSS
  `aspect-ratio` or `@layer` (missing up to 7.x).
* JS services run on the system's Node.js: 0.12 on webOS 4 and 8 on webOS 5. Newer syntax or APIs,
  such as `0o` literals, `Object.assign` or newer `fs` options, crash the service at start.
* Native apps: webOS 4.5 and newer run on ARMv8, older releases on ARMv7, and the GLES version
  differs by chip. The binary's CPU flags and the GL version it asks for must fit the floor.

When a feature can't work on some release, the app should say so on screen. A blank page, a silent
exit or a status the app doesn't have ("running" when it isn't) is a bug.

## Remote control

Every function must be reachable with the remote's arrow keys and OK. Controls that only respond to
the pointer, or text fields that only open the keyboard on a pointer click, are bugs.

## Package ID

A package's ID (the `id` in its `appinfo.json`, and the name of its file in `packages/`) must be
reverse-DNS under a domain the developer owns. `com.example.myapp` is only acceptable from whoever
owns `example.com`.

A developer who does not own a domain uses their own GitHub namespace instead:
`com.github.<username>.<app>` or `io.github.<username>.<app>`, where `<username>` is the GitHub
account that publishes the app.

The ID needs at least three dot-separated segments. webOS OSE and LuneOS refuse to install an app
with a shorter one such as `myapp` or `com.app`.

Treat these as wrong:

* A generic or made-up prefix, such as `com.local.*`, `com.custom.*` or `com.app.*`.
* A namespace that looks official, such as `org.webos.*`, `com.webos.*` or `com.lge.*`.
  `org.webosbrew.*` is reserved for packages from github.com/webosbrew.
* Another person's, company's or project's name, such as an upstream project's domain used for a
  fork, or a brand the developer does not own.
* A `github.<username>` segment that does not match the account publishing the app.

The ID is what a TV matches an installed app against, so it has to change in the app itself and its
manifest, not only in the file name here. Packages already listed keep the ID they shipped with:
renaming one would orphan every TV that has it installed.

## Groups

Several apps are clients or forks of the same thing, such as the Jellyfin clients. A package joins
such a group with `group: <slug>`, and the site shows the group as one tile that unfolds to its
members. The groups and their leads are listed in [conf/groups.yml](conf/groups.yml).

* A new package that is another client or fork of an app already in a group should set `group` to
  that group. Ask for it in review if it is missing.
* A submission does not choose the lead, and does not add a group to `conf/groups.yml` for its own
  app. Both are the maintainers' call.

## Home screens and launchers

A home screen, launcher or dock must work with [Home Chooser](https://github.com/webosbrew/home-chooser)
(`org.webosbrew.homechooser`), which is how an owner picks what the Home button opens:

* Its `appinfo.json` declares `"appCategory": ["home"]`, so Home Chooser lists it.
* With Home Chooser installed, it leaves the Home button to Home Chooser: no `disableHome`
  setting, key filter or Home redirection of its own.
* For its app list it should use Home Chooser's launcher API (`requiredPermissions`:
  `org.webosbrew.homechooser.applications`) rather than root of its own. See
  [Writing a launcher for Home Chooser](https://github.com/webosbrew/home-chooser/blob/main/docs/launcher-api.md).

## Pirate sources

IPTV, torrent and other streaming apps must not ship or point to pirate sources: built-in
playlists, portal or Xtream hosts, torrent indexers, trackers, scrapers or add-on lists that lead
to them. The user adds their own sources. This is the README's no-piracy rule applied to what
the app contains, so check the package and its source, not only the description.

## Changes to the TV

Apps that change the system, usually with root through Homebrew Channel, need extra care:

* A boot hook in `/var/lib/webosbrew/init.d` should be a symlink to a script in the app's own
  directory, not a copy, so it goes away with the app.
* A boot script must return quickly. One that blocks for long can trip Homebrew Channel's failsafe
  mode; anything slow has to run in the background.
* Root changes, boot hooks and patches to the system or to other apps are applied only after the
  user asks for them, not on first launch.
* A patcher checks that it is on a supported firmware or target before changing anything, and
  otherwise refuses with a clear message, with its controls disabled.
* The app offers a way to undo what it changed, and an "uninstall" inside the app really removes it.
* A boot hook must not assume devices or services are ready at boot; anything that waits or
  retries runs in the background.
* A server the app runs on the TV, such as a phone pairing page, an upload endpoint or a remote
  API, should run only while it is needed, run without root, and accept requests only after
  pairing with a code shown on the TV. It must not send `Access-Control-Allow-Origin: *`, and
  uploads must be size-limited.
* An app must not download and install code or packages by itself, least of all as root: updates
  come through this repository and Homebrew Channel. A web app that loads its code from the
  developer's server is allowed, flagged `NonFreeNet`, but installing executables is not.
* After uninstall, check what is left: init.d links, mounts, running processes, patched files,
  data outside the app's directory. A leftover is only acceptable if it causes no problem; one
  that does, such as a dangling boot link, a mount over deleted files, a daemon still running or a
  patch still applied, must be fixed before the app is listed.

## Pools and anti-features

The pool is about the code's licence and nothing else: `main` when the source is publicly available,
including source-available licences such as CC BY-NC, and `non-free` when it is closed. Do not ask
for `non-free` because of what an app connects to or needs.

Those other concerns are anti-features, flagged in the package file with `antiFeatures`: each key
from [conf/anti-features.yml](conf/anti-features.yml) maps to a one-line, plain-text reason. Ask
for the matching one, with a reason naming the service, data or content, when the app:

* depends on a closed network service, such as a streaming site or a third-party proxy for one:
  `NonFreeNet`; or on one particular instance of a service: `TetheredNet`.
* ships non-free assets, such as artwork or music it has no free licence for: `NonFreeAssets`.
* needs non-free data the user must own and supply, such as the files of a game they bought, or
  another non-free app: `NonFreeDep`.
* tracks and reports the user's activity, such as analytics or crash reporting on by default:
  `Tracking`.
* shows advertising: `Ads`.
* is mainly used for content not suitable for all audiences: `NSFW`.

The lint reports unknown keys and empty reasons; whether a flag is missing, or its reason is
accurate, is the reviewer's call.
