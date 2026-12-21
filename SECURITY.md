# Security policy

This repository is a guide plus a benchmark harness that runs inside GitHub Actions. The website is static and has no accounts, forms that send data, or third party scripts.

## Reporting a problem

If you find a security problem, for example a way for the benchmark workflow to run untrusted code with write access, or a config recommendation that opens a server to an exploit, please report it privately through **[GitHub private vulnerability reporting](https://github.com/Claniel/minecraft-server-optimization/security/advisories/new)** instead of opening a public issue.

Please include what you found, how to reproduce it and what an attacker could do with it.

## Scope

- The workflows in `.github/workflows/`
- The harness in `bench/` (it must only ever start and connect to a server on `127.0.0.1` inside the runner)
- The site generator in `tools/` and the scripts in `site/assets/`
- Advice in the guide that would weaken a server's security

Problems in Paper, Purpur, Leaf, Spigot or any plugin belong to those projects.
