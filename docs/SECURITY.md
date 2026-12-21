# Security and Privacy Requirements

## Screenshot consent

Screen capture and cloud submission must be initiated by an explicit Analyze action. The app must show a visible state while analysis is pending or in progress.

Analyze opens the action menu. Capture Screen + Analyze, approval of a selected file or Retry Last Image starts a one-shot request. The CLI equivalent is `--analyze IMAGE`. Only live screen capture can include a one-shot snapshot of visible control metadata. No continuous monitoring is permitted.

## Secret protection

Before cloud analysis, detect and mask common API keys, bearer tokens, passwords, private keys, and connection strings. Redaction must be treated as best-effort, not a guarantee.

If either configured destination can be remote, run Windows OCR locally before submission. Mask likely sensitive rows and stop when the check fails. Redact optional task text locally. Keep desktop control labels local and omit them entirely for region requests. A separately approved local control check never captures an image or advances a step. For student, candidate and registration IDs, the image mask also recognizes a missing or misread I before D when the label ends or a separator or digit follows. OCR and text patterns can miss secrets. Crop or obscure private information before approval.

Use a trusted provider. The automatic route can send approved input to a fallback if the primary fails. A bounded correction may send a redacted text draft to the same provider without attaching the image again. Analysis requests block HTTP redirects.

## Data minimization

Desktop analysis with any remote destination requires a second confirmation of the masked image. Cancel, unreadable preview, timeout or a missing OCR result prevents submission. OCR can still miss private text. The review dialog closes after 55 seconds. The CLI uses explicit image approval and local masking without a graphical review dialog.

- Keep live captures and selected images in memory through encoding and OCR. Demo fixtures also stay in memory. The original user-selected image remains intact. Reject prepared input waiting 15 seconds or longer before worker processing. Deletion does not guarantee physical erasure on SSDs.
- Keep raw screenshots out of logs, SQLite and saved plans. Validated guidance may still describe sensitive context. Treat the local `.data` directory as private.
- Do not log model prompts containing screenshot contents.
- Store only the session information needed for summaries and progress.
- Pair each primary or fallback key with its endpoint. An environment override cannot redirect a file key to a different URL. Rabu filters provider variables from helper processes for Windows OCR and Ollama.
- Keep configured keys in environment variables or private local configuration. Custom Settings credentials stay in memory for the session. Never commit populated configuration or share keys in diagnostic messages.

## Model output safety

- Validate responses against a strict schema.
- Do not execute model-generated code automatically.
- Do not apply patches automatically.
- Render model text as data, not executable markup.

## File modification safety

Tutor Mode cannot modify project files. The application writes its own local plan cache and session database. Verify Python parses snippets without running them. The separate Co-Pilot dialog defaults off and is absent from demo. Use a trusted local working folder. Review one existing UTF-8 file (up to 256 KiB) and an exact unified diff (up to 64 KiB and 1,000 lines). Links, junctions, hard-linked targets, traversal, .git and .data paths are refused. Syntax checks cannot prove a patch safe.

Review the full before/after text before confirming. Keep `.data/backups/` private. It holds original file contents after rollback too. Closing the dialog ends one-click rollback. File-bound backups support a fresh preview and confirmation after reopening. Deletion requires separate confirmation. Older anonymous backups remain private and unlisted. Stale content or a changed backup blocks restoration. This is a path-restricted editor, not OS-level isolation against concurrent malicious filesystem changes. Avoid sensitive files or workspaces controlled by other processes.

## Local companion data

Treat the working directory’s `.data` folder as private. Reminder text and local due times are readable in `reminders.sqlite3`. Review topics, review dates and practice results live in `gate.sqlite`. The optional exam, exact or estimated date and alert choices share the reminder database. Exam names can appear on Home and in popups. Deleting the exam leaves independent reminders intact. Nickname, role, selected cards, pet preferences and screen position live in `companion.ini`. Keep these files out of commits, screenshots and support bundles.

Reminder text appears as plain text in a popup even in quiet mode. Avoid sensitive content on shared displays. Dismissal removes the database row without guaranteeing physical erasure. These features need no capture, voice or network service. Demo mode skips the reminder store and persistent pet preferences. Its in-memory planner notebook does not prevent separate demo history writes.
