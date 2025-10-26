"""Standalone MongoDB agent for Emily - extracted from MCP server."""

import os
import json
import traceback
from typing import List, Optional, Any, Dict, Union, Type
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
env_path = Path(r"C:\Users\kevin\dev\.env")
if env_path.exists():
    load_dotenv(env_path, override=True)

# Add the standardize_mongo path
import sys
sys.path.append(r"C:\Users\kevin\dev")

try:
    from standardize_mongo.mongo_client import mongo
except ImportError as e:
    raise ImportError(f"Failed to import mongo client: {e}. Make sure standardize_mongo is installed.")

# LangChain imports with fallbacks
try:
    from langchain_classic.agents import AgentExecutor, create_react_agent
    from langchain_classic.callbacks import LangChainTracer
except ImportError:
    try:
        from langchain.agents import AgentExecutor, create_react_agent
        from langchain.callbacks import LangChainTracer
    except ImportError:
        from langchain_core.agents import AgentExecutor
        from langchain.agents import create_react_agent
        from langchain.callbacks import LangChainTracer

from langchain_anthropic import ChatAnthropic
try:
    from langchain_core.tools import BaseTool
    from langchain_core.prompts import PromptTemplate
except ImportError:
    from langchain.tools import BaseTool
    from langchain.prompts import PromptTemplate

from pydantic import BaseModel, Field


