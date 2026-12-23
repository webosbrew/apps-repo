Title: Anti-features
URL: anti-features
save_as: anti-features.html
status: hidden
Template: anti-features
Description: What the anti-features flagged on homebrew apps for LG webOS TVs mean.

An app's pool says whether its source code is public: `main` for open source and source-available code, `non-free` for closed source. Anti-features flag other things you may want to know before installing an app, such as a closed service it depends on, or data you must supply yourself. Each one an app carries is shown on its page with the reason it applies.

Anti-features are information, not a verdict on whether an app is worth using. They follow [F-Droid's Anti-Features](https://f-droid.org/docs/Anti-Features/), and share their names where they mean the same thing.

The JSON API lists them in [/api/anti-features.json](/api/anti-features.json), and each app's `antiFeatures` maps their keys to the reasons. App developers flag them with `antiFeatures` in the app's package file, as described in the [repository's README](https://github.com/webosbrew/apps-repo#add-your-application).
