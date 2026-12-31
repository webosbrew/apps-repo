# Notes for agents

Guidance for AI agents writing or reviewing package submissions in this repository. The rules for
submitters are in [README.md](README.md); this file adds what a reviewer should check.

GitHub Copilot code review reads this file, and also the shorter checklist in
[.github/instructions/packages.instructions.md](.github/instructions/packages.instructions.md), which it
applies to changes under `packages/`. Keep the two in step when a rule changes.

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
(`org.webosbrew.homechooser`), which is how an owner picks what the Home button opens. This is a
hard requirement, with no exception:

* Its `appinfo.json` declares `"appCategory": ["home"]`, so Home Chooser lists it.
* With Home Chooser installed, it leaves the Home button to Home Chooser: no `disableHome`
  setting, key filter or Home redirection of its own.
* For its app list it should use Home Chooser's launcher API (`requiredPermissions`:
  `org.webosbrew.homechooser.applications`) rather than root of its own. See
  [Writing a launcher for Home Chooser](https://github.com/webosbrew/home-chooser/blob/main/docs/launcher-api.md).
* It must not replace LG's own Home app, for example by installing a higher-version
  `com.webos.app.home` (or `com.webos.app.fullhome` on webOS 4.5) into
  `/media/system/apps/usr/palm/applications`. Home Chooser is built so that if it fails, the TV
  still has LG Home; a replaced Home app breaks that. On most releases webOS refuses to launch such
  a copy, which leaves the TV with no Home at all, and uninstalling the package does not remove it.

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