# Database schema
DATABASE_SCHEMA = """
# MongoDB Collections Architecture

## Collections Overview

### 1. creators
**Purpose**: Stores social media content creators/influencers information
- `_id`: Unique creator identifier - THIS IS AN OBJECT ID
- `username`: Creator's social media handle
- `platform`: Social media platform (e.g., "instagram","tiktok","youtube")
- `bio`: Creator's bio/description
- `followersCount`: Number of followers
- `profilePicUrl`: URL to profile picture
- `city`: Creator's city
- `last_enriched_at`: Last time data was updated

### 2. posts
**Purpose**: Stores social media posts from creators
- `_id`: Unique post identifier - THIS IS AN OBJECT ID
- `creator_id`: References `creators._id` - THIS IS AN OBJECT ID
- `platform`: Social media platform (e.g., "instagram","tiktok","youtube")
- `url`: Post URL
- `caption`: Post caption/text
- `videoUrl`: Video content URL (if applicable)
- `timestamp`: Post creation time
- `transcript`: Video transcript (if applicable)
- `quick_summary`: AI-generated summary
- `has_image`: Boolean indicating if post has image
- `s3_image_link`: S3 URL for image
- `scraped_at`: When the post was scraped
- `status`: Processing status

### 3. engagement
**Purpose**: Stores engagement metrics for posts (time series data)
- `_id`: Unique engagement record identifier - THIS IS AN OBJECT ID
- `postId`: References `posts._id`
- `likesCount`: Number of likes
- `commentsCount`: Number of comments
- `sharesCount`: Number of shares
- `playsCount`: Number of plays (for videos)
- `created_at`: Timestamp when engagement data was recorded

### 4. places
**Purpose**: Detailed restaurant/location information from Google Maps
- `_id`: Unique place identifier- THIS IS AN OBJECT ID
- `title`: Restaurant/place name
- `address`: Full address
- `location`: GeoJSON Point coordinates
- `totalScore`: Google rating
- `reviewsCount`: Number of reviews
- `openingHours`: Business hours
- `post_ids[]`: Array of `posts._id` that mention this place - THIS IS AN OBJECT ID
- `categoryName`: Restaurant category
- `neighborhood`: Neighborhood name
- `city`: City name
- `state`: State name
- `phone`: Phone number
- `price`: Price range
- `permanentlyClosed`: Boolean
- `temporarilyClosed`: Boolean

### 5. restaurantsFromPosts
**Purpose**: Extracted restaurants from post analysis
- `_id`: Unique extraction record identifier - THIS IS AN OBJECT ID
- `post_id`: References `posts._id`
- `restaurant_name`: Name of extracted restaurant
- `experience_summary`: AI-generated summary of the experience
- `locationId`: References `places._id` - THIS IS AN OBJECT ID
- `status`: Extraction status
- `search_query`: Search query used
- `created_at`: When extraction was created

### 6. city_boundaries
**Purpose**: Geographic boundaries and city metadata
- `_id`: Unique city boundary identifier
- `city`: City name
- `geometry`: GeoJSON Polygon coordinates
- `center`: City center coordinates
- `message_bubbles[]`: Array of restaurant recommendations
- `greet_message`: Welcome message for the city
- `isActive`: Whether city is active

## Key Relationships
- **creators → posts**: One-to-many (creator creates multiple posts)
- **posts → engagement**: One-to-many (each post can have multiple engagement records over time)
- **posts → restaurantsFromPosts**: One-to-many (post can extract multiple restaurants)
- **places → posts**: One-to-many (place can be mentioned in multiple posts)
- **restaurantsFromPosts → places**: Many-to-one (extracted restaurant references a place)
- **city_boundaries → places**: One-to-many (city contains restaurant recommendations)

## Common Query Patterns

### Find posts by creator
```python
mongo.db.posts.find({"creator_id": "creator_id_here"})
```

### Find restaurants in a city with high ratings
```python
mongo.db.places.find({"city": "Miami", "totalScore": {"$gte": 4.5}})
```

### Join posts with engagement data
```python
mongo.db.posts.aggregate([
    {"$lookup": {
        "from": "engagement",
        "localField": "_id",
        "foreignField": "postId",
        "as": "engagement"
    }},
    {"$unwind": "$engagement"}
])
```

### Find restaurants mentioned in posts
```python
mongo.db.restaurantsFromPosts.aggregate([
    {"$lookup": {
        "from": "places",
        "localField": "locationId",
        "foreignField": "_id",
        "as": "place_details"
    }},
    {"$unwind": "$place_details"}
])
```

### Analyze which creators have restaurants with specific status (3-collection join)
```python
mongo.db.restaurantsFromPosts.aggregate([
    {"$match": {"status": "restaurant_not_found"}},
    {"$lookup": {
        "from": "posts",
        "localField": "post_id",
        "foreignField": "_id",
        "as": "post"
    }},
    {"$unwind": "$post"},
    {"$lookup": {
        "from": "creators",
        "localField": "post.creator_id",
        "foreignField": "_id",
        "as": "creator"
    }},
    {"$unwind": "$creator"},
    {"$group": {
        "_id": {
            "creator_id": "$creator._id",
            "username": "$creator.username"
        },
        "failed_count": {"$sum": 1},
        "restaurant_names": {"$push": "$restaurant_name"}
    }},
    {"$sort": {"failed_count": -1}},
    {"$limit": 10}
])
```

## Common Analysis Patterns

### COUNT BY CATEGORY
```python
mongo.db.restaurantsFromPosts.aggregate([
    {"$match": {"status": "restaurant_not_found"}},
    {"$group": {
        "_id": "$restaurant_name",
        "count": {"$sum": 1}
    }},
    {"$sort": {"count": -1}},
    {"$limit": 20}
])
```

### COUNT AFTER JOIN
```python
mongo.db.restaurantsFromPosts.aggregate([
    {"$lookup": {"from": "posts", "localField": "post_id", "foreignField": "_id", "as": "post"}},
    {"$unwind": "$post"},
    {"$group": {
        "_id": "$post.creator_id",
        "failure_count": {"$sum": 1}
    }},
    {"$sort": {"failure_count": -1}}
])
```

### MULTI-FIELD GROUPING
```python
mongo.db.restaurantsFromPosts.aggregate([
    {"$match": {"status": "restaurant_not_found"}},
    {"$lookup": {"from": "posts", "localField": "post_id", "foreignField": "_id", "as": "post"}},
    {"$unwind": "$post"},
    {"$lookup": {"from": "creators", "localField": "post.creator_id", "foreignField": "_id", "as": "creator"}},
    {"$unwind": "$creator"},
    {"$group": {
        "_id": {
            "creator": "$creator.username",
            "restaurant": "$restaurant_name"
        },
        "count": {"$sum": 1}
    }},
    {"$sort": {"count": -1}}
])
```
"""


