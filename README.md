# Journey Loom | When the agent should keep testing

[Watch the 2:37 captioned walkthrough](https://prashantkumar0075-hub.github.io/journey-loom/walkthrough.mp4) · [Open the interactive demo](https://prashantkumar0075-hub.github.io/journey-loom/) · Download index.html and open it offline to inspect all 360 journeys.

The public interactive app replays the earlier WorkbenchLM integration. The walkthrough combines this exact released UI with authentic, separately recorded six-role scripted Meko CI evidence from the two-cycle run documented below. It is not a live six-model-call demonstration. All shoppers and outcomes are synthetic. No actual sends, conversion lift or token-savings claims.

The first analyst picked three winners. Only one passed the evidence rule. What if an AI team shares the wrong lesson? Journey Loom separates a draft from a decision allowed to change a customer's journey.

## Try it
Open the first shopper and toggle memory. The fit guide replaces a product pitch. Inspect Nikhil Ghosh to see why current consent overrides prior eligibility. These are fictional Deccan Trail Co. shoppers. No outbound sends, real customer records or live Salesforce connection.

## Evidence and reproduction
1. In Meko WorkbenchLM create an isolated datapack and import [pilot.md](pilot.md). Run the analyst role in [analyst.txt](analyst.txt). The first private memory LOOM-ORCHID-47 picked B/A/A. The reviewer caught two unsupported A choices. Only the corrected B/TEST/TEST record LOOM-CEDAR-82 was promoted to collective memory. The second prompt documents that intervention. A new model run can differ.
2. Start an empty chat on that datapack and use the question in [planner.txt](planner.txt). The prompt supplies neither the choices nor the record ID. The planner recovered both and held DT-1002. Workbench showed a trace lasting 8.62 s with Meko MCP conversation creation, knowledgebase search, memory search and conversation add message. The included exports omit private session identifiers.
3. With Python 3.12 run `python -m unittest -v`, then `python workbench.py planner.txt && python render.py --live`. Substitute a new one-turn text export to test a different answer. This is an operator-mediated integration using two Workbench role sessions. Python consumes the downloaded result, rejects unknown or duplicate fields, stale references, unsupported winners and consent conflicts. This checks consistency, not cryptographic provenance. No secret is needed to replay. The separate bridge.py experiment is excluded from the release.
4. Optional browser checks require Playwright and Chromium. Run `python check_ui.py` and `python walkthrough.py` with ffmpeg installed. CHROMIUM may point to a custom binary.

## The campaign team on Meko (two cycles, six agents, three datapacks)

`meko_team/` runs Journey Loom as a multi-agent campaign team on a real Meko server. CI installs the open-source Meko with its official installer and runs both campaign cycles on every push ([workflow](.github/workflows/meko.yml)). The latest receipt, read back from Meko, is [docs/meko-run.json](docs/meko-run.json) and the decision traces are in [docs/meko-traces.md](docs/meko-traces.md).

| Datapack | Holds | Agents connected |
| --- | --- | --- |
| Brand kit | Voice rules and the approved A/B assets (knowledge) | research, copy |
| Customers | Weekly snapshots of 360 fictional shoppers (knowledge), consent and segment notes (memory) | research, segmentation, channel |
| Campaign learnings | Decision records (memory), promoted winners (shared learnings), plans (artifacts) | research, segmentation, copy, analyst, planner |

**Cycle 1.** The copy agent reads the approved assets back from the brand kit and refuses to run if they differ. The segmentation and channel agents plan week one. The analyst stores a decision record for every journey, then promotes only the evidence-backed winner (Welcome: the boot fit guide, 15/56 against 6/55) to the shared learnings. Repeat and Winback stay private drafts and keep testing.

**Cycle 2.** The planner searches the shared learnings in Meko and recovers Welcome B, Repeat TEST and Winback TEST without being told. It ignores private drafts on purpose. The channel agent re-reads the week-two snapshot, where Nikhil Ghosh (DT-1002) withdrew consent, and holds him even though his journey has a winner. Result: 311 emails, 21 push messages, 28 holds, and 55 messages that change because of the learning. The week-two plan is stored as an artifact and read back byte for byte.

**Governance.** Each agent gets an allowlist of datapacks. The copy agent never reaches customer data: the run checks that its attempt is refused before it can reach Meko. Every agent turn is stored as a Meko conversation with its reasoning and plan, so each segment, message and channel choice has a trace.

Run it yourself on Linux or an Apple Silicon Mac with Python 3.12:

    curl -fsSL https://mekodata.ai/install.sh | sh
    python -m meko_team.team --url http://127.0.0.1:7777/mcp --token "$(meko token)"
    python -m unittest -v    # 12 tests, including the team against an in-memory stand-in for Meko

## Measurement
ContactKey links the weekly snapshots like a Marketing Cloud data extension. The audience gate checks identity, order history, frequency and channel-specific consent. A Beta(1,1) pilot with a practical five-point minimum and two posterior standard deviations as a heuristic selects the welcome guide. Repeat and Winback continue their split. Holding the second snapshot fixed, 55 message choices change. The plan contains 311 emails, 21 push messages and 28 holds. No measured conversion lift is claimed. The simulated pilot uses deterministic allocation and seeded outcomes.

Built with AI assistance including OpenAI Codex for design, code, QA and demo production, and Meko WorkbenchLM for campaign analysis and planning.
