"""Simple script to run Emily in the terminal."""

from agent import assistant
from mongodb_tool import create_database_tool

def main():
    """Run Emily in the terminal."""
    print("Emily is starting up...")
    
    # Add the database tool
    tool = create_database_tool()
    assistant.add_tool(tool)
    print("Database tool loaded")
    
    print("\n" + "="*60)
    print("Emily is ready! Ask me anything about the database.")
    print("Type 'quit' to exit.")
    print("="*60)
    
    while True:
        try:
            # Get user input
            user_input = input("\nYou: ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'bye']:
                print("Goodbye!")
                break
            
            if not user_input:
                continue
            
            # Process with Emily
            print("Emily: ", end="", flush=True)
            response = assistant.process_message(99999, user_input)
            print(response)
            
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    main()
