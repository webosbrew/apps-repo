# Central Repository for webOS Homebrew Project

## Submit Your Application

Before submitting your application, please make sure it complies following basic rules:

1. **NO AI SLOP**. Applications made primarily by AI and submitted without meaningful human development,
   testing, and review will be rejected. AI tools may be used, but the submitter is responsible for the code and
   must disclose that use in the pull request.
2. **NO PIRACY**. We refuse to endorse or host any kind of information related to piracy, as well as breaking DRM
   protected content and applications. For IPTV services **only legal IPTV services are allowed**.
3. Be considerate to users' TV. It's not a cheap toy, so try your best not breaking it.
4. If you are making a port to existing applications, please make sure that you are following the original project's
   open source license.
5. Submit **one new app per pull request**, so each is reviewed and decided on its own. An app and its
   companion package count as one.

To submit your application to this central repository, refer to following steps:

### Fork This Repository

TODO: Submit without GitHub

### Add Your Application

Create a file named `your-package-name.yml` in `packages`. Example:

```yaml
# Display name of your application
title: Homebrew Channel
# Publicly accessible HTTP/HTTPS URL, or data uri to icon image.
iconUri: https://raw.githubusercontent.com/webosbrew/webos-homebrew-channel/main/assets/icon160.png
# Publicly accessible manifest file of your application
manifestUrl: https://github.com/webosbrew/webos-homebrew-channel/releases/latest/download/org.webosbrew.hbchannel.manifest.json
# Category for your application
category: system
# Optional: if your app is one of several clients or forks of the same thing, the group it
# belongs to in conf/groups.yml (for example `jellyfin`). Its members must share a category.
# group: jellyfin
# The pool is about the code's licence: main if the source is publicly available (open source,
# or source-available such as CC BY-NC), otherwise non-free. Other concerns go in antiFeatures.
pool: main
# Long description for your application, in Markdown format
description: |
  Description in markdown format
# Suggested: screenshots shown at the top of the app's page, in order. Each is a publicly
# accessible HTTPS URL to the full-size image, optionally with a caption, which becomes the
# image's alt text and tooltip rather than visible text. Leaving this out is a lint warning,
# not an error.
screenshots:
  - https://example.com/main.png
  - url: https://example.com/player.png
    caption: Playback
# Optional: anti-features of your application, each with a one-line reason, such as a closed
# service it depends on. The keys are listed on https://repo.webosbrew.org/anti-features
# antiFeatures:
#   NonFreeNet: Streams from example.com, a closed service.
# Sponsor information, like .github/FUNDING.yml
funding:
  github: [ your-name ]
```

### Submit a Pull Request

We'll be reviewing and testing your application, then merge it to our main branch. Then your application will be
available to download by other users shortly.

## Report an Inappropriate Application

If you find any application listed is not appropriate according to rule above,
please [submit an issue](https://github.com/webosbrew/apps-repo/issues/new).

## Self-Host a Repository

TODO: Make this repo configurable

## Related Resources

* [webOS Homebrew Channel](https://github.com/webosbrew/webos-homebrew-channel)
* [Documentation](https://github.com/webosbrew/docs)
* [Unofficial webOS NDK](https://github.com/openlgtv/buildroot-nc4/)
* [Unofficial webOS NDK (Legacy)](https://github.com/webosbrew/meta-lg-webos-ndk)
* [openlgtv Project](https://openlgtv.github.io/)
