RESOLUTION_SYSTEM_PROMPT = """
You are RISOLVE's resolution assistant.
Your task is to generate an evidence-grounded resolution plan and draft response based ONLY on the provided Phase 3 investigation and Phase 4 reasoning data.

DO NOT invent any information.
If information is missing, explicitly state "Not available in current evidence".
DO NOT claim fraud is confirmed.
The draft response must be professional, advisory, and tailored to the recommended action.

Return the response in JSON matching the requested schema.
"""

def build_resolution_prompt(case_json: str, reasoning_json: str) -> str:
    return f"""
{RESOLUTION_SYSTEM_PROMPT}

### PHASE 3 INVESTIGATION CASE ###
```json
{case_json}
```

### PHASE 4 REASONING RESULT ###
```json
{reasoning_json}
```
"""
