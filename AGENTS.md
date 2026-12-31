# Instructions for coding agents

This repository combines four Build a CubeSat repositories, one per folder. See [README.md](README.md) for the sources.

## Install Git LFS before you open large files

CAD models (`.FCStd`, and the `.step` files in `bac-hardware`) and the PDFs and images in `bac-docs` are stored in Git LFS. Without Git LFS, each of them is a small text file that starts with `version https://git-lfs.github.com/spec/v1`.

Before you open, convert, or edit any of these files:

1. Check for Git LFS with `git lfs version`. If it is missing, install it:
   - macOS: `brew install git-lfs`
   - Debian or Ubuntu: `sudo apt-get install git-lfs`
   - Other systems: https://git-lfs.com
2. From the repository root, turn it on for this clone and download the files:

   ```sh
   git lfs install --local
   git lfs pull
   ```

   To download only one folder, use `git lfs pull --include="bac-hardware/**"`.
3. Run `git lfs ls-files`. A `*` after the hash means that the file is downloaded, and a `-` means that it is still a pointer.

If you cannot install Git LFS or download the files, say so. Do not treat a pointer file as the real content, and do not overwrite it.

Before you commit a new or changed large file, check that `git lfs status` lists it as LFS. The LFS patterns are in the `.gitattributes` file of each folder.

## Get F Prime before you build the large-node software

`bac-software` uses NASA's F Prime as a Git submodule. From the repository root, run:

```sh
git submodule update --init --recursive
```

The top-level `.gitmodules` file is the one that Git reads. `bac-software/.gitmodules` is kept from the original repository and has no effect here.
