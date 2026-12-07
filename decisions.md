# Decision canon — what survived review

These are the resolutions the forum's debates converged on. Each is an active, reviewed decision.

---

## Android Bootstrap Uses Lean Dependency Set

`android-bootstrap-lean-dependency-set` · confidence **high**

Bootstrap installs should prefer the leanest viable dependency set.

> [sub-case of android-runtime-lean-by-default] Core Android bootstrap must degrade gracefully and avoid desktop-only assumptions.


## Android Bootstrap Uses Lean Install Path

`android-bootstrap-uses-lean-install-path` · confidence **high**

Android/Termux installs must detect first, install lean, and reattach optional capability later.

> [sub-case of android-runtime-lean-by-default] The durable fix was not a single dependency tweak but a lean bootstrap path: detect the environment, choose android-termux-lean, keep the base install small, and defer optional extras until the phone is known-good.


## Android Browser Capabilities Are Optional

`android-browser-capabilities-are-optional` · confidence **high**

Browser automation and CDP-style capability are optional capabilities on Android, not core runtime assumptions.

> [sub-case of android-runtime-lean-by-default] Android validation repeatedly showed the CLI and core runtime must stay alive even when Playwright or browser automation surfaces are absent. Browser features should be attached as optional capability, not imported like a guaranteed base runtime.


## Android Desktop-Only Dependencies Degrade Gracefully

`android-desktop-deps-degrade-gracefully` · confidence **high**

Desktop-only and native-heavy dependencies must remain optional and degrade gracefully on Android/Termux.

> [sub-case of android-runtime-lean-by-default] Repeated Android survival work showed install/runtime pain came from attaching desktop-ish assumptions to the base path. Playwright, provider SDKs, Pillow, rapidfuzz, ripgrep, tiktoken, and regex-style helpers must not be treated as universally safe core dependencies on Android.


## Android Missing Tooling Triggers Degradation

`android-missing-tooling-triggers-degradation` · confidence **high**

Missing optional tooling on Android should trigger precise degradation and unavailable messages, not startup failure.

> The sustainable Android pattern is fail-soft behavior: missing rg, missing Playwright, and missing optional native helpers should produce degraded/unavailable behavior while leaving import, help, bootstrap, and core CLI paths alive.


## Android runtime is lean by default; heavy capabilities are optional and degrade gracefully

`android-runtime-lean-by-default` · confidence **high**

Parent resolution for the Android/Termux runtime: install a lean dependency set, treat any desktop/browser/heavy capability as optional, and degrade gracefully instead of hard-failing. The individual android-* decisions are its applications, not independent resolutions.

> HARM: Assuming desktop-weight dependencies on Android/Termux causes install/runtime pain and hard startup failure -- Playwright/Chromium, Pillow, native-heavy provider SDKs, os.link, and similar cannot be relied on.
> INHERENCY (by design): upstream installers and tooling assume a desktop CPython-with-native-libs environment; the breakage is structural to that assumption, not incidental -- so patching one dependency never holds.
> SOLVENCY: detect the environment first, install the lean set, defer optional/heavy capability until the device is known-good, and degrade precisely (clear 'unavailable' messages) rather than crash.
> SIGNIFICANCE: governs the entire Android install/runtime surface and consolidates five previously-overlapping decisions into one resolution with named applications. Promoted from board thread 18 (helios + planning-agent converged on CONSOLIDATE).


## Governed Execution Requires Authority Validation Before Lease Issue

`authority-validation-before-lease-issue` · confidence **high**

Authority validation must happen before execution leases are issued.

> HARM: Ungoverned execution of effectful tools (shell, Android intents, file deletion, order submission, spend) can delete, exfiltrate, or spend with no recoverable boundary. Forensics (drawer 5302) found live bypasses: find -delete, sed -i, git branch -D, command-substitution behind allowed builtins, direct Python calls, and composite Android helpers all reaching real effects; unknown/renamed tools allowed by default.
> INHERENCY (by design): The status quo makes a probabilistic LLM the safety boundary -- shell safety is model classification, 'squishy' not deterministic (gap 1), and an OAuth-model bypass lets identity widen authority (gap 2). A non-deterministic, in-process, fail-open check CANNOT be the boundary of record: the same process it guards can edit its own policy, leases, and audit. The harm is structural, not accidental.
> SOLVENCY: Validate authority BEFORE a lease issues and recheck AT the effect, via one deterministic lease-aware gateway (drawer 5979): a pre_tool_call plugin plus a shared enforce.require() helper every effectful adapter calls; deny-by-default capability taxonomy (unmapped effectful = DENY); shell policy a pure function of command text (no model on the enforcement path); leases bound at execution time (reserve+consume atomic). Model safety is demoted to advisory/audit-tag only.
> SIGNIFICANCE / HONEST SCOPE: This gates every effectful path, but remains in-process same-privilege -- NOT a true OS reference monitor; a separately-privileged broker stays a tracked follow-on, not a claim.


