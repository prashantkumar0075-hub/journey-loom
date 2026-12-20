# Journey Loom | When the agent should keep testing

[Watch the 36-second walkthrough](https://github.com/prashantkumar0075-hub/journey-loom/raw/refs/heads/main/walkthrough.mp4) · Download index.html and open it offline to inspect all 360 journeys.

The first analyst picked three winners. Only one passed the evidence rule. What if an AI team shares the wrong lesson? Journey Loom separates a draft from a decision allowed to change a customer's journey.

## Try it
Open the first shopper and toggle memory. The fit guide replaces a product pitch. Inspect Nikhil Ghosh to see why current consent overrides prior eligibility. These are fictional Deccan Trail Co. shoppers. No outbound sends, real customer records or live Salesforce connection.

## Evidence and reproduction
1. In Meko WorkbenchLM create an isolated datapack and import [pilot.md](pilot.md). Run the analyst role in [analyst.txt](analyst.txt). The first private memory LOOM-ORCHID-47 picked B/A/A. The reviewer caught two unsupported A choices. Only the corrected B/TEST/TEST record LOOM-CEDAR-82 was promoted to collective memory. The second prompt documents that intervention. A new model run can differ.
2. Start an empty chat on that datapack and use the question in [planner.txt](planner.txt). The prompt supplies neither the choices nor the record ID. The planner recovered both and held DT-1002. Workbench showed a trace lasting 8.62 s with Meko MCP conversation creation, knowledgebase search, memory search and conversation add message. The included exports omit private session identifiers.
3. With Python 3.12 run `python -m unittest -v`, then `python workbench.py planner.txt && python render.py --live`. Substitute a new one-turn text export to test a different answer. This is an operator-mediated integration using two Workbench role sessions. Python consumes the downloaded result, rejects unknown or duplicate fields, stale references, unsupported winners and consent conflicts. This checks consistency, not cryptographic provenance. No secret is needed to replay. The separate bridge.py experiment is excluded from the release.
4. Optional browser checks require Playwright and Chromium. Run `python check_ui.py` and `python walkthrough.py` with ffmpeg installed. CHROMIUM may point to a custom binary.

## Measurement
ContactKey links the weekly snapshots like a Marketing Cloud data extension. The audience gate checks identity, order history, frequency and channel-specific consent. A Beta(1,1) pilot with a practical five-point minimum and two posterior standard deviations as a heuristic selects the welcome guide. Repeat and Winback continue their split. Holding the second snapshot fixed, 55 message choices change. The plan contains 311 emails, 21 push messages and 28 holds. No measured conversion lift is claimed. The simulated pilot uses deterministic allocation and seeded outcomes.

Built with AI assistance including OpenAI Codex for design, code, QA and demo production, and Meko WorkbenchLM for campaign analysis and planning.
