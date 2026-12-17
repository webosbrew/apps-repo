# Review pipeline

How submissions are reviewed. This records the design that was decided. Open work is tracked in
GitHub issues, not here.

## Two kinds of review

* **Static** review reads the metadata, the package, the source and the idea. Nothing from the
  submission is executed.
* **Runtime** review installs and runs the app in Beanjar webOS VMs.

Both check against [AGENTS.md](../AGENTS.md), and each finding cites the rule by the heading of its
section there. Both produce a draft for a maintainer first; see Rollout.

## Existing static stage

`pr-check.yml` ("PR Check") runs `package-lint.yml` for changed packages. For each one it runs
`repogen.lintpkg` on the package file, `repogen.downloadipk` to fetch the IPK from the manifest, and
`repogen.check_compat`, which runs `webosbrew-ipk-verify` against firmware data. The results are
uploaded as an artifact. `package-report.yml` ("PR: Report results") runs on `workflow_run`
with only the permission to comment, reads the artifact and posts the report. The PR job itself has no secrets.

## Static, mechanical checks

Deterministic, and part of `repogen` and ipk-verify, so they run on every PR without a model:

* the `id` in `appinfo.json` equals the package file name;
* `"appCategory": ["home"]` for launchers and home screens;
* `requiredPermissions` and root use, listed in the report;
* an init.d entry that is a copy rather than a symlink; services that start at boot;
* ARMv8 binaries with a floor below webOS 4.5;
* the GLES version a native binary asks for, against the floor;
* ss4s backends shipped, against the floor;
* JS syntax and API level against the Chrome and Node versions of the floor;
* hosts and URLs found in the package, listed in the report;
* signatures of known ad, analytics and proxy or bandwidth-sharing SDKs;
* a heuristic for built-in IPTV, Xtream and tracker sources;
* screenshots: pinned to a commit, reachable, 16:9.

## Static, agent review

A separate workflow that runs after the lint. It checks what needs judgement:

* the idea, duplicates and groups;
* forks and rebrands;
* piracy or NSFW purpose;
* pool and anti-features;
* needless root and permissions;
* raw Luna calls instead of the platform's APIs;
* whether the description is honest about the app.

**Input.** The unpacked IPK and the source repository at the release tag. They are only read,
never executed.

**Output.** A findings JSON: for each finding the AGENTS.md section anchor, the evidence as
`file:line`, and a confidence. Our own wrapper validates it against a schema and stores it as an
artifact. The report job formats and escapes it the way it does the `check_compat` output.

**Containment.** The agent has read-only tools: read, grep, find and ls. It has no shell, no write
access and no web access. It has no GitHub token, and its network is limited to the model API. What
it produces is data and is never treated as instructions.

### Harness and models

The harness is [pi](https://github.com/earendil-works/pi) (MIT,
`@earendil-works/pi-coding-agent`), run as `pi --print --tools read,grep,find,ls`. With `--mode
json` it also gives a transcript, kept as an artifact. The models are metered non-Anthropic models
set up in pi's `models.json` as OpenAI-compatible providers, paid by the maintainer.

Pi has no permission system, no structured-output option and no turn limit, so the wrapper
supplies them: the read-only tool allowlist, a job timeout, a spend limit on the API key, and
JSON-schema validation of the result with one retry. The contract is "inputs directory in,
`findings.json` out", so the harness can be swapped without touching the rest.

## Runtime review

It runs on the maintainer's PC with the Beanjar boards on the LAN, not on GitHub runners: a
self-hosted runner on a public repository would run a fork's code on that machine.

A daemon polls for pull requests a maintainer has labelled `runtime-test`, later also `needs-fix`
pull requests that get new pushes. It takes only the package from the manifest. Per PR it runs:

1. **Scripted smoke test, per VM.** Install and launch; the first screen is not blank (screenshot
   and elements OCR); journal and PmLog crashes are found and LG crash reports saved; the mitm host
   list; init.d boot timing; reboot; uninstall with a before and after filesystem diff; reboot.
2. **Agent walkthrough**, as in the `test-submission` skill: one agent per VM, with test servers
   on the PC chosen by the app's category or group.
3. **Triage** against a list of known Beanjar limits, so emulator problems are not counted against
   the app.
4. **Report.** A matrix of releases and features, the problems with a few screenshots, the hosts
   contacted and the leftovers. Screenshots go in a secret gist, and the bot app posts the report.

The releases tested are the floor, the newest, and those in between as VMs allow.

## Rollout

Both pipelines produce drafts that a maintainer approves. Posting is switched to automatic one
pipeline at a time, once its drafts have proved reliable. The order:

1. the rules (AGENTS.md and the checklist);
2. the mechanical static checks;
3. the scripted runtime smoke test;
4. the agent static review;
5. the runtime daemon, the walkthrough and posting;
6. automatic posting.
