# Contributing to Build a CubeSat

Thanks for your interest in contributing to Build a CubeSat (BAC)!
This project includes flight-relevant software and hardware, so we follow a structured workflow to keep development safe, traceable, and reviewable.

---

## Development Workflow

### 1. Fork the Repository

If you do not have write access:

1. Fork the repository to your own Codeberg account.
2. Clone your fork locally:

   git clone git@codeberg.org:<your-username>/bac-software.git
   cd bac-software

3. Add the upstream repository:

   git remote add upstream git@codeberg.org:buildacubesat-project/bac-software.git

---

### 2. Create a Feature Branch

All changes must be made in a branch – never directly in `main`.

Create a descriptive branch name:

   git checkout -b feature/short-description

Examples:
- feature/fsw-architecture
- fix/can-heartbeat-timeout
- docs/protocol-trade-study-update

Commit regularly with meaningful messages.

---

### 3. Open a Pull Request (PR)

When your work is ready:

1. Push your branch to your fork:

   git push -u origin feature/short-description

2. Open a Pull Request targeting:

   buildacubesat-project/bac-software:main

In your PR description, clearly explain:

- What this change introduces
- Why it is needed
- Any architectural decisions involved
- Whether this is documentation, refactoring, or functional code

All contributions – including those from collaborators – are merged via PR.

---

## Branch Policy

- The `main` branch is protected.
- Direct pushes to `main` are not allowed.
- All changes must go through Pull Requests.
- PRs may receive review feedback before merging.

This ensures traceability and protects the flight software baseline.

---

## Collaboration Model

### New Contributors

- Work via fork + feature branch.
- Submit Pull Requests for review.
- Participate in discussion and revision as needed.

### Collaborators (Write Access)

- May create feature branches directly in the primary repository.
- Still open Pull Requests into `main`.
- Forks are optional but not required.

Write access does not bypass the PR workflow.

---

## Commit Guidelines

- Keep commits focused and atomic.
- Use clear, descriptive commit messages.
- Avoid mixing unrelated changes in a single PR.
- Large architectural changes should be discussed before implementation.

---

## Developer Certificate of Origin

BAC asks for no contributor license agreement. Instead, every commit is signed off under the [Developer Certificate of Origin](https://developercertificate.org/) (DCO): by signing off you certify that you wrote the change, or otherwise have the right to submit it under this repository's license, and that the contribution and your sign-off are kept on public record.

Sign off each commit:

```sh
git commit -s
```

This adds a line such as `Signed-off-by: Ada Lovelace <ada@example.org>` from your `user.name` and `user.email`. The address has to match the commit's author address. Signing off is not the same as signing a commit with a GPG or SSH key – it needs no key.

- You keep the copyright in your contribution.
- Your contribution is licensed under the license of the file you change – Apache-2.0 for code, CC BY-SA 4.0 for the engineering documents in `small-node/docs/` and `large-node/docs/` (see `REUSE.toml`) – the same license everyone receives it under. Nothing is relicensed, and there is nothing else to sign.
- A check on every pull request fails if a commit has no sign-off matching its author. To sign off a branch you already pushed:

  ```sh
  git rebase --signoff upstream/main
  git push --force-with-lease
  ```

  For the last commit alone, `git commit --amend -s --no-edit` is enough.

---

## Code & Documentation Standards

- Keep documentation consistent with existing structure.
- Avoid speculative architecture without implementation intent.
- Clearly distinguish between requirements, proposals, and decisions.
- Where applicable, reference relevant hardware or protocol documents.
- A new F Prime telemetry channel goes into a packet of `large-node/fprime/BacSbc/Top/BacSbcPackets.fppi`, or into its omitted list: FPP refuses a channel that is in neither. A packet id keeps its layout for good, since the ground decodes a packet by its id, so a changed layout takes a new id.
- A pull request that changes BAC-SBC-SDD-001 adds its history row as `large-node/docs/sdd-history/<branch>.md` and leaves the header and the history table alone; the batch docs pull request folds the rows in merge order and sets the version.

---

## Naming Conventions

The software stack is called **Rocinante** (**Roci** after first mention).

- New C code uses the lowercase `roci_` prefix (functions, types, files),
  and new Kconfig symbols use `CONFIG_ROCI_*`.
- New F Prime components live in the `Roci` namespace.
- Existing `bac_*` / `CONFIG_BAC_*` / `BacSbc` code keeps its prefix for
  now; retrofitting it is a separate, non-blocking pass (see #105).
- In docs and prose, write "Rocinante" on first mention and "Roci"
  thereafter.

---

## Code of Conduct

Everyone in BAC's spaces follows the [BAC Code of Conduct](https://bac.page/conduct). Report a possible violation to conduct@buildacubesat.space.

---

## Questions & Discussion

If unsure about direction or scope:

- Open an issue first.
- Discuss major architectural changes before implementation.
- Keep discussion technical and solution-focused.

---

Thank you for contributing to Build a CubeSat.
Ad Astra.
