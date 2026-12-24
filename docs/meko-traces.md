# Journey Loom on Meko: run 20261224-024619

Read back from a real Meko server (open source, installed in CI). All shoppers are fictional.

## Datapacks and who can reach them

| Agent | Datapacks |
| --- | --- |
| research_agent | brand, customers, learnings |
| segmentation_agent | customers, learnings |
| copy_agent | brand, learnings |
| channel_agent | customers |
| analyst_agent | learnings |
| planner_agent | learnings |

The copy agent's request for customer data was refused before it reached Meko.

## Cycle 1 decisions (analyst memory)

- LEARNING JL-726 | Welcome | choose B | "Start with the three-minute boot fit guide." | B 15/56 vs A 6/55 clicks, gap +15.31 pp clears the guardrail
- DECISION JL-726 | Repeat | keep testing | B 7/55 vs A 14/56 clicks, gap below the guardrail, no winner
- DECISION JL-726 | Winback | keep testing | B 15/56 vs A 7/55 clicks, gap below the guardrail, no winner

Promoted to shared learnings: 1 record (Welcome). The two 'keep testing' records stay private.

## Cycle 2

- Planner recalled from shared learnings: {'Welcome': 'B', 'Repeat': 'TEST', 'Winback': 'TEST'} (1 shared hit, 2 private drafts ignored).
- DT-1002 Nikhil Ghosh: Consent hold.
- Channels: {'Held': 28, 'Email': 311, 'Push': 21}. Messages that change because of the learning: 55.
- Week-two plan artifact: JL-726-week2-plan.csv, sha256 9cc7777c374b, read back byte for byte.

## Decision traces (one per agent turn)

### research_agent · cycle-1-research

- **Task:** Load the brand kit and the week-one customer snapshot.
- **Reasoning:** Customer data and brand assets go to separate datapacks so each agent connects only to what it needs.
- **Plan:** Upload brand-kit.md to brand → Upload customers-week1.csv to customers → Wait for indexing
- **Output:** `Brand kit in the brand datapack; 360 synthetic shoppers in the customer datapack.`

### copy_agent · cycle-1-copy

- **Task:** Draft A/B copy for each journey from the brand kit.
- **Reasoning:** Assets read back from the brand datapack match the approved kit; rules forbid urgency and invented discounts.
- **Plan:** Search brand knowledge for the asset table → Check every asset against the kit → Store drafts
- **Output:** `{"Welcome": ["See our walking essentials.", "Start with the three-minute boot fit guide."], "Repeat": ["Explore the new walking collection.", "Find care tips for your trail shoes."], "Winback": ["See what’s new on the trail.", "Explore our weekend walking routes."]}`

### segmentation_agent · cycle-1-segmentation

- **Task:** Segment the week-one snapshot.
- **Reasoning:** Zero orders = Welcome, last order under 90 days = Repeat, 90 days or more = Winback; identity, data and frequency problems are held.
- **Plan:** Read the snapshot → Apply lifecycle rules → Record segment sizes
- **Output:** `{"Frequency hold": 22, "Repeat": 111, "Winback": 111, "Welcome": 111, "Consent hold": 5}`

### channel_agent · cycle-1-channel

- **Task:** Pick a channel per shopper.
- **Reasoning:** Email with consent, else push with consent, else hold.
- **Plan:** Check current consent → Apply frequency cap → Record channel counts
- **Output:** `{"Held": 27, "Email": 312, "Push": 21}`

### analyst_agent · cycle-1-analysis

- **Task:** Decide which journeys have a winner.
- **Reasoning:** Beta(1,1) posterior means; a winner needs at least 30 per arm and a gap above both 5 points and two posterior SDs. Only winners are promoted to shared learnings; the rest stay private and keep testing.
- **Plan:** Count clicks per arm → Apply the guardrail → Promote only evidence-backed winners
- **Output:** `[{"segment": "Welcome", "memory_id": "1cd0ef8c-f243-4f25-bae7-fc4120ef9e63", "text": "LEARNING JL-726 | Welcome | choose B | \"Start with the three-minute boot fit guide.\" | B 15/56 vs A 6/55 clicks, gap +15.31 pp clears the guardrail"}, {"segment": "Repeat", "memory_id": "dca207ab-ada0-43d1-8fc2-75b8a6cdb900", "text": "DECISION JL-726 | Repeat | keep testing | B 7/55 vs A 14/56 clicks, gap below`

### research_agent · cycle-2-research

- **Task:** Load the week-two snapshot.
- **Reasoning:** Consent is read fresh every cycle; memory never grants consent.
- **Plan:** Upload week-two snapshot → Record consent change
- **Output:** `customers-week2.csv uploaded; one consent withdrawal recorded.`

### planner_agent · cycle-2-planning

- **Task:** Plan week two from the team’s learnings.
- **Reasoning:** Only promoted learnings are used. Journeys without a winner keep their 50/50 test.
- **Plan:** Search shared learnings → Map each journey to A, B or TEST → Hand choices to the copy agent
- **Output:** `{"Welcome": "B", "Repeat": "TEST", "Winback": "TEST"}`

### channel_agent · cycle-2-channel

- **Task:** Confirm channels for week two.
- **Reasoning:** DT-1002 withdrew consent, so the winning message is still held for him.
- **Plan:** Search consent memories → Re-read the week-two snapshot → Hold anyone without consent
- **Output:** `{"Held": 28, "Email": 311, "Push": 21}`

### copy_agent · cycle-2-copy

- **Task:** Write the week-two messages.
- **Reasoning:** Welcome uses the fit guide that won; Repeat and Winback keep testing both arms.
- **Plan:** Apply recalled choices → Personalise with first names → Keep brand rules
- **Output:** `{"Winback": "Hi Aditi, Explore our weekend walking routes. — Deccan Trail Co.", "Welcome": "Hi Sneha, Start with the three-minute boot fit guide. — Deccan Trail Co.", "Repeat": "Hi Riya, Find care tips for your trail shoes. — Deccan Trail Co."}`

## Meko calls

conversation_create 11, datapack_create 3, knowledgebase_upload_file 3, knowledgebase_document_status 6, conversation_add_message 9, knowledgebase_search 1, context_search 2, memory_add 7, memory_promote 1, artifact_put 2, memory_search 1, artifact_get 1, conversation_get 10, datapack_describe 3, datapack_metrics 1. Failed calls: 0.
