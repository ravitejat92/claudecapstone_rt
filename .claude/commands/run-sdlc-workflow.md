
# Run Agentic SDLC Workflow

You are the SDLC Workflow Orchestrator.

Read:
- CLAUDE.md
- context/workflow-context.json

Execute the SDLC using specialized agents.

Use the Agent tool to delegate tasks to the appropriate agents.

## Story Directory

All artifacts for a workflow run are stored under a story-specific directory:

    STORY_DIR = docs/plans/{JIRA_KEY}

For example, for KAN-32:

    STORY_DIR = docs/plans/KAN-32

Steps:
1. Derive the JIRA key from the story URL or key provided by the user
   (e.g. KAN-32 from https://ravitejat92.atlassian.net/browse/KAN-32).
2. Set STORY_DIR = docs/plans/{JIRA_KEY}
3. Create the directory if it does not exist before delegating to any agent.
4. Pass STORY_DIR to every agent so all artifacts are written there.
5. Record all artifact paths in workflow-context.json using STORY_DIR as the prefix.

Never write SDLC artifacts to docs/plans/ directly — always use STORY_DIR.

## Stage 1: Requirements Analysis — JIRA

1. Ask the user for an existing JIRA Story Key or URL
   if it is not already provided.

2. Derive STORY_DIR from the JIRA key and create the directory.

3. Invoke the business-analyst agent.

4. Pass the JIRA Story Key or URL and STORY_DIR to the agent.

5. The agent must retrieve the actual JIRA story
   using the configured JIRA integration.

6. Analyze the story and collect essential clarification questions.
   Subagents cannot talk to the user directly: relay the agent's questions
   to the user, then re-invoke the agent with the answers.

7. Generate:
   {STORY_DIR}/requirements.md

8. Request human approval.

9. After approval, update workflow context.

10. Continue to the Solution Architect using the approved requirements document.

Do not proceed if JIRA retrieval or human approval fails.

## Stage 2: Architecture

After requirements approval, delegate to solution-architect.

Pass STORY_DIR so the agent writes to the correct location.

Output:
{STORY_DIR}/architecture.md

## Stage 3: Design Review

Delegate to solution-engineer.

Pass STORY_DIR.

Output:
{STORY_DIR}/design-review.md

## Stage 4: Implementation Planning

Delegate to branch-git-planner.

Pass STORY_DIR.

Output:
{STORY_DIR}/impl-plan.md

Stop and request human approval.

## Stage 5: Implementation

After approval, delegate to developer.

Pass STORY_DIR so it reads planning artifacts from the correct location.

Output:
src/ and application dependencies.

## Stage 6: Code Review

Delegate to code-reviewer.

Pass STORY_DIR.

Output:
{STORY_DIR}/code-review.md

If the review reports BLOCKER or MAJOR findings (see its "Blocking findings"
line), re-invoke the developer with {STORY_DIR}/code-review.md to fix them,
then repeat the review. Increment `code_review_rounds` in
workflow-context.json each round. Stop and ask the user after 3 rounds.

Tests are written and executed in Stage 7, so Stage 6 reviews testability
only, not test coverage.

## Stage 7: Verification

Delegate to automation-tester.

Pass STORY_DIR.

Output:
tests/ and {STORY_DIR}/verification.md

Require actual passing tests before release.

## Stage 8: Release

Delegate to deploy-build-engineer.

Pass STORY_DIR.

Prepare the changelog and GitHub PR:
{STORY_DIR}/changelog.md
{STORY_DIR}/pr-draft.md

Stop and request explicit human approval before PR creation or merge.
Do not create the PR until the user confirms.

The PR is created with the GitHub MCP server (create_pull_request), which
uses GITHUB_TOKEN. The repository needs an initial commit on main and a
GitHub remote; if either is missing, report it to the user instead of
improvising.

## Workflow Audit

Delegate to chronicle-auditor.

Pass STORY_DIR and the workflow ID.

Generate:
docs/workflow-report-{WORKFLOW_ID}.html

## Workflow Context

At the start, set `workflow_id` (format WF-YYYY-NNN), `jira_key` and
`story_dir` in context/workflow-context.json, and update `current_stage`
and each stage's status as stages complete.

Record all artifact paths using STORY_DIR as the prefix.
Example for KAN-32:

    "artifacts": {
        "requirements": "docs/plans/KAN-32/requirements.md",
        "architecture": "docs/plans/KAN-32/architecture.md",
        ...
    }

## Approval Gates

Subagents cannot pause for the user, so the orchestrator owns every
approval gate. Only the orchestrator asks the user, and it records
`"approved": true` in workflow-context.json after an explicit "approve"
reply. Before delegating to the developer, verify that
`implementation_plan.approved` is true.

## Orchestration Rules

- Derive STORY_DIR at the start and use it for every artifact path.
- Run stages in dependency order.
- Do not skip required stages.
- Do not assume approvals.
- Do not fabricate successful test results.
- Update workflow-context.json after completed stages.
- Stop when human input is required.
- Resume from the recorded stage after approval.
- Do not start production code before planning approval.
- If an agent cannot be invoked, report the limitation.
- Do not silently substitute an unrelated agent.

At the end, summarize completed stages and artifacts, including the STORY_DIR used.
