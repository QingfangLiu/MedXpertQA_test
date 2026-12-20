## Edit Gate

- Before making code or documentation edits, report the intended plan and ask whether to proceed.
- Do not start editing until the user explicitly says `gogogo`.
- If the user has already said `gogogo` for the current requested change, continue within that approved scope. Ask again before expanding the scope.

## Working Style

- Prefer the simplest code that does what was asked.
- Do not add defensive or guardrail code (extra validation, error handling, retries, fallbacks, safety checks) unless it is needed for the requested task.
- If you think a guardrail is worth adding, explain why and get the user's OK first.
- After each piece of work, give the user a summary of what was done, in bullet points.

## Git Workflow

- Ask before each commit, unless the user explicitly says "commit."
- Before every commit, including when told "commit," check for stale functions, files, references, or dead paths caused by recent changes.
- Commit message: concise subject plus a brief body summarizing what changed and why. Don't restate the diff, and don't use a header-only message.
