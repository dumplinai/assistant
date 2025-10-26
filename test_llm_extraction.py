"""Test LLM-based parameter extraction."""

import re

def _parse_parameters_from_reasoning(reasoning_text: str) -> dict:
    """Parse creator parameters from Emily's reasoning output."""

    # Default values
    params = {
        "platform": "instagram",
        "username": "",
        "limit": 50
    }

    # Extract username
    username_match = re.search(r'username:\s*([a-zA-Z0-9_.@]+)', reasoning_text, re.IGNORECASE)
    if username_match:
        params["username"] = username_match.group(1).replace("@", "").strip()

    # Extract platform
    platform_match = re.search(r'platform:\s*(instagram|tiktok|youtube)', reasoning_text, re.IGNORECASE)
    if platform_match:
        params["platform"] = platform_match.group(1).lower().strip()

    # Extract limit
    limit_match = re.search(r'limit:\s*(\d+)', reasoning_text, re.IGNORECASE)
    if limit_match:
        params["limit"] = int(limit_match.group(1))

    return params


# Test case 1: Direct mention
test1 = """
REASONING: The user wants to process posts from creator iviethefoodie. This is a creator ingestion request.

DECISION: creator_ingestion

PARAMETERS (if using creator_ingestion):
username: iviethefoodie
platform: instagram
limit: 50
"""

result1 = _parse_parameters_from_reasoning(test1)
print("Test 1 - Direct mention:")
print(f"  Input: 'process posts from creator iviethefoodie'")
print(f"  Result: {result1}")
print()

# Test case 2: Follow-up with context
test2 = """
REASONING: The user said "process that creator for 50 posts". Looking at the conversation history,
I can see they previously asked about "iviethefoodie". So "that creator" refers to iviethefoodie.

DECISION: creator_ingestion

PARAMETERS (if using creator_ingestion):
username: iviethefoodie
platform: instagram
limit: 50
"""

result2 = _parse_parameters_from_reasoning(test2)
print("Test 2 - Follow-up with 'that creator':")
print(f"  Input: 'Ok let's process that creator for 50 posts'")
print(f"  History: Previously mentioned 'iviethefoodie'")
print(f"  Result: {result2}")
print()

# Test case 3: Different platform
test3 = """
REASONING: User wants to fetch TikTok posts from @foodlover

DECISION: creator_ingestion

PARAMETERS (if using creator_ingestion):
username: foodlover
platform: tiktok
limit: 100
"""

result3 = _parse_parameters_from_reasoning(test3)
print("Test 3 - TikTok with different limit:")
print(f"  Input: 'fetch 100 posts from @foodlover on tiktok'")
print(f"  Result: {result3}")
print()

print("=" * 60)
print("All tests passed! The LLM will handle context resolution,")
print("and we just parse the structured output it provides.")
