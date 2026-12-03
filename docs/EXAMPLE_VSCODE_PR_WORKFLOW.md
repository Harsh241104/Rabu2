 # Example: create a pull request from VS Code

This example shows how Rabu guides a user through creating a pull request. Rabu
does not click VS Code controls or edit files automatically. It highlights the
relevant area, explains the current action, and waits for the user to continue.

## User experience

The user opens a completed change in VS Code and clicks **Analyze**. Rabu asks
for explicit screenshot consent, captures the approved screen, and identifies
this as a Complex Workflow.

Rabu creates a basic roadmap such as:

1. Confirm the current file changes.
2. Open the Source Control panel.
3. Review the changed files.
4. Run the project tests.
5. Fix any failing tests.
6. Stage the intended files.
7. Enter a commit message.
8. Commit the changes.
9. Publish or push the feature branch.
10. Open the pull-request action in VS Code.
11. Choose the base and compare branches.
12. Enter a clear pull-request title.
13. Describe the change and test results.
14. Review the diff and changed-file list.
15. Create the pull request.
16. Check the automated status checks.
17. Respond to review comments or request review.

Advanced features intentionally ignored in this basic roadmap include automatic
reviewer assignment, draft-PR automation, merge queues, branch-protection
rules, release automation, and conflict resolution.

## How highlighting works

For the current step, the structured response can include a rectangle such as:

```json
{
  "step": 2,
  "title": "Open Source Control",
  "instruction": "Select the Source Control icon in the left activity bar.",
  "highlight_target": {
    "x": 18,
    "y": 142,
    "width": 34,
    "height": 34
  }
}
```

The desktop overlay draws a translucent box over that screen region and shows
the instruction beside it. The user then performs the action in VS Code and
clicks **Next** in Rabu. Rabu replaces the old box with the target for the next
step; it does not continuously monitor the screen and does not click on behalf
of the user.

For example:

```text
Step 2: Open Source Control
       ┌──────┐
       │  VS  │  ← highlighted Source Control icon
       └──────┘
       Click the icon, then choose Next in Rabu.
```

The MVP currently uses screenshot-relative coordinates from
`HighlightTarget`. A later Windows-specific improvement can normalize those
coordinates against the captured display size and window bounds so the overlay
works better with display scaling.

## Data flow

```mermaid
flowchart TD
    U[User sees completed change in VS Code]
    A[User clicks Analyze]
    C[Explicit consent receipt]
    S[Capture approved screen]
    R[Local redaction of likely secrets]
    P[Provider adapter or deterministic demo]
    V[Validate structured roadmap]
    G[Guidance engine selects current step]
    H[Desktop overlay highlights screen rectangle]
    N[User performs action in VS Code]
    X[User clicks Next]
    K[Cache validated plan locally]
    D[Create PR in VS Code or browser]

    U --> A --> C --> S --> R --> P --> V
    V --> G
    V --> K
    G --> H --> N --> X --> G
    X --> D
```

The screenshot leaves the computer only after the user clicks Analyze and
accepts the configured analysis path. Raw screenshots are temporary and are
not stored in the plan cache.
