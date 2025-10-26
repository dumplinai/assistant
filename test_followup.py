"""Test script to verify follow-up question recognition."""

from core.agent import assistant

def test_followup_questions():
    """Test that the assistant can handle follow-up questions with context."""

    # Use a test user ID
    test_user_id = 999999

    # Clear any existing conversation
    print("Clearing conversation history...")
    assistant.clear_conversation(test_user_id)
    print()

    # Test 1: Initial message mentioning a creator
    print("=" * 50)
    print("Test 1: Initial mention of creator")
    print("=" * 50)
    response1 = assistant.process_message(
        test_user_id,
        "I want to process posts from iviethefoodie on instagram"
    )
    print(f"User: I want to process posts from iviethefoodie on instagram")
    print(f"Assistant: {response1}")
    print()

    # Test 2: Follow-up with pronoun reference
    print("=" * 50)
    print("Test 2: Follow-up with 'that creator'")
    print("=" * 50)
    response2 = assistant.process_message(
        test_user_id,
        "Actually, let's process that creator for 20 posts"
    )
    print(f"User: Actually, let's process that creator for 20 posts")
    print(f"Assistant: {response2}")
    print()

    # Test 3: Another follow-up with "it"
    print("=" * 50)
    print("Test 3: Follow-up with 'process it'")
    print("=" * 50)
    response3 = assistant.process_message(
        test_user_id,
        "Can you process it now?"
    )
    print(f"User: Can you process it now?")
    print(f"Assistant: {response3}")
    print()

    # Test 4: Check conversation status
    print("=" * 50)
    print("Test 4: Conversation status")
    print("=" * 50)
    status = assistant.get_conversation_summary(test_user_id)
    print(f"Conversation status: {status}")
    print()

    # Test 5: Test the sliding window (6th message should not include 1st)
    print("=" * 50)
    print("Test 5: Sliding window (adding more messages)")
    print("=" * 50)
    for i in range(4):
        response = assistant.process_message(
            test_user_id,
            f"Message {i+4}"
        )
        print(f"User: Message {i+4}")
        print(f"Assistant: {response}")
        print()

    # Clean up
    print("=" * 50)
    print("Cleaning up test conversation...")
    assistant.clear_conversation(test_user_id)
    print("Test completed!")

if __name__ == "__main__":
    test_followup_questions()
