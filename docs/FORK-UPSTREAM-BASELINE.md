# This fork's upstream baseline

The December 2026 maintenance update brings `main` forward from the historical
0.9.0 snapshot to upstream ToneCommand1.6.10 at
`887a54ed6153a454b278bcfbdcc6b5e60227712b`, retaining its public ancestry.
It does not replace the broader unofficial FX3 development snapshot with a
new release, nor claim that every Axe-Fx III function is supported in main.

The application source matches that upstream baseline. Fork-specific
operational differences are a repository condition on the website publisher
and an explicit macOS26 ARM runner label instead of the current equivalent
`macos-latest` alias. Only `monzta1/ToneCommand` may run the job that deploys
tonecommand.com. All Mac test groups and their required shared gate remain
enabled. Selecting a supported image does not establish that it actually ran;
CI evidence must independently show successful execution.
Normal fork CI must pass before maintenance merges.
Creating this baseline does not publish a new app bundle or move release tags.

Broader FX3 development and test packages remain separate. Use the branch or
release named in the applicable test guide; do not assume main contains all
experimental preset writing, NAM or controller work. The
[FX3 tracking thread](https://github.com/Axelman8/ToneCommand/issues/2) records
the focused contributions and their verification boundaries.

Repository synchronization is not a local application upgrade. It does not
switch an existing checkout, change saved accounts/providers, widen allowed
slots, install firmware or access the Fractal. Existing integration branches,
test packages, releases and private local settings are retained.

Future upstream updates should use a normal synchronization PR with CI and
merge ancestry preserved. No scheduled updater is installed by this change.
