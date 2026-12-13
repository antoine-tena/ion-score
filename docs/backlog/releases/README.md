# Releases

Plan notes. The tickets below came from ion-repo on 2026-12-13 (table in ion-repo's
`docs/backlog/moved.md`). These themes were releases of ion-repo's plan that held only grid work: the
numbers are ion-repo's former ones, not versions of ion-score, and no ticket here is planned in a release
yet (`/repo:backlog plan`). "Below", "the next release" and the like refer to that former plan. The
ideas behind them: ion-repo's `docs/backlog/kiln-score-the-thesis.md`.

## Order of work

Decided 2026-12-13 from the tickets' `Touches` (each rule ticket now names its theme folder,
`rules/<theme>`). Until then everything touches `detectors.py`, so nothing runs in parallel.

1. **ion-score#T-01** (in progress, branch `feat/grid-from-ion-repo`): the grid arrives. Everything waits for it.
2. **ion-score#T-03**: the twelve files under 300 lines, `detectors.py`, `score.py` and `fix.py` first. After it, two rule tickets of different themes no longer meet in one file.
3. **The engine, one at a time** (they change how every rule is written): ion-score#T-16 (rules that test themselves), ion-score#T-23 (rules that say what they mean), ion-score#T-24 (syntax engine), ion-score#T-25 (mature tools as detectors), ion-score#T-31 (the number that can't lie).
4. **Themes, three at once at most, never two of the same `rules/<theme>`**, in this order of groups:
   - `ci-cd` (ion-score#T-40 then T-41, T-42, T-43, then the other CIs T-116, T-131), alongside `containers` (T-36 to T-39) and `supply-chain` (T-32 to T-34, T-100);
   - `code-standards` (T-26, T-27, T-50 to T-53, T-101 after T-24 and T-25), `tests` (T-21, T-44, T-45), `app-security` (T-28, T-29, T-48, T-49);
   - `api-typing`, `architecture`, `data-migrations`;
   - `background-tasks`, `concurrency`, `cache`, `performance`, `errors-logs`, `observability`;
   - `front-accessibility`, `operations`, `structure`, `docs-tracking`;
   - `personal-data`, `business-domain`, `git-versions`, `ai-assisted`.
   Within one theme, tickets go one after the other.
5. **Stack reads and their packs** (ion-score#T-108 to T-141, T-93 to T-97): each read before its pack, after the engine and after `ci-cd` for the CI ones. They add new theme folders: one stack at a time unless their folders differ.
6. **Cli, report and packaging tickets** (ion-score#T-117, T-132 to T-134, T-142 and the like): `cli`, `show`, `packaging`, disjoint from the rules, so they can run beside a rule ticket.

## Former ion-repo releases

### v0.5.11 · Rules that test themselves

Before the grid grows by hundreds of rules: each rule carries its examples, its rung and its message
per place, and `ion-score grid new`, `test`, `try` and `lint` make a rule in minutes.

Tickets: ion-score#T-16.

### v0.6.8 · Rules that say what they mean

Applicability as an expression, several ways to meet one practice, conditions across files, evidence
for passes, an honest `unknown`.

Tickets: ion-score#T-23.

### v0.6.9 · Code, not text: the syntax engine

Detectors match syntax trees (ast-grep); Django settings, `nuxt.config`, Dockerfiles and tsconfig
chains are read as they resolve; the false negatives found on 24 October close.

Tickets: ion-score#T-24.

### v0.6.12 · Code standards a linter proves

With ruff mapped (v0.6.10), the Python standards it already decides become rules at once, its safe
fixes their converters; shell scripts and encodings come with them.

Tickets: ion-score#T-26, ion-score#T-27.

### v0.6.13 · Secrets and the settings that leak

The secrets themselves, checksum-verified, and the production settings read as they resolve
(v0.6.9): cookies, headers, HTTPS, debug flags, keys in the front.

Tickets: ion-score#T-28, ion-score#T-29.

### v0.6.15 · A number that can't lie

Severity orders the gaps, critical findings cap the score at 49 once they are 99 % precise (decision
2), a maybe is never punished, an empty file earns nothing, a report can be verified.

Tickets: ion-score#T-31.

### v0.6.16 · Locks and installs you can trust

Every lockfile parsed, one practice checked in every ecosystem, every manifest folder covered by the
update bot, installs from the lock in CI and in images.

Tickets: ion-score#T-32.

### v0.6.17 · Nothing runs that you didn't pin

Install scripts off, one index, tools and hooks pinned, downloads checked, no token in a committed
`.npmrc`, no binary in the tree, an SBOM per release.

Tickets: ion-score#T-33, ion-score#T-34.

### v0.6.18 · What is on its way out, and when it breaks

The calendar of what ends (runtimes, frameworks, runners, model IDs), the `hold` rules that detect
what is leaving, the converters that move it.

Tickets: ion-score#T-35.

### v0.6.19 · Containers built right

Dockerfiles read stage by stage (v0.6.9): the final user, multi-stage builds, secrets at build time,
exec form, images by tag and digest everywhere.

Tickets: ion-score#T-36, ion-score#T-37.

### v0.6.20 · Compose files for a small server

What a VPS running compose needs: no engine socket, databases on localhost, logs rotated, limits and
restarts, secrets out of the file, images scanned and signed.

Tickets: ion-score#T-38, ion-score#T-39.

### v0.6.21 · One CI model, any workflow

Jobs, steps, triggers and permissions extracted once; `make test` resolved into what it runs; zizmor
and actionlint as detectors; the scored CI rules read from that model.

Tickets: ion-score#T-40, ion-score#T-41.

### v0.6.22 · Fast and safe pipelines

Concurrency, caches and retention, supported runners, secrets through `env:`, reusable workflows
pinned, provenance on what ships, the same CI on a laptop.

Tickets: ion-score#T-42, ion-score#T-43.

### v0.6.27 · The score explained like a senior engineer would

The denominator, the weakest themes, the effort to 100 in session hours, a verdict in plain words,
`--explain` with this repo's numbers.

Tickets: ion-score#T-46.

### v0.6.28 · A report you can share

Every format a CI or a tool reads, a one-file HTML report, links to each rule's page and to the line
on the forge, nothing personal left in it.

Tickets: ion-score#T-47.

### v0.6.29 · Code that can be attacked

Injection, unsafe deserialization, weak crypto, open redirects, SSRF and the rest, with taint
followed inside a function.

Tickets: ion-score#T-48, ion-score#T-49.

### v0.6.30 · Sizes and names, measured in any language

A metrics pass for every language feeds the size and complexity ratchets; names, cases and
misspellings judged from symbol tables.

Tickets: ion-score#T-50, ion-score#T-51.

### v0.6.31 · Code standards from the syntax tree

What a regex can't tell: modern Vue, explicit imports, floating promises, debug prints, TODOs
without a ticket, barrel files, with oxlint or Biome where they decide.

Tickets: ion-score#T-52, ion-score#T-53.

### v0.6.32 · API, contracts and typing

The schema committed and checked for breaking changes, front types generated from it, typing read
through its inheritance and counted as ratchets.

Tickets: ion-score#T-54, ion-score#T-55, ion-score#T-56.

### v0.6.33 · Architecture you can see

An import graph per language: cycles, layers, sealed domains, god modules, files that always change
together.

Tickets: ion-score#T-57, ion-score#T-58, ion-score#T-59.

### v0.6.34 · Data and migrations

Migrations reversible, safe on a live table, linted in CI, run on the production engine; dumps out
of git; invariants held by the database.

Tickets: ion-score#T-60, ion-score#T-61.

### v0.6.35 · Background tasks and concurrency

Tasks that retry, time out, take IDs and run outside the request; increments and locks that survive
two requests at once; Celery's settings made exact.

Tickets: ion-score#T-62, ion-score#T-63, ion-score#T-64.

### v0.6.36 · Fast back ends: caches and queries

Real cache backends with timeouts and invalidation, N+1 queries and missing indexes found, latency
budgets kept in the repo.

Tickets: ion-score#T-65, ion-score#T-66.

### v0.6.37 · Errors and logs you can follow

Structured logs to stdout, no secret in them and no stack trace shown, errors tracked with their
release, a request ID and traces from the front to the back.

Tickets: ion-score#T-67, ion-score#T-68.

### v0.6.38 · An accessible front, in every language

Labels, alt texts, focus, contrast and motion checked in templates and by axe; the European
Accessibility Act's profile; every locale complete.

Tickets: ion-score#T-69, ion-score#T-70.

### v0.6.39 · A fast, SSR-safe front

Hydration and SSR safety, keys and loading states handled, bundle and image budgets, scripts and
fonts that don't block, SEO basics.

Tickets: ion-score#T-71, ion-score#T-72.

### v0.6.40 · Deploys you can undo

Services and hosts read from every deploy config; health probes that exist, config that fails fast,
OIDC instead of keys, rollbacks, certificates renewed.

Tickets: ion-score#T-73, ion-score#T-74.

### v0.6.41 · Production watched, backups restored

A runbook whose commands exist, backups with a restore job, uptime and cron checks, alerts on
symptoms, metrics kept private.

Tickets: ion-score#T-75, ion-score#T-76.

### v0.6.42 · A tree anyone can find their way in

No build output or artefact committed, a complete `.gitignore`, one config per tool, paths every OS
accepts, small folders.

Tickets: ion-score#T-77, ion-score#T-78.

### v0.6.43 · Docs that tell the truth

Every path, command and link that the README and CLAUDE.md name exists; the map lists every folder;
docs that name what is gone are found.

Tickets: ion-score#T-79, ion-score#T-80.

### v0.6.44 · Set up in one command

One bootstrap command, tasks named in one place, fast commit hooks, tool versions pinned as in CI,
editor settings shared.

Tickets: ion-score#T-81.

### v0.6.45 · Personal data, the GDPR way

Personal fields found in the models and kept out of logs, URLs, fixtures and model calls; the
inventory and the subprocessors written by script; retention and deletion.

Tickets: ion-score#T-82, ion-score#T-83.

### v0.6.46 · Money, time, accounts and mail

Amounts in the smallest unit with their currency, dates in UTC, webhooks verified, cards never on
the server, passkeys and rate limits, bulk mail that can be unsubscribed from.

Tickets: ion-score#T-84, ion-score#T-85.

### v0.6.47 · History: what every clone carries

Secrets once committed, heavy blobs, locks drifting from their manifests, each blob read once and
cached; hotspots open the roadmap.

Tickets: ion-score#T-86.

### v0.6.48 · History: how the repo is worked

Commit sizes and messages, merges and branch names, releases and their notes, fixes that come with a
test, all read from history.

Tickets: ion-score#T-87, ion-score#T-88.

### v0.6.49 · The forge's settings, read

Through the `gh` already logged in: token permissions, secrets' ages, environments, required checks,
alerts left open, update pull requests ignored.

Tickets: ion-score#T-89, ion-score#T-90.

### v0.6.50 · What you depend on, checked at the registry

Real vulnerabilities in the locked versions, malicious and abandoned packages, typosquats, the
provenance of what is published, dependencies' licences, a health card for a new one.

Tickets: ion-score#T-91.

### v0.6.54 · Never a crash, whatever the repo

Static by default, hardened parsers, linear-time regexes, fuzzed trees, symlinks, untracked and
ignored files handled; zero crashes on the corpus at each candidate.

Tickets: ion-score#T-92.

### v0.6.55 · Python beyond Django

FastAPI, Flask, SQLAlchemy and every packaging tool read; a new stack's rules count only once ten
corpus repos of it were checked.

Tickets: ion-score#T-93.

### v0.6.56 · JavaScript beyond Nuxt: the fronts

Every JS framework and package manager read; Next.js, React, React Router, Angular, Vue without
Nuxt, Svelte and Astro each with its pack, Electron and Tauri locked down.

Tickets: ion-score#T-94, ion-score#T-95.

### v0.6.57 · JavaScript beyond Nuxt: the Node back ends

Express, Fastify, NestJS and Hono, the most used back ends after Django's peers, each with its own
release's worth of rules rather than a share of the fronts' (framework coverage review of 26 October
2026).

Tickets: ion-score#T-136.

### v0.6.58 · Data science repos

The first outside issues came from data repos: notebooks without outputs or secrets, data out of
git, seeds and environments locked, models loaded safely.

Tickets: ion-score#T-96, ion-score#T-97.

### v0.6.59 · Open source done right

A licence that says the same everywhere, notices kept, contributing, conduct and security policies,
issue forms, sponsors, the OpenSSF badge.

Tickets: ion-score#T-98, ion-score#T-99.

### v0.6.60 · Libraries and CLIs that publish cleanly

Trusted publishing with attestations, complete metadata, one version source, typed exports, packages
that hold what they should and nothing else.

Tickets: ion-score#T-100, ion-score#T-101.

### v0.6.61 · Infrastructure as code

Terraform and OpenTofu, Kubernetes and Helm, Ansible: state out of git, versions pinned, buckets
private, pods restricted.

Tickets: ion-score#T-102, ion-score#T-103.

### v0.6.63 · GitLab too

Universities and companies often run GitLab: its CI read like GitHub's, its settings through `glab`,
its merge request widget fed.

Tickets: ion-score#T-104.

### v0.7.1 · Compliance views

What a company has to show: Scorecard, ASVS, SLSA, CIS, WCAG, the Cyber Resilience Act and the
Accessibility Act, each control covered or honestly listed as not checkable.

Tickets: ion-score#T-106.

### v0.7.2 · Delivery measured, the organisation's settings read

DORA's four keys from the forge, the bus factor and knowledge islands, two-factor authentication and
base permissions, for organisation profiles.

Tickets: ion-score#T-107.

### v0.7.4 · Java and Kotlin repos, read

The road to v0.8.0: every common stack scored and fixed by script as Django is at v0.5.0, stack by
stack (decision 1) in the order the corpus measures (B01; until it does, the order of the 2025
surveys, Stack Overflow's and GitHub's Octoverse). Two releases a stack, about what Django and Nuxt
each took once the engine is set aside: first what its repos are made of, read, so that the rules
spanning stacks see it; then its pack, counted once ten corpus repos of it were checked (B24). Each
stack's rules are written from the corpus when its turn comes. First Java and Kotlin: Maven and
Gradle read with their wrappers, Spring Boot, Quarkus and Micronaut recognised: ion-repo's own frozen
Java template held to its stack's rules at last.

Tickets: ion-score#T-110.

### v0.7.5 · The Java and Kotlin pack

A supported LTS, a verified wrapper, locked dependencies and a bug finder in the build, then Spring
Boot's own rules, counted once ten corpus repos of Java and Kotlin were checked (B24).

Tickets: ion-score#T-111, ion-score#T-137.

### v0.7.6 · C# and .NET repos, read

Projects, solutions and central package management read, with nullable references and the supported
.NET lines.

Tickets: ion-score#T-122.

### v0.7.7 · The C# pack

NuGetAudit, lock files, warnings as errors and a pinned SDK, then the rules of ASP.NET Core and
Blazor, counted once ten corpus repos of C# were checked (B24).

Tickets: ion-score#T-123, ion-score#T-138.

### v0.7.8 · PHP repos, read

Composer, Laravel, Symfony and WordPress read, with their analysers, formatters, tests and auditor.

Tickets: ion-score#T-112.

### v0.7.9 · The PHP pack

Strict types, `composer audit` in CI, a supported PHP and no `phpinfo()` left, then the rules of
Laravel, Symfony and WordPress, counted once ten corpus repos of PHP were checked (B24).

Tickets: ion-score#T-113, ion-score#T-139.

### v0.7.10 · C and C++ repos, read

CMake, Meson, Bazel, Conan and vcpkg read, with clang-format, clang-tidy, sanitizers and fuzzing.

Tickets: ion-score#T-127.

### v0.7.11 · The C and C++ pack

Warnings as errors, sanitizers in CI, clang-tidy, fuzzing for parsers and managed dependencies,
counted once ten corpus repos of C and C++ were checked (B24).

Tickets: ion-score#T-128.

### v0.7.12 · Go repos, read

go.mod, go.sum and the toolchain read, with golangci-lint, govulncheck, race tests and wrapped
errors, `go.sum` held to the rules that span stacks.

Tickets: ion-score#T-108.

### v0.7.13 · The Go pack

Go's own rules with their examples and converters, from a tidy `go.mod` to no `panic` in a library,
counted once ten corpus repos of Go were checked (B24).

Tickets: ion-score#T-109.

### v0.7.14 · Rust repos, read

Cargo, clippy, the edition and `unsafe` read, `Cargo.lock` held to the rules that span stacks.

Tickets: ion-score#T-120.

### v0.7.15 · The Rust pack

Rust's own rules, from clippy with warnings as errors to a declared MSRV, counted once ten corpus
repos of Rust were checked (B24).

Tickets: ion-score#T-121.

### v0.7.16 · Ruby repos, read

Bundler and Rails read, with RuboCop, Sorbet or RBS, RSpec or Minitest and bundler-audit.

Tickets: ion-score#T-124.

### v0.7.17 · The Ruby pack

Brakeman and bundler-audit in CI, RuboCop configured, a supported Ruby and no `permit!`, counted
once ten corpus repos of Ruby were checked (B24).

Tickets: ion-score#T-125.

### v0.7.18 · iOS, Android and Flutter repos, read

SwiftPM, CocoaPods, the Android manifest and Flutter's pubspec read; App Transport Security and
exported components checked.

Tickets: ion-score#T-114.

### v0.7.19 · The mobile pack

What the stores require and what an app bundle gives away: the privacy manifest, the target SDK, no
server secret in the app, signing keys out of git, counted once ten corpus repos of apps were
checked (B24).

Tickets: ion-score#T-115.

### v0.7.20 · Game repos, read and packed

Unity, Godot, Unreal and Roblox repos read on top of the C# and C++ packs, with Lua and Luau: the
engine's version pinned, assets in Git LFS, caches and builds out of git, no store or signing
credential committed.

Tickets: ion-score#T-140.

### v0.7.21 · R repos, read and packed

R packages and analyses read and packed in one release: DESCRIPTION and renv, lintr, testthat and R
CMD check, beyond the notebooks the data science release (v0.6.58) reads.

Tickets: ion-score#T-141.

### v0.7.22 · Elixir repos, read and packed

A smaller ecosystem, read and packed in one release: mix and Phoenix, with Credo, Dialyzer, Sobelow
and mix_audit as its rules.

Tickets: ion-score#T-126.

### v0.8.0 · Every common stack scored

Milestone decided by antoine (25 October 2026), reached here: every common stack scored and fixed by
script before the format freezes. The rarer languages come as data packs that the community packs of
v1.0.0 will extend; then the gate, the corpus re-scored and each stack among those that make 95 % of
its repos shown at the level of Django at v0.5.0.

Tickets: ion-score#T-129, ion-score#T-130.

### v0.8.1 · The CIs used most after GitHub's and GitLab's

The road to v0.9.0: any CI, any machine, any size, the last before the format freezes. First the CIs
used most after GitHub's and GitLab's (v0.6.63), read into the CI model of v0.6.21 with their
pinning and their untrusted text (appendix B).

Tickets: ion-score#T-116.

### v0.8.2 · Every other CI

Jenkins, Buildkite, Woodpecker, the clouds' own CIs, Tekton and the rest, read the same way.

Tickets: ion-score#T-131.

### v0.8.3 · Every machine, every network

macOS and WSL tested beside Linux, ARM64 and musl, air-gapped and corporate networks; native Windows
only if ion-repo#T-94 reopens.

Tickets: ion-score#T-132.

### v0.8.4 · No Python needed

A single signed binary, `npx ion-score grade` for JavaScript machines, and the score in a browser if
the forges allow it; a language server only if ion-repo#T-117 reopens.

Tickets: ion-score#T-133.

### v0.8.5 · Monorepos and big trees

Monorepo tools' project graphs read for components and their links (ion-repo#T-86 staying declined for
generating them), rules run in parallel, and a time budget that says what it left out.

Tickets: ion-score#T-117.

### v0.8.6 · A million files

Sampling with a stated margin, Rust only where a profile points, then the speed published as uv and
ruff publish theirs.

Tickets: ion-score#T-134.

### v0.9.0 · Any CI, any machine, any size

Milestone decided by antoine (25 October 2026), reached here, the last before the format freezes:
the bar of v1.0.0 run as a matrix in ion-score's own CI, on GitHub's, GitLab's and one more CI, Linux,
macOS and WSL, x86-64 and ARM64, a monorepo and a million files, each scored within its budget.

Tickets: ion-score#T-135.

### v0.9.1 · Does the score mean anything? Measured, on every stack

The last proof before the stability promise, now that every stack is scored: ten senior engineers'
ranking against ion-score's, the score against public repos' incidents, readability against tokens, each
published whatever it says.

Tickets: ion-score#T-118.
