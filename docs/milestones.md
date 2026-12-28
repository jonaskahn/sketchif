# Milestones

The skill grows in two ways. **Engine** milestones add a new way to draw. **Industry**
milestones prove that it works for real people in that field.

The industries follow the 22 sections of
[ISIC Revision 5](https://unstats.un.org/unsd/classifications/Econ/isic), the United
Nations' list of all economic activities. So nobody is forgotten. The order and the
examples are our own.

## Engine

| | Milestone | Done when |
| --- | --- | --- |
| E1 | **Map and runs**: what connects to what, run it, switch parts off | 200 random systems pass, and every example opens |
| E2 | **Come back from draw.io**: people move boxes there, and the page learns it | Ids, places and facts survive a real edit in draw.io |
| E3 | **Lanes**: who does what, with the basic BPMN symbols | A process with five roles reads well, and a check measures its lanes as strictly as the map |
| E4 | **Time**: what happens when, with sequences, incidents and plans | A sequence and a two-year plan both read well |
| E5 | **Trees and counts**: causes, decisions, ownership, and how many are left at each step | Numbers that don't add up are found |
| E6 | **Many languages**: the words of the page follow the reader | Vietnamese, German, Japanese and Arabic pages are read by a native speaker |
| E7 | **What changed, and is it still right**: two versions in one picture, and every fact looked up | A change, a new stop and a wrong source are all found |
| E8 | **Drawings inside a drawing**: a box holds a smaller one, and a run can go in | A stop two levels down stops the big run, and the script and the page agree |
| E9 | **A look from the context**: no theme comes with the skill, and a script checks each look | 200 random looks are readable, and no list of themes travels with the skill |
| E10 | **An editor in the page**: people change the drawing themselves, and the script keeps what they did | Two hundred times, a person and an agent change one drawing and nothing is lost. People have used it with a mouse, a finger and a pen |

- [x] E1: since 0.1.0
- [ ] E2: built in 0.13.0, for draw.io and Excalidraw. Missing: one file from each that a person changed and saved there
- [x] E3: lanes since 0.5.0, ways that split since 0.8.0, processes with the BPMN symbols since 0.13.0
- [x] E4: the sequence since 0.5.0, a guide for incidents since 0.10.0, plans since 0.13.0
- [x] E5: since 0.13.0
- [ ] E6: Vietnamese, German, Japanese and Arabic are built in 0.13.0. Missing: a native speaker who reads each one
- [x] E7: facts since 0.3.0, versions since 0.4.0
- [x] E8: since 0.9.0
- [x] E9: free looks since 0.7.0, no default one since 0.12.0
- [ ] E10: built in 1.0.0, and tested without a real browser. Missing: people who try it in Chrome, Safari and Firefox, on a phone and
  on a large tablet

## What every industry milestone needs

An industry is done when all of these are true:

1. Three examples from real work, checked by someone from that field.
2. At least one run for each example, with real times and with an answer for every part
   that can stop.
3. The official guide or rule for each drawing is named, and the example follows it.
4. The limits are written down: what this skill must not draw there.
5. No product list, no fixed icons and no special code. If a field needs new code, it
   becomes an engine milestone, so everybody gets it.

In every industry, a drawing may teach or start a talk. People must never follow it for
work where a mistake can hurt someone.

## Industries

### Wave 1: IT, where we start

| | Industry | First drawings | What if … stops? | Guide to follow | Needs |
| --- | --- | --- | --- | --- | --- |
| K | Telecommunications, programming, consultancy, computing infrastructure | System map, network, data flow, AI agent flow, database tables, use cases | the payment company, the database, one region | C4, UML 2.5.1, BPMN 2.0.2 | E1, E3, E4 |

- [ ] K: twelve examples. Argo CD, OpenTelemetry and the outage of GitLab.com have real times, an answer for every part
  that can stop, their guide and their limit. Missing: a check by someone from the field

### Wave 2: IT's friends

| | Industry | First drawings | What if … stops? | Guide to follow | Needs |
| --- | --- | --- | --- | --- | --- |
| J | Publishing, broadcasting, content | From idea to publication, rights and versions | the editor, the rights owner | To find | E1, E3 |
| L | Finance and insurance | A claim, money between parties, who owns what | the approver, the bank link | To find for each country. An expert must check | E1, E3, E5 |
| G | Wholesale and retail trade | Order to delivery, returns, stock | the supplier, the shop's till | Service blueprint guides | E1, E3 |
| H | Transport and storage | The way of a parcel, a warehouse day | a hub, the scanner | SCOR DS for supply chains | E1, E4 |
| O | Administration and support services | New teammate, call centre, travel booking | the approver, the phone system | BPMN 2.0.2 | E1, E3 |

- [ ] J
- [ ] L
- [ ] G
- [ ] H
- [ ] O: one draft, a travel approval after BPMN 2.0.2. Missing: two more examples, and a check by someone from the field

### Wave 3: work with many people and papers

| | Industry | First drawings | What if … stops? | Guide to follow | Needs |
| --- | --- | --- | --- | --- | --- |
| C | Manufacturing | Value stream, causes of a fault, supplier network | a machine, a supplier | ISO 22468 for value streams | E1, E3, E5 |
| N | Professional, scientific and technical work | How many people stay in a study, case timeline, project plan | a lab, a missing paper | CONSORT 2025, PRISMA 2020. A lawyer checks case drawings | E4, E5 |
| P | Public administration and defence | Who can get help, the way of a request | an office, a missing form | The law text decides, and the drawing says so. No military planning | E3, E5 |
| Q | Education | Concept map, joining a course, exam process | the exam system, a teacher | Concept map guides: words on every link | E1, E3 |
| I | Hotels and food | From booking to check-out, a kitchen's day | the booking site, a fridge | Food safety flow charts are a draft until someone walks through the kitchen | E1, E3 |
| M | Real estate | From offer to keys, repairs in a building | the bank, the notary | To find for each country | E3, E4 |

- [ ] C
- [ ] N: two drafts, a study after CONSORT 2025 and a two-year plan. Missing: one more example, and a check by someone from
  the field
- [ ] P
- [ ] Q
- [ ] I
- [ ] M

### Wave 4: where a mistake can hurt someone

These come late on purpose. Each one needs an expert from the first day.

| | Industry | First drawings | What if … stops? | Never draw | Needs |
| --- | --- | --- | --- | --- | --- |
| R | Health and social work | The way of an appointment, a referral, an insurance paper | the booking system, a missing letter | Treatment steps, doses, triage | E1, E3 |
| F | Construction | Project schedule, permits, who tells whom | a permit, a supplier | Plans that people build from | E3, E4 |
| D | Electricity, gas and steam | How an outage is reported, how a customer switches supplier | the call centre, the meter data | Circuits and switching orders | E1, E3 |
| E | Water, waste and clean-up | The way of waste, how a sample is tested | the lab, a truck | Pipes, valves and chemical doses | E1, E3 |
| A | Farming, forestry and fishing | From harvest to market, a season's plan | the cold store, the buyer | Chemical mixing | E1, E4 |
| B | Mining and quarrying | From the pit to the ship, permits | the train, the port | Blasting, air and escape plans | E1, E4 |

- [ ] R
- [ ] F
- [ ] D
- [ ] E
- [ ] A
- [ ] B

### Wave 5: everyday life and the wide world

| | Industry | First drawings | What if … stops? | Guide to follow | Needs |
| --- | --- | --- | --- | --- | --- |
| S | Arts, sports and recreation | The day of an event, a season, a tour | the ticket gate, the weather | To find. No crowd safety plans | E1, E4 |
| T | Other services | The way of a repair, a club's year | a spare part, a volunteer | To find | E1, E3 |
| U | Households | A move, a trip, who does what at home | the car, one person | None needed | E1, E4 |
| V | International organisations | The way of a decision, who pays for a project | a vote, a donor | The organisation's own rules | E3, E5 |

- [ ] S
- [ ] T
- [ ] U
- [ ] V
