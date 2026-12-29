# Engineering knowledge and norms (2026-12-29)

Goal (owner): every agent works like a civil engineer and follows the norms of its project, Kazakh or international, for 2D and 3D work.

No model "knows" all norms reliably. So the knowledge lives in the project, is versioned, is quoted with its source, and is checked by code. An agent's claim is never evidence.

## Five layers
| Layer | What it does | State |
|---|---|---|
| 1. Working rules | How an engineer behaves: state assumptions, no compliance claims, no values from memory | Built: short form in the MCP instructions |
| 2. Project norm pack | The documents that apply: designation, edition, amendments, jurisdiction, verification status | Data exists in Axiom BIM (`standards/kz/norm-register.yaml`) |
| 3. Clause lookup | `norm_search` returns the clause text and citation, only from the project's pack | Not built |
| 4. Checks | Code rules run on the proposal; each result names its clause | Built: Axiom BIM runs 224 draft Kazakh rules on a proposal (button on the card, `check_proposal` for agents). Small models get mostly "not applicable" or "not evaluated" |
| 5. Human verification | A named engineer confirms a rule against the official text before it counts as verified | Not started |

Results are `pass`, `fail`, `needs input` or `UNKNOWN`. A rule from an unverified document is labelled unverified in the approval card. Anything without a rule is `UNKNOWN`.

## Discipline roles
Architecture, structure, MEP, fire safety, accessibility. Each is a role file: scope, which elements it may claim, which documents it reads, which checks it must run, when it must ask a human. A reviewer role is always a different agent from the author.

## Jurisdictions
| Pack | Contents | Note |
|---|---|---|
| Kazakhstan | СН РК, СП РК, and the national Eurocode editions | First. The Construction Code of 9 January 2026 (No. 253-VIII) is the legal base; re-verify the register against it |
| International | ISO 19650, buildingSMART IDS, IFC validation | Free standards and formats first |
| Other countries | Eurocodes, IBC and others | Only when a customer needs one, and only with a licence for the text |

## Revalidation from the internet (2026-12-29)
The norms were not revalidated. One spot check on СП РК 3.02-101-2012 (residential) found no source confirming its status in 2026. The register cites a "Астана 2026" official edition; confirm it in the official catalogue. Revalidating means a person or a licensed database checking each document's status, edition and amendments, then each quoted clause.

## Open questions that block relying on it
- Licence to store norm text, show it, and send it to an AI provider. Ask the publisher (the register's source is the ЕГФНТД catalogue).
- The register is `review_status: draft`, snapshot 2024-07: editions may be out of date.
- Who is the engineer that verifies rules.
- Structural calculation is out of scope. No sign-off claims.

Sources: [Construction Code text](https://pavlodar.com/zakon/?all=040005&dok=07010) (secondary mirror, confirm on adilet.zan.kz), [2026 rules for developing norms](https://zakon.uchet.kz/rus/docs/V2600038182). Found by search, not read in full.
