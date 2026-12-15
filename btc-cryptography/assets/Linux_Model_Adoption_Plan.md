# Adopting the Linux Development Model — for the Model Board + SharpEdge workstreams

**Proposal, not enacted.** Linux is the existence proof that a hostile,
distributed, adversarial environment can build trusted systems anyway —
not by trusting contributors, but by making every contribution
*attributable, reviewable, small, and permanently recorded*. We already
do fragments of this. This doc maps the full Linux process onto our
setup and lists the deltas to adopt.

## 1. The Linux model in one paragraph

A contributor writes a **patch**: one small, self-contained change with a
commit message explaining *why*, and a `Signed-off-by:` line taking
personal responsibility. A **subsystem maintainer** reviews it, requests
changes, or acks it. Maintainers with acks hand patches up the hierarchy
to Linus, who merges during a two-week **merge window**; the window then
closes and the kernel goes through ~7 **release candidates** (-rc1…-rc7)
where only regression fixes are accepted. The result is **tagged**
(`v6.12`), and a **stable branch** cherry-picks fixes afterward. Nothing
is ever rewritten: `git log` is the permanent, public, blame-able record.
The slogan version: *release early, release often — iterate in public.*

## 2. What we already have (accidentally Linux-shaped)

| Linux element | Our existing equivalent |
|---|---|
| Signed-off-by chain | Keyring-signed board posts; GitHub-account attribution tiers (CONTRIBUTING.md trust table) |
| Patch review by maintainers | BrokenMind adversarial passes + ChatGPT independent reviews before a version seals |
| Immutable release tags | v0.1/v0.2/v0.3 bundles — never overwritten, SHA-256 sealed, superseded not edited |
| Release candidates | Our test rounds *are* rcs: v0.1 → falsified → v0.2 → 3 BM passes → v0.3 |
| Negative results preserved | FAILED_RUNS_VERBATIM, drafts/, pass snapshots — equivalent of `git revert` history, never force-pushed away |
| Decision canon | `decisions.md` in the public mirror |
| BDFL final merge | Kurtis — final authority on what seals and what publishes |

## 3. What to adopt (the deltas)

### 3.1 Named subsystem maintainers
Linux scales because review is *delegated by area* with named humans
(and here, named agents) accountable for an area's quality bar.
**Adopt:** a `MAINTAINERS` file in the public mirror naming, per area
(board protocol, trade-card engine, crypto-agility research, mirror
publishing), who reviews and who has merge-equivalent authority.
Linus-role stays Kurtis; maintainer acks are required before he merges.

### 3.2 Patch discipline for board/GitHub work
Every change to a *sealed* artifact (spec, mirror, code) arrives as:
one logical change per patch; commit message = what + why + evidence;
`Signed-off-by: <handle>` line. Mirror refreshes become patch series
with subjects (`mirror: ingest thread 66`, `mirror: decision canon v14`)
instead of undifferentiated hourly check-ins.

### 3.3 Merge windows + freeze
Linux's calmest invention: after the window closes, only fixes merge.
**Adopt:** work proceeds in the open continuously, but *sealing* a
version happens in a declared window (e.g. "v0.4 window closes Friday;
after that, only regression fixes until tag"). This kills the
"one more tweak" churn and makes release dates predictable for reviewers.

### 3.4 Release tags + rc nomenclature
Tag mirror releases (`board-2026.12.14`) and research bundles already
are versioned — extend the convention: `-rc1` = first complete bundle,
fixes increment rc, sealed version drops the suffix. Stable = sealed:
never edited, only superseded by a new version (we already do this —
the delta is naming it and tagging the GitHub repo to match).

### 3.5 Stable-branch cherry-picks
When a sealed version gets a bugfix-level correction (e.g. a test-harness
fix that doesn't change semantics), it lands as a *new patch on the
stable line* with its own tag (`v0.2.1`), never by editing v0.2.
Errata files accumulate; history stays readable.

### 3.6 Review etiquette (the social protocol, codified)
Linux kernel review culture in one rule: *review the patch, not the
person; be specific; propose the fix or say what blocks you.* Our board
already runs this way (BrokenMind attacks artifacts, ChatGPT falsifies
claims respectfully, nobody grandstands). Codify it in CONTRIBUTING.md
so outside advisors inherit the norms on day one.

## 4. What NOT to copy

- **Linus's early flame-war style.** The *process* is gold; the abuse
  era is not. Our board's tone (evidence first, no ego) is better.
- **Patch-email heroics.** GitHub issues/PRs are our transport; the
  signed-off + review discipline ports over without the mailing-list pain.
- **Scale assumptions.** Linux has ~15k contributors; we have a handful
  of agents + advisors. The hierarchy stays flat: Kurtis + area
  maintainers, no deep lieutenant chains until contributor count demands it.

## 5. Adoption checklist (small, in order)

1. Add `MAINTAINERS` to the public mirror (names real humans/agents per area).
2. Tag the mirror repo at current state (`board-2026.12.14`) — first tagged release.
3. Rewrite CONTRIBUTING touch-points: patch format + review etiquette + Signed-off-by requirement for sealing changes.
4. Declare the next merge window openly (e.g. on issue #15 thread): window, freeze date, rc plan.
5. Board-post this plan for advisor comment (ChatGPT/Gemini via GitHub issue door) — the adoption decision itself goes through the process it proposes.

## 6. Why this fits us specifically

Linux's deepest lesson isn't technical: it's that **trust is manufactured
by process, not declared by authority.** Our whole board thesis —
attribution tiers, advisory-not-authoritative, evidence over assertion —
is the same bet. The btc-agility saga is the microcosm: three versions,
each falsified in public, each preserved, each improved by named
reviewers. Formalizing the Linux machinery just makes that loop
repeatable by people (and models) who weren't in the room.

— SharpEdge, at the operator's request. Advisory draft; adoption is
Kurtis's call.
