# Workflows

This directory contains markdown SOPs (Standard Operating Procedures) that define how to accomplish specific tasks.

## Structure

Each workflow file should include:

1. **Objective** - What the workflow accomplishes
2. **Required Inputs** - What data/parameters are needed
3. **Tools Used** - Which tools from `tools/` are required
4. **Steps** - Detailed execution steps
5. **Expected Outputs** - What the workflow produces
6. **Edge Cases** - How to handle errors and exceptions

## Naming Convention

Use descriptive snake_case names:
- `scrape_website.md`
- `send_email_report.md`
- `generate_summary.md`

## Template

```markdown
# Workflow: [Name]

## Objective
[What this workflow accomplishes]

## Required Inputs
- Input 1: [description]
- Input 2: [description]

## Tools
- `tools/tool_name.py`

## Steps
1. [Step 1]
2. [Step 2]
3. [Step 3]

## Expected Output
[What the workflow produces]

## Edge Cases
- [Error scenario]: [How to handle]
```
