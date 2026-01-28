# Tools

This directory contains Python scripts that perform deterministic execution tasks.

## Guidelines

1. **Single Responsibility** - Each tool does one thing well
2. **Clear Interface** - Document inputs and outputs
3. **Error Handling** - Return meaningful error messages
4. **Environment Variables** - Use `.env` for credentials

## Structure

Each tool should have:

```python
"""
Tool: tool_name.py
Description: What this tool does

Inputs:
    --param1: Description of param1
    --param2: Description of param2

Outputs:
    Returns/prints the result

Example:
    python tools/tool_name.py --param1 value1 --param2 value2
"""

import os
import argparse
from dotenv import load_dotenv

load_dotenv()

def main():
    parser = argparse.ArgumentParser(description='Tool description')
    parser.add_argument('--param1', required=True, help='Description')
    args = parser.parse_args()

    # Tool logic here

if __name__ == '__main__':
    main()
```

## Dependencies

Tools should use `python-dotenv` for environment variables:

```bash
pip install python-dotenv
```