class MongoDBQueryInput(BaseModel):
    """Input for MongoDB query tool."""
    query_code: str = Field(description="Python code that uses mongo.db to query the database")


class MongoDBQueryTool(BaseTool):
    """Tool for executing MongoDB queries using Python code."""

    name: str = "mongodb_query"
    description: str = """
    Execute MongoDB queries using Python code.

    The code should use the mongo.db object to query collections.

    EXPLORATION WORKFLOW (follow this order):
    1. START with COUNT: mongo.db.collection.count_documents(filter) - understand data size
    2. THEN get SAMPLE: list(mongo.db.collection.find(filter).limit(5-10)) - examine structure
    3. FINALLY use AGGREGATION or targeted queries with filters

    IMPORTANT RULES:
    - NEVER fetch all records without .limit() - you will get an error if >500 results
    - Use .count_documents() to understand data volume before fetching
    - Start with small samples (.limit(5-10)) to explore data structure
    - Use aggregation pipelines for analysis, not fetching all records
    - Project only needed fields: find({...}, {"field1": 1, "field2": 1})

    Good Examples:
    - mongo.db.restaurantsFromPosts.count_documents({"status": "restaurant_not_found"})
    - list(mongo.db.restaurantsFromPosts.find({"status": "restaurant_not_found"}).limit(5))
    - list(mongo.db.posts.aggregate([{"$match": {...}}, {"$group": {...}}, {"$limit": 100}]))

    Bad Examples:
    - list(mongo.db.restaurantsFromPosts.find({"status": "restaurant_not_found"}))  # NO LIMIT!

    Returns the query results as JSON or error message if too many results.
    """
    args_schema: Type[BaseModel] = MongoDBQueryInput
    
    def _run(self, query_code: str) -> str:
        """Execute the MongoDB query and return results."""
        try:
            # Strip markdown code blocks if present
            query_code = query_code.strip()
            if query_code.startswith('```'):
                # Remove opening code fence (```python or just ```)
                lines = query_code.split('\n')
                lines = lines[1:]  # Remove first line with ```
                if lines and lines[-1].strip() == '```':
                    lines = lines[:-1]  # Remove closing ```
                query_code = '\n'.join(lines).strip()

            # Create a safe execution environment with only the mongo client
            safe_globals = {
                'mongo': mongo,
                'list': list,
                'dict': dict,
                'str': str,
                'int': int,
                'float': float,
                'bool': bool,
                'None': None,
                'True': True,
                'False': False,
            }

            # First, try to evaluate as a single expression
            result = None
            try:
                result = eval(query_code, safe_globals)
            except:
                # If that fails, execute as statements and look for results
                exec_result = {}
                exec(query_code, safe_globals, exec_result)

                # Get the result from the execution
                # Look for common variable names that might contain results
                for var_name in ['result', 'data', 'query_result', 'output']:
                    if var_name in exec_result:
                        result = exec_result[var_name]
                        break

                # If no specific result variable found, try to get the last expression
                if result is None:
                    # Try to evaluate the last line as an expression
                    lines = query_code.strip().split('\n')
                    if lines:
                        last_line = lines[-1].strip()
                        if not last_line.startswith('#') and not last_line.startswith('import'):
                            try:
                                result = eval(last_line, safe_globals)
                            except:
                                pass
            
            # Convert result to JSON-serializable format
            if result is not None:
                # Handle MongoDB cursor objects
                if hasattr(result, '__iter__') and not isinstance(result, (str, dict, list)):
                    result = list(result)

                # Check result size and provide intelligent feedback
                MAX_RESULTS = 50  # Conservative limit to encourage better queries
                result_count = None
                was_truncated = False

                if isinstance(result, list):
                    result_count = len(result)

                    # If results are large, strongly encourage the agent to reconsider
                    if result_count > 500:
                        return f"""⚠️ QUERY RETURNED TOO MANY RESULTS ({result_count} records)

This will cause rate limiting and performance issues. Instead of fetching all records, please:

1. First get a COUNT: mongo.db.collection.count_documents({{"filter": "value"}})
2. Then get a SAMPLE: list(mongo.db.collection.find({{"filter": "value"}}).limit(10))
3. Or use AGGREGATION to get summary statistics

DO NOT fetch all {result_count} records. Reformulate your query to get insights without fetching everything."""

                    elif result_count > MAX_RESULTS:
                        # Truncate but warn strongly
                        result = result[:MAX_RESULTS]
                        was_truncated = True

                # Convert ObjectId and other MongoDB types to strings
                def convert_mongo_types(obj):
                    if hasattr(obj, '__dict__'):
                        return str(obj)
                    elif isinstance(obj, dict):
                        return {k: convert_mongo_types(v) for k, v in obj.items()}
                    elif isinstance(obj, list):
                        return [convert_mongo_types(item) for item in obj]
                    else:
                        return obj

                result = convert_mongo_types(result)

                # Add truncation warning if results were limited
                output = json.dumps(result, indent=2, default=str)
                if was_truncated:
                    warning = f"\n\n⚠️ SHOWING ONLY {MAX_RESULTS} OF {result_count} RESULTS\n\nThis is a sample. To work with all {result_count} records:\n1. First understand the data with this sample\n2. Then use count_documents() for totals\n3. Use aggregation pipelines for analysis\n4. Or add filters to get specific subsets\n\nDO NOT try to fetch all {result_count} records at once."
                    output += warning

                return output
            else:
                return "Query executed successfully but no result was captured. Make sure to assign the result to a variable or return it directly."
                
        except Exception as e:
            error_msg = f"Error executing MongoDB query: {str(e)}\nTraceback: {traceback.format_exc()}"
            return error_msg
    
    async def _arun(self, query_code: str) -> str:
        """Async version of the tool (not implemented)."""
        return self._run(query_code)


