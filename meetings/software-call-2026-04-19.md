# Flight Software Meeting Notes 2026-04-19

**Attendees:**
Manuel, Nate

## Summary

Nate and Aychar have set up the self-hosted CI runner on the Texas State Mac Mini and it's happily running builds. As Aychar elaborated in [#30](https://codeberg.org/buildacubesat-project/bac-software/pulls/30), the CI workflow has been set up so that it:

- runs on every PR commit and on pushes to main
- builds both boards across all test modes
- uses a shared cached Zephyr workspace (west) to speed up builds
- runs static analysis via the existing pre-commit hooks to keep checks consistent

The setup is designed to be extensible, and can support more advanced automated testing in the future if the project decides to add it.

Nate shared a link so Manuel can learn a bit more about the [practical test pyramid](https://martinfowler.com/articles/practical-test-pyramid.html).

Manuel has mainly been working on EPS v2. He did collect a few more thoughts about onboarding and documentation in general which he will share in [#1](https://codeberg.org/buildacubesat-project/bac-docs/issues/1).

Manuel plans to make multiple videos about flight software dev, but outline drafts are yet to be written (finishing the Dev Kit hardware takes priority). They agreed that covering the CI aspects would be interesting and they will ask Micheal if he would be available to talk a little about that. Both agree that there is no rush on that.

## Next meeting

**Sunday 2026-05-03, 17:00 UTC**