---
name: test-submission
description: Walk through a submitted app (a package PR or a listed package) in Beanjar webOS VMs with a subagent, at its minimum declared webOS release, the newest one and those in between, and report the problems with evidence. Use when asked to test, try or walk through an app from this repository.
---

# Test a submission in Beanjar VMs

The main session plans and judges; one subagent per VM does the walkthrough. Never a real TV unless
the user asks for one for this test.

## 1. Prepare (main session)

1. Read the package file from the PR (`gh pr diff N`): `manifestUrl`, `requirements.webosRelease`,
   `category`, and anything the description promises.
2. Fetch the manifest and IPK into a fresh empty `/tmp` dir, check the IPK's sha256 against the
   manifest, unpack it (`ar x`, then `tar xf data.tar.*`) and read `usr/palm/applications/*/appinfo.json`:
   `type` (web/native/qml), `requiredPermissions`, `appCategory`, window type, services. Run nothing from
   it on this PC. This tells you what to look at; note what is special for this app (root, a service,
   video, a dependency on another homebrew app).
   For an IPTV, torrent or other streaming app, also search the IPK and its source for built-in sources:
   playlist or M3U URLs, Xtream/portal hosts, torrent indexers, trackers or scraper endpoints, add-on
   lists. Bundling or pointing to pirate sources breaks the README's no-piracy rule; the user must add
   their own sources.
3. Pick VMs from `beanjar list` (Off, empty REASON; `hbchannel@…` in VERSIONS if the app needs root or
   Homebrew Channel):
   - **always** one at the minimum declared release (`>=5.0` → a webOS 5 VM; read
     `/etc/starfish-release` in the VM, since a `>=5.3` floor needs that point release or the nearest above);
   - the newest release the package declares or `beanjar list` has (webOS 10 or later), unless the
     floor already is;
   - for an app that patches the system only on models it supports, also one VM whose model is
     not on its supported list, to check that it refuses or asks before changing anything;
   - releases in between, as many as there are free VMs, up to every declared major release. A
     feature that breaks on one middle release is a finding too;
   - a host `local` VM when video decoding matters (Pi-hosted VMs cannot decode H.264).
   Marketing names in `beanjar list`: webOS 23 = 8.x, 24 = 9.x, 25 = 10.x, 26 = 11.x.
   Address a VM as `HOST/NAME`: names repeat across hosts.
   For a Jellyfin or other media-server client, run the `test-jellyfin` skill for a server and clips to point the VM at.
   For an IPTV, M3U or Xtream player, run the `test-iptv` skill for a playlist, guide and Xtream login to point the VM at.
   For a Subsonic/Navidrome, Immich, Music Assistant, Stash or Nextcloud Memories client, run the `test-servers` skill for a server with content to point the VM at.
4. One agent per VM, in the background, in one message; agents on different VMs may run in parallel.
   Several VMs on one host can starve its memory: tell agents to wait and retry, never to stop another
   VM. Model: sonnet (the walkthrough needs judgement about the screen).

## 2. Brief (copy and fill in)

