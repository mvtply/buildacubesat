# Contributing to bac-hardware

Thanks for contributing to Build a CubeSat. Open an issue before larger changes so the direction can be agreed first; small fixes can go straight to a pull request against `main`. The conventions every BAC repository follows are in the [BAC Project & Tooling Guide](https://github.com/buildacubesat/bac-design/blob/main/guides/bac-project-and-tooling-guide.md).

## 1. Workflow

Contributions to the BAC hardware are welcome, and so is feedback on how these PCBs could be improved.

### Fixes & Improvements to Existing Designs

If you're fixing a bug, optimizing an existing design or making an incremental improvement:

1. Fork this repository and create a branch in your fork (`git switch -c feature/your-feature-name`).
2. Make the change in KiCad 10 and run ERC and DRC before you commit.
3. Commit with a sign-off (`git commit -s`, see 2.) and push the branch to your fork (`git push origin feature/your-feature-name`).
4. Open a pull request against `main` with a clear description of the change. Keep it focused – one fix or improvement per pull request.

Pull requests are merged with a merge commit, never squashed. Naming, versioning and status labels follow the Project & Tooling Guide linked above.

### New Designs & Community Contributions

If you're designing something new – a module, testing jig, expansion board or accessory – create your own repository (on Codeberg, GitHub or another platform) and share the link in the community discussions or in an issue. If your project is relevant to the community, I will gladly reference it in the docs. This keeps the core project focused while leaving room for community-driven work.

## 2. Developer Certificate of Origin

BAC asks for no contributor license agreement. Instead, every commit is signed off under the [Developer Certificate of Origin](https://developercertificate.org/) (DCO): by signing off you certify that you wrote the change, or otherwise have the right to submit it under this repository's license, and that the contribution and your sign-off are kept on public record.

Sign off each commit:

```sh
git commit -s
```

This adds a line such as `Signed-off-by: Ada Lovelace <ada@example.org>` from your `user.name` and `user.email`. The address has to match the commit's author address. Signing off is not the same as signing a commit with a GPG or SSH key – it needs no key.

- You keep the copyright in your contribution.
- Your contribution is licensed under the license of the design you change, CERN-OHL-S-2.0 (see `LICENSE`) – the same license everyone receives it under. Nothing is relicensed, and there is nothing else to sign.
- A check on every pull request fails if a commit has no sign-off matching its author. To sign off a branch you already pushed, run `git rebase --signoff <base>` with the branch you opened the pull request against (for example `upstream/main`), then `git push --force-with-lease`. For the last commit alone, `git commit --amend -s --no-edit` is enough.

## 3. Code of Conduct

Everyone in BAC's spaces follows the [BAC Code of Conduct](https://bac.page/conduct). Report a possible violation to conduct@buildacubesat.space.
