# Example: create a pull request from VS Code

This example shows how Rabu guides a user through creating a pull request. Rabu
does not click VS Code controls or edit files automatically. It explains one action at a time and waits for the user to continue. A live capture can show a marker when a valid target is available. Selected images and saved plans have no live marker.

## User experience

This is an illustrative connected workflow. The bundled workflow demo uses a Blender fixture. Open **Analyze**, enter a goal such as “Walk me through creating a pull request from VS Code,” review the destination and choose **Capture Screen + Analyze**. For a selected image, choose **Choose Image + Analyze** instead. Review the destination and hide private repository details before approval. Use **Saved plans** (Ctrl+Shift+L) to resume offline. **Check step** records your assessment. Verify the pull request in VS Code or GitHub yourself.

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
  "number": 2,
  "title": "Open Source Control",
  "explanation": "Select the Source Control icon in the left activity bar.",
  "highlight_target": {
    "x": 18,
    "y": 142,
    "width": 34,
    "height": 34
  }
}
```

The overlay marks the target area. The companion window shows the instruction. The user then performs the action in VS Code and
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

Coordinates are normalized to 0–1000. The overlay maps them to the display at render time. Invalid optional boxes are omitted. Alignment across display scales still needs visual verification.

## Data flow

```mermaid
flowchart TD
    U[User sees completed change in VS Code]
    A[User approves screen capture and analysis]
    C[Explicit consent receipt]
    S[Capture approved screen]
    R[Local redaction of likely secrets]
    P[Configured provider adapter]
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