> You are testing `<app id>` `<version>` (`<type>` app, apps-repo PR #N, declares `webosRelease: <range>`)
> in Beanjar VM `<HOST/NAME>` (webOS `<x>`). You are a leaf agent: do the work yourself, spawn no agents.
> Known so far: `<appinfo facts, earlier results, what is special>`. Question to answer: `<the point of this run>`.
>
> Rules: you own only `<HOST/NAME>`; touch no other VM, never stop one. If it can't start for memory, wait
> and retry for up to 30 min, then report. Set a reason on start, clear it and stop the VM at the end. No
> GitHub activity. Downloads in a fresh empty /tmp dir; run nothing from them on this PC.
>
> Tools (the `beanjar` CLI; `beanjar --help` and `beanjar <cmd> --help` for exact options): `beanjar start/stop`, `beanjar ares-install [--root] -d HOST/NAME`,
> `beanjar shell HOST/NAME -- CMD` (root shell in webOS: luna-send, logs, mount), `beanjar screenshot` and
> `beanjar elements` to read the screen (look at every screenshot you rely on), `beanjar remote press KEY`
> (needs `beanjar vnc start`, pick a free `--port`; stop it at the end).
>
> For a home screen, launcher or dock: check the installed appinfo declares `"appCategory": ["home"]`;
> install Home Chooser (packages/org.webosbrew.homechooser.yml), open it once, install the launcher,
> select it there and press Home; uninstall the launcher and check Home goes back to LG Home. With Home
> Chooser installed the launcher must not take over Home itself. Report it as "Home Chooser compatibility".
>
> Run the VM in mode=mitm (`beanjar mitm --help`) and keep its traffic inspector's flows for the whole
> walkthrough; clear them before the first launch so they start there.
>
> Walk through:
> 1. Install (record the version installed and `/etc/starfish-release`). Launch from the app list.
> 2. On the floor VM especially: features newer than that release's engine (see AGENTS.md "Declared
>    releases must work") show up as blank pages, crashed services or silent exits; record them.
>    First screen renders; no blank page, broken layout or focus trap. Capture errors (journal/PmLog, the
>    web inspector for web apps).
> 3. The main features the package description promises, with the remote only (arrows and OK; a
>    pointer-only control is a finding). For video, a short play.
> 4. Back and Home behave sensibly; the app can be left and relaunched.
> 5. Anything it changes on the system (services, init.d, mounts, settings): survives a reboot
>    (`stop`/`start`) if it should, and doesn't break the TV. Note whether each change was applied only
>    after you asked for it, whether the app can undo it, and any server it opens on the network:
>    root or not, address, pairing, CORS headers, upload limits, and whether it closes when unused. An init.d entry should be a symlink to a
>    script in the app's own dir, not a copy. Time the script at boot: it must never block for long (that
>    can trip Homebrew Channel's failsafe mode), so anything slow has to run in the background.
> 6. Uninstall the way a user does (`ares-install --remove` or Homebrew Channel), without first using the
>    app's own undo, and reboot; check what is left behind (`/var/lib/webosbrew`, init.d links, mounts, running processes,
>    files in /tmp or /media/developer) and that the TV is as before. For each leftover, check whether it
>    causes a problem (a dangling init.d link at the next boot, a mount over deleted files, a daemon still
>    running, a patch still applied), reboot to see it, and say so: a leftover that causes problems is a
>    finding the submitter must fix.
> 7. Network: from the traffic inspector, list every host the app contacted, with what for (verified from
>    the requests, or inferred), and whether it happened before the user agreed to anything. Name
>    every ad SDK, analytics or crash-reporting service, and proxy or bandwidth-sharing SDK you
>    see that the package does not declare in `antiFeatures`, plus remote code and other
>    third-party services.
>
> If LG's crash dialog appears (a WebAppMgr or other system crash), copy `/var/log/reports/librdx/*.gz` and
> `/var/log/messages` out of the VM with `beanjar shell` before stopping it: the reports live in RAM and
> are lost when the VM stops. Note the paths in the report.
>
> Before you count a failure against the app, check it is not the emulator: Pi-hosted VMs cannot
> decode H.264 (use a host `local` VM for video), and WebAppMgr or other system crashes are rarely
> the app's fault. Put anything you suspect is a Beanjar problem in a separate "Suspected Beanjar
> issues" list, with the evidence, not among the app's findings.
>
> Keep the screenshots you cite in `/tmp/<app>-<vm>.shots/` (don't delete them). One-line progress note at
> each milestone. Final report: VM, firmware, webOS version, each step's result with evidence (screenshot
> paths, log lines and errors verbatim), the host list from step 7, what's verified vs inferred, anything not tested and why, and
> cleanup (app removed, VM Off, reason cleared).

## 3. Judge and report (main session)

- Open the screenshots the verdict rests on and spot-check one claim in the extracted IPK or a log
  before passing a finding on.
- Report per app: works / doesn't, per release tested, then problems with the evidence, and the fix
  for the submitter when it's clear. Say which releases were not tested.
- Always give the user the hosts the app contacts, and any leftover after uninstall with whether it
  causes problems.
- Suspected Beanjar issues go to the user separately, to forward to the Beanjar session. Don't list
  them as app findings.
- Check `beanjar list` afterwards: every VM used is Off with no reason.

The PR comment draft:

- Contains only the problems, each with the evidence and the fix the developer must make, and a few
  screenshots. No "what works" list.
- Leaves out anything the maintainers can fix in the package YAML (description, screenshots,
  screenshot URLs, wording, category, `group`, `antiFeatures`). Ask only for what the developer
  must change: the app, its manifest or its release. Offer a patch PR for the rest when the author
  agrees. Tell the user separately which group and anti-features you think apply; they set them.
- Cites the rule by its AGENTS.md section heading.
- Is shown to the user, and posted only after the user confirms it. Add the `needs-fix` label when
  changes are requested.

Per-app reports and their screenshots can go in one secret gist, one file per app, linked from the
comment.