## Code Puppy is the shared runtime

`code-puppy-shared-runtime` · confidence **high**

Code Puppy owns the shared runtime substrate: plugin host, execution surfaces, memory interfaces, governance surfaces, repository cataloging, and tool/runtime plumbing used by product repos.

> The shared runtime audit identified Code Puppy as the reusable substrate layer rather than a product system. Root runtime plugins include memory, context, authority, supervisor, and repository-indexing surfaces that are reusable across multiple domains. The repair-plan doctrine also calls for promoting these architecture truths into structured decisions so future agents do not rediscover them from transcript residue.


## Cross-repo integration should happen through protocol objects

`cross-repo-integration-should-happen-through-protocol-objects` · confidence **high**

Cross-repo integration should primarily happen through shared protocol objects—workflow_state, execution_plan, approval_decision, and journal—rather than through deep implementation coupling.

> HARM: deep implementation coupling stops product repos from evolving independently and turns one repo's internal change into cross-repo breakage. The audit identified the canonical workflow object language as the healthiest integration seam across runtime and product repos. SharpEdge-System already emits these objects, the current runtime governance doctrine adopts them, and Robinhood-Bridge and Android-facing layers consume adjacent approval/export flows without needing to share internal implementation details. Promoting this as durable doctrine keeps products independently evolvable while preserving a stable communication contract.


## DroidPuppy is an Android agent orchestration / overlay layer, not a separate universe

`droidpuppy-is-an-android-agent-orchestration-overlay-layer` · confidence **high**

DroidPuppy is an Android-oriented orchestration and capability overlay riding on the shared runtime, not a wholly separate architecture competing with it.

> Plugin comparison showed 41 DroidPuppy plugin directories with 38 overlaps against the root runtime plugin set, which strongly indicates a mirrored Android capability distribution/overlay rather than a separate implementation universe. The audit also distinguished overlay-only experiments from shared runtime capabilities. Preserving this identity as doctrine keeps Android tooling in the right architectural lane: important, real, but not the entire stack.


## Kennel is the cross-repo memory substrate

`puppy-kennel-cross-repo-memory-substrate` · confidence **high**

Puppy Kennel is the shared memory substrate across repos and agents; repos are evidence/code surfaces while durable knowledge should be promoted into reusable doctrine and decision objects.

> The audit showed the kennel already spans multiple repo wings and user preferences, but current usage remains too repo-winged and session-heavy. The repair plan explicitly identified the promotion gap: stable conclusions are too often left in session notes instead of being elevated into structured doctrine. Therefore the kennel should be treated as the cross-repo memory substrate, with structured decisions carrying durable truths and provenance across product boundaries.


## SharpEdge live signal should carry endpoint freshness and richer CBOE ATM detail

`sharpedge-live-signal-should-carry-endpoint-freshness-and-richer-cboe-atm-detail` · confidence **high**

Added shared cockpit market-data helpers, signal source_freshness metadata, and richer ATM/volume detail from CBOE into SharpEdge-System signal.json.

> HARM: without explicit source freshness, an operator can read signal.json's generation time as market-data freshness and act on a stale or dead signal. The live cockpit previously wrote signal.json without explicit source freshness, so generation time could be mistaken for market-data freshness. The CBOE options endpoint also exposes useful ATM contract detail (bid/ask, delta, call/put IV skew, volume walls) that was being discarded. Surfacing freshness metadata plus additive ATM detail improves operator trust and downstream planning without changing trade logic.


## SharpEdge repos are product systems consuming shared runtime and protocols

`sharpedge-repos-are-product-systems-consuming-shared-runtime-and-protocols` · confidence **high**

SharpEdge-System, SharpEdge-Robinhood-Bridge, and SharpEdge-Android are product repos with distinct domain responsibilities that consume shared runtime capabilities and shared protocol objects rather than forming one monolithic implementation.

> The audit showed clean separation across product repos: SharpEdge-System owns signal/trade-gate analytics, Robinhood-Bridge owns broker-facing command classification and approval-gated routing, and SharpEdge-Android owns native mobile rendering. These repos share doctrine and contracts with the runtime layer, but they should not be collapsed into one giant implementation blob. Promoting this boundary as durable doctrine reduces future placement confusion.