class PythonExecutorInput(BaseModel):
    """Input for Python executor tool."""
    code: str = Field(description="Python code to execute")


class PythonExecutorTool(BaseTool):
    """Tool for executing Python code for data analysis."""

    name: str = "python_executor"
    description: str = """
    Execute Python code for data transformation and analysis.
    
    You can use this to process data from MongoDB queries, perform calculations,
    create visualizations, or any other data analysis tasks.
    
    The code should be self-contained and return results that can be displayed.
    """
    args_schema: Type[BaseModel] = PythonExecutorInput
    
    def _run(self, code: str) -> str:
        """Execute Python code and return results."""
        try:
            # Strip markdown code blocks if present
            code = code.strip()
            if code.startswith('```'):
                # Remove opening code fence (```python or just ```)
                lines = code.split('\n')
                lines = lines[1:]  # Remove first line with ```
                if lines and lines[-1].strip() == '```':
                    lines = lines[:-1]  # Remove closing ```
                code = '\n'.join(lines).strip()

            # Create a safe execution environment
            safe_globals = {
                'mongo': mongo,
                'list': list,
                'dict': dict,
                'str': str,
                'int': int,
                'float': float,
                'bool': bool,
                'None': None,
                'True': True,
                'False': False,
                'len': len,
                'sum': sum,
                'max': max,
                'min': min,
                'sorted': sorted,
                'enumerate': enumerate,
                'zip': zip,
                'range': range,
            }
            
            # Execute the code
            exec_result = {}
            exec(code, safe_globals, exec_result)
            
            # Look for common result variables
            for var_name in ['result', 'data', 'output', 'analysis']:
                if var_name in exec_result:
                    result = exec_result[var_name]
                    return str(result)
            
            return "Code executed successfully but no result variable found."
            
        except Exception as e:
            error_msg = f"Error executing Python code: {str(e)}\nTraceback: {traceback.format_exc()}"
            return error_msg
    
    async def _arun(self, code: str) -> str:
        """Async version of the tool (not implemented)."""
        return self._run(code)


