# Security and Privacy Requirements

## Screenshot consent

Screen capture and cloud submission must be initiated by an explicit Analyze action. The app must show a visible state while analysis is pending or in progress.

## Secret protection

Before cloud analysis, detect and mask common API keys, bearer tokens, passwords, private keys, and connection strings. Redaction must be treated as best-effort, not a guarantee.

## Data minimization

- Do not persist raw screenshots by default.
- Do not log model prompts containing screenshot contents.
- Store only the session information needed for summaries and progress.
- Keep API keys in environment variables or secure local configuration.

## Model output safety

- Validate responses against a strict schema.
- Do not execute model-generated code automatically.
- Do not apply patches automatically.
- Render model text as data, not executable markup.

## File modification safety

Tutor Mode has no file-writing capability. Any future Co-Pilot patch must show a diff and require explicit confirmation before writing.
