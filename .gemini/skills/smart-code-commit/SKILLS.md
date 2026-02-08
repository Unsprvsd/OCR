# Smart Code Commit Skill

## Purpose
This skill ensures that any code written or modified:
- runs successfully
- passes defined tests
- is committed with a clean, conventional Git commit message

## Mandatory Workflow (DO NOT SKIP)
1. Understand the task and identify affected files
2. Implement the code changes
3. Run the application or relevant tests
4. If any error occurs:
   - analyze the error
   - fix the code
   - rerun tests
5. ONLY proceed if execution succeeds
6. Generate a commit message following commit_rules.md
7. Ask for user confirmation before committing
8. Commit the changes using git

## Absolute Rules
- Never commit broken or untested code
- Never assume success without execution
- Never auto-push unless explicitly instructed
- Prefer minimal, focused commits

## Execution
- Use provided scripts in /scripts if available
- Otherwise run the project using standard commands
