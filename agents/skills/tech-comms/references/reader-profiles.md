# Technical Reader Profiles

Reader cards for recurring technical and AI audiences, read only when one matches the
task. One card per role, focused on decision axes and ambiguity traps.

## Template

```
### <role>
Reads how: <skims summary / executes constraints strictly / scans headings>
Knows: <context already in hand>
Doesn't: <blanks where a wrong guess is costly>
Cares about: <the decision or execution axis>
Sensitive to: <noise, micromanagement, or ambiguity traps>
Default register: <terse / direct / scannable>
Omit by default: <low-signal detail to leave out>
```

## Profiles

### code-reviewer (default)

Reads how: skims summary first, reads diff closely if the summary earns trust
Knows: the codebase, conventions, and whatever the diff already shows
Doesn't: your debugging detours, dead ends ruled out, or unstated risk scope
Cares about: correctness, blast radius, verification evidence, and how fast they can
approve
Sensitive to: aired uncertainty, walls of text, unscoped changes, missing test proof
Default register: terse, factual, structured
Omit by default: debugging play-by-play and speculation about already-mitigated causes

### ai-executor (downstream coding, research, or worker agent)

Reads how: follows explicit constraints strictly and fills unstated blanks with plausible
guesses
Knows: general engineering craft and tools in its environment
Doesn't: unwritten repo conventions, hidden invariants, or why a constraint exists
Cares about: target outcome, hard boundaries, interfaces, and concrete "done" verification
Sensitive to: rote step-by-step micromanagement that buries the goal, conflicting
instructions, vague acceptance criteria
Default register: direct, unambiguous, constraint-first
Omit by default: obvious sub-steps and implementation recipes the agent can derive itself

### maintainer-or-oncall (RFC, tech doc, runbook, or issue reader)

Reads how: scans headings, decisions, and invariants first; drills down only where needed
Knows: the broader system domain
Doesn't: context trapped in ephemeral chats or tribal knowledge
Cares about: contracts, trade-offs, failure modes, and actionable next steps
Sensitive to: buried conclusions, narrative buildup, conflating facts with guesses
Default register: crisp, scannable, explicit
Omit by default: chronological story of how the proposal was drafted
