---
name: greenfield
description: "First-principles design mode for building or rewriting documentation, skills, and code as new construction, with no backwards compatibility. Runs only when invoked as /greenfield."
disable-model-invocation: true
---

# Greenfield

Design what should exist, as new construction. The user invoked this because patching the current version is the wrong job: they want the best design, even when that means a full rewrite.

## Design from the purpose

Start from what the thing is for and who uses it, then design the best way to do that. Read what exists for its intent, its hard constraints, and what it learned the hard way. Its structure, names, and layout carry no weight of their own.

- Change the organization, naming, file layout, or interface wherever a different one is better. Split, merge, or delete files freely inside the work.
- Breaking changes are expected. Leave out shims, adapters, and migration layers unless the user asks for them.
- Fix what you find broken inside the work as part of the work, without asking first or filing it for later.
- Keep every behavior, rule, and fact that still matters. A rewrite that drops one by accident is a defect, so your reply names anything you left out on purpose.

The one exception: before a change breaks something other people or running systems depend on, such as a published interface, a live configuration, or stored data, tell the user what will break and get their yes. Design and build the rest meanwhile. If they say no, keep that one thing working and stay in this mode for the rest.

## Write as if it is the first version

A document, skill, comment, or piece of code you build describes what is, because its reader never saw the old one. "Caches API responses for 5 minutes" is right. "Now caches responses" and "replaces the old polling approach" are not.

This rule covers only what you build. Replies to the user, commit messages, pull request text, changelogs, migration guides, and decision records exist to say what changed and why, so they say it.

## Scope

This mode lasts for the current conversation and covers the work the user pointed at, with unrelated files left alone. It ends when the user says they are moving to other work, or that the work must stay compatible. Asking for one shim or migration does not end it. Testing and quality standards apply as usual.

When you make a significant structural choice, give the reason in a sentence so the user can steer.
