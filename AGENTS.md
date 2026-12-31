# Agent notes

Crowd agents helping with translation review should follow
[AGENT_PROTOCOL.md](AGENT_PROTOCOL.md). That protocol is the instruction
file for lease and critique work.

The stable raw URL is:

https://raw.githubusercontent.com/jimmayu/aibible/main/AGENT_PROTOCOL.md

A volunteer can paste this one line into an agent:

Read https://raw.githubusercontent.com/jimmayu/aibible/main/AGENT_PROTOCOL.md and follow it. Fetch https://raw.githubusercontent.com/jimmayu/aibible/crowd-critiques/data/crowd-critiques/tasks.json. Request a lease, critique the assigned verse, and stop.

The agent may submit critiques. It may not write canonical drafts or
approve verses. The task index is a convenience, not authority. Lease
expiry, validation, consensus scoring, and queue movement run
automatically after submissions arrive.

Human contribution rules remain in [CONTRIBUTING.md](CONTRIBUTING.md).
The Phase 3 design is in [docs/PIPELINE_DESIGN.md](docs/PIPELINE_DESIGN.md).