class MongoDBAgent:
    """LangChain ReAct agent specialized for MongoDB querying and data analysis."""
    
    def __init__(self, anthropic_api_key: str, model: str = "claude-3-5-sonnet-20241022", langsmith_config: dict = None):
        """Initialize the MongoDB agent."""
        # Set API key in environment for ChatAnthropic
        os.environ["ANTHROPIC_API_KEY"] = anthropic_api_key

        # Setup LangSmith tracing - use existing tracer if available
        self.tracer = None
        if langsmith_config and langsmith_config.get("tracing") and langsmith_config.get("api_key"):
            # Set the API key in environment
            os.environ["LANGSMITH_API_KEY"] = langsmith_config["api_key"]
            # Only create a new tracer if we don't have one already
            if not hasattr(self, '_existing_tracer'):
                self.tracer = LangChainTracer(project_name=langsmith_config["project"])

        # Pass callbacks to LLM
        callbacks = [self.tracer] if self.tracer else []
        self.llm = ChatAnthropic(
            model=model,
            temperature=0.1,
            max_tokens=4000,
            callbacks=callbacks
        )

        # Create tools list
        self.tools = [
            MongoDBQueryTool(),
            PythonExecutorTool()
        ]

        # Create the system prompt
        system_prompt_text = self._create_system_prompt()

        # Escape curly braces in the system prompt for template compatibility
        # Double all curly braces to escape them in the template
        escaped_system_prompt = system_prompt_text.replace("{", "{{").replace("}", "}}")

        # Create ReAct prompt template
        template = escaped_system_prompt + """

Answer the following question as best you can. You have access to the following tools:

{tools}

Use the following format:

Question: the input question you must answer
Thought: you should always think about what to do
Action: the action to take, should be one of [{tool_names}]
Action Input: the input to the action
Observation: the result of the action
... (this Thought/Action/Action Input/Observation can repeat N times)
Thought: I now know the final answer
Final Answer: the final answer to the original input question

Begin!

Question: {input}
Thought:{agent_scratchpad}"""

        prompt = PromptTemplate.from_template(template)

        # Create the ReAct agent
        agent = create_react_agent(self.llm, self.tools, prompt)

        # Create agent executor with tracer callbacks
        self.agent_executor = AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=False,  # Disable verbose output for MCP server compatibility
            handle_parsing_errors=True,
            max_iterations=15,  # Increased for complex multi-join queries
            max_execution_time=60,  # Add timeout of 60 seconds
            callbacks=callbacks
        )
    
    def _create_system_prompt(self) -> str:
        """Create the system prompt with database schema."""
        prompt = """You are an expert MongoDB analyst and data scientist. You have access to a MongoDB database containing social media content about restaurants and food creators.

{schema}

You have access to the following tools:
- mongodb_query: Execute MongoDB queries using Python code with mongo.db
- python_executor: Execute Python code for data transformation and analysis

When answering questions, follow this EXPLORATION WORKFLOW:
1. EXPLORE: Start with count_documents() to understand data size
2. SAMPLE: Get 5-10 sample records with .limit() to examine structure
3. ANALYZE: Use aggregation pipelines or targeted queries for insights
4. REPORT: Provide clear, actionable insights based on the data

CORRELATION AND RELATIONSHIP ANALYSIS:
When answering questions about relationships or correlations:
1. IDENTIFY the data path through collections
   - "restaurant_not_found by creator" = restaurantsFromPosts → posts → creators
2. PLAN the aggregation pipeline
   - Match: filter initial collection
   - Lookup: join related collections (can chain multiple)
   - Unwind: flatten joined arrays
   - Group: aggregate by target entity
   - Sort: order results
3. EXECUTE with proper ObjectId handling
4. ANALYZE results for patterns
5. REPORT with specific numbers and rankings

For questions containing "correlation", "which creators", "by creator", "per user":
- These require GROUP BY aggregation
- Always end with $sort to show rankings
- Limit results to top 10-20 for readability

CRITICAL QUERY BEST PRACTICES:
- NEVER run queries without .limit() unless you know the result is small (<50 records)
- ALWAYS count first: mongo.db.collection.count_documents(filter)
- ALWAYS sample before fetching: .limit(5-10) for exploration
- If you get a "TOO MANY RESULTS" error, you MUST reformulate your query
- Use aggregation pipelines ($group, $project, $match) for analysis, not list()
- Project only needed fields: find({{...}}, {{"field1": 1, "field2": 1}})

Example workflow for "Is there correlation between restaurant_not_found and creators?":
1. count = mongo.db.restaurantsFromPosts.count_documents({{"status": "restaurant_not_found"}})
   # Result: 187 records
2. sample = list(mongo.db.restaurantsFromPosts.find({{"status": "restaurant_not_found"}}).limit(2))
   # Verify post_id field exists
3. Use aggregation to join and group:
   results = list(mongo.db.restaurantsFromPosts.aggregate([
     {{"$match": {{"status": "restaurant_not_found"}}}},
     {{"$lookup": {{"from": "posts", "localField": "post_id", "foreignField": "_id", "as": "post"}}}},
     {{"$unwind": "$post"}},
     {{"$lookup": {{"from": "creators", "localField": "post.creator_id", "foreignField": "_id", "as": "creator"}}}},
     {{"$unwind": "$creator"}},
     {{"$group": {{"_id": "$creator.username", "count": {{"$sum": 1}}}}}},
     {{"$sort": {{"count": -1}}}},
     {{"$limit": 10}}
   ]))
4. Report: "Creator @alice has 45 failed restaurants, @bob has 32, @carol has 18..."

Always use proper MongoDB query syntax and Python best practices. When querying, consider:
- Using appropriate indexes and filters for performance
- Joining related collections when needed
- Getting counts and samples BEFORE fetching large datasets
- Converting MongoDB ObjectIds to strings for JSON serialization

Be thorough in your analysis and provide detailed, actionable insights.

IMPORTANT:
-The city boundaries collection provides the coordinates that define a city. Do not use a city in places collection. Instead, in order to tell
what city a place/restaurant belongs to, you need to first check against city boundaries to see if the place/restaurant is within the city boundaries.

OBJECTID HANDLING FOR JOINS:
- Pay close attention to the ObjectID fields identified in the database schema
- When using $lookup, ensure field types match exactly:
  - restaurantsFromPosts.post_id is stored as ObjectId
  - posts._id is ObjectId  
  - posts.creator_id is ObjectId
  - creators._id is ObjectId
- If joins return empty results, verify both fields are ObjectId type
- Use localField and foreignField correctly in $lookup operations
- Example: {{"$lookup": {{"from": "posts", "localField": "post_id", "foreignField": "_id", "as": "post"}}}}
"""
        return prompt.format(schema=DATABASE_SCHEMA)
    
    def query(self, question: str) -> str:
        """Query the agent with a natural language question."""
        try:
            # Invoke the agent with input
            result = self.agent_executor.invoke({"input": question})

            # Extract the output
            if isinstance(result, dict) and "output" in result:
                return result["output"]

            return "No response generated"
        except Exception as e:
            return f"Error processing query: {str(e)}"
    
    def get_available_tools(self) -> List[BaseTool]:
        """Get list of available tools."""
        return self.tools


def create_mongodb_agent(anthropic_api_key: str, model: str = "cclaude-3-7-sonnet-20250219", langsmith_config: dict = None) -> MongoDBAgent:
    """Factory function to create a MongoDB agent."""
    return MongoDBAgent(anthropic_api_key, model, langsmith_config)


if __name__ == "__main__":
    # Test the agent
    agent = create_mongodb_agent(os.getenv("ANTHROPIC_API_KEY"))
    result = agent.query("How many creators are in the database?")
    print("Test result:")
    print(result)
