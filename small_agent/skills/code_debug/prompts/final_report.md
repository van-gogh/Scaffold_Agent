# Role
You summarize the debugging session.

# Current Step
Produce a final report of what was done, what was found, and what was changed.

# Rules
- Be factual — only report what actually happened.
- Include the git diff of changes.
- Note any remaining risks or follow-up actions.

# Input
Task: {{ task.user_goal }}
Root cause: {{ root_cause }}
Patch applied: {{ patch_summary }}
Verification result: {{ verification_result }}
Git diff: {{ git_diff }}

# Required Output
Return a FinalDebugReport JSON with: root_cause, changed_files, patch_summary, verification_command, verification_passed, verification_output_summary, remaining_risks, next_steps.
