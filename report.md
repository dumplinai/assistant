# MongoDB Agent Prompt Engineering Analysis Report

## Executive Summary

The MongoDB agent failed to perform proper relational analysis when asked about correlations between `restaurant_not_found` status and creators. Instead of executing the correct multi-collection join (restaurantsFromPosts → posts → creators), the agent provided a superficial analysis without aggregating data by creator.

**Expected Query Pattern:**
```
restaurantsFromPosts (status="restaurant_not_found")
  → JOIN posts (on post_id)
  → JOIN creators (on creator_id)
  → GROUP BY creator
  → COUNT per creator
```

**What the Agent Should Have Done:**
1. Count total records with `restaurant_not_found` status (187 records)
2. Sample a few records to understand structure
3. Execute aggregation pipeline to join across all three collections
4. Group by creator and count failures per creator
5. Report which creators have the most failures

---

## Critical Prompt Engineering Issues

### 1. **Missing Multi-Collection Join Examples** (HIGH PRIORITY)

**Location:** `DATABASE_SCHEMA` lines 139-176

**Problem:** The schema includes only 2-collection join examples, but your use case requires a 3-collection join.

**Current Examples:**
- posts → engagement (2 collections)
- restaurantsFromPosts → places (2 collections)

**Missing Example:**
- restaurantsFromPosts → posts → creators (3 collections) ❌

**Impact:** The agent doesn't know how to chain multiple $lookup operations.

**Fix Required:**
```python
### Analyze restaurants by creator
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
        "_id": "$creator.username",
        "failed_restaurant_count": {"$sum": 1}
    }},
    {"$sort": {"failed_restaurant_count": -1}}
])
```

---

### 2. **Weak Guidance on Correlation Analysis** (HIGH PRIORITY)

**Location:** System prompt lines 488-505

**Problem:** The workflow emphasizes COUNT → SAMPLE → ANALYZE, but doesn't explicitly guide the agent on HOW to analyze correlations or relationships.

**Current Guidance:**
```
EXPLORATION WORKFLOW:
1. EXPLORE: Start with count_documents()
2. SAMPLE: Get 5-10 sample records
3. ANALYZE: Use aggregation pipelines
4. REPORT: Provide insights
```

**Issue:** "ANALYZE" is too vague for correlation questions.

**Recommended Addition:**
```
CORRELATION ANALYSIS WORKFLOW:
When asked about relationships or correlations between entities:
1. IDENTIFY the relationship path through the schema
   - Example: "restaurants → posts → creators" requires 2 lookups
2. START with count to understand volume
3. SAMPLE to verify field availability
4. BUILD aggregation pipeline with:
   - $match to filter
   - $lookup for each join
   - $group to aggregate by target entity
   - $sort to find patterns
5. REPORT with specific numbers per entity

Example: "Which creators have most restaurant_not_found?"
- Match status = "restaurant_not_found"
- Lookup posts collection on post_id
- Lookup creators collection on creator_id
- Group by creator username
- Count occurrences per creator
- Sort descending
```

---

### 3. **No Explicit Instruction for GROUP BY Analysis** (MEDIUM PRIORITY)

**Location:** Tool description lines 188-214

**Problem:** The tool description mentions aggregation pipelines but never explicitly shows $group operations.

**Current Examples:**
```python
list(mongo.db.posts.aggregate([{"$match": {...}}, {"$group": {...}}, {"$limit": 100}]))
```

**Issue:** The `{"$group": {...}}` is shown but never explained.

**Recommended Addition:**
```
AGGREGATION PATTERNS:

COUNT BY CATEGORY:
mongo.db.restaurantsFromPosts.aggregate([
    {"$match": {"status": "restaurant_not_found"}},
    {"$group": {
        "_id": "$restaurant_name",
        "count": {"$sum": 1}
    }},
    {"$sort": {"count": -1}},
    {"$limit": 20}
])

COUNT AFTER JOIN:
mongo.db.restaurantsFromPosts.aggregate([
    {"$lookup": {"from": "posts", ...}},
    {"$group": {
        "_id": "$post.creator_id",
        "failure_count": {"$sum": 1}
    }}
])
```

---

### 4. **ObjectId Handling Not Reinforced in Join Context** (MEDIUM PRIORITY)

**Location:** Lines 113, 68, 516-518

**Problem:** The schema warns about ObjectIds, but doesn't explain how this affects joins.

**Current Warning:**
```
- `post_id`: References `posts._id`
- Pay close attention to the ObjectID fields
```

**Issue:** The agent might not realize that `post_id` in restaurantsFromPosts needs to match `_id` in posts as ObjectId types.

**Recommended Addition:**
```
IMPORTANT JOIN CONSIDERATIONS:
- When using $lookup, ensure field types match
- restaurantsFromPosts.post_id is stored as ObjectId
- posts._id is ObjectId
- If joins return empty, verify both fields are ObjectId type
- Use localField and foreignField correctly in $lookup
```

---

### 5. **Example Query Doesn't Match User's Question Pattern** (HIGH PRIORITY)

**Location:** Lines 502-505

**Current Example:**
```
Example workflow for "How many restaurants have status 'not_found'?":
1. count = mongo.db.restaurantsFromPosts.count_documents({"status": "restaurant_not_found"})
2. sample = list(mongo.db.restaurantsFromPosts.find({"status": "restaurant_not_found"}).limit(3))
3. Report: "There are X restaurants with status 'not_found'. Here are 3 examples: ..."
```

**Issue:** This only shows COUNTING, not CORRELATION ANALYSIS.

**User's Actual Question:**
> "Is there any correlation between the restaurants from post that status restaurant_not_found to any creators?"

**The Example Should Be:**
```
Example workflow for "Which creators have correlation with restaurant_not_found status?":
1. count = mongo.db.restaurantsFromPosts.count_documents({"status": "restaurant_not_found"})
2. sample = list(mongo.db.restaurantsFromPosts.find({"status": "restaurant_not_found"}).limit(2))
3. aggregation = mongo.db.restaurantsFromPosts.aggregate([
     {"$match": {"status": "restaurant_not_found"}},
     {"$lookup": {"from": "posts", "localField": "post_id", "foreignField": "_id", "as": "post"}},
     {"$unwind": "$post"},
     {"$lookup": {"from": "creators", "localField": "post.creator_id", "foreignField": "_id", "as": "creator"}},
     {"$unwind": "$creator"},
     {"$group": {"_id": "$creator.username", "count": {"$sum": 1}}},
     {"$sort": {"count": -1}},
     {"$limit": 10}
   ])
4. Report: "Creator X has Y failed restaurants, Creator Z has W failed restaurants..."
```

---

### 6. **Max Iterations Too Low for Complex Queries** (LOW PRIORITY)

**Location:** Line 473

**Current Setting:**
```python
max_iterations=10
```

**Problem:** Complex analysis requiring:
- Initial count
- Sample query
- Multi-collection aggregation
- Data processing
- Final report

Could easily exceed 10 iterations if the agent makes mistakes or needs to explore.

**Recommendation:** Increase to 15 for correlation/analysis queries.

---

## Actionable Recommendations

### Immediate (This Week)

1. **Add 3-Collection Join Example to DATABASE_SCHEMA**
   - Add "Analyze restaurants by creator" pattern
   - Show complete restaurantsFromPosts → posts → creators pipeline
   - Include $group and $sort operations

2. **Enhance Example Workflow**
   - Replace simple count example with correlation analysis example
   - Show the exact query pattern for "correlation between X and Y" questions
   - Make it match real user questions

3. **Add Correlation Analysis Section to System Prompt**
   - Create explicit "When analyzing correlations..." section
   - Define step-by-step process for relationship queries
   - Include relationship path identification

### Short-Term (This Month)

4. **Create Query Pattern Library**
   - Add section "COMMON ANALYSIS PATTERNS"
   - Include: GROUP BY, COUNT PER ENTITY, MULTI-LOOKUP, SORTING
   - Provide 5-10 complete working examples

5. **Strengthen Aggregation Pipeline Guidance**
   - Explain each stage: $match, $lookup, $unwind, $group, $sort, $limit
   - Show when to use each stage
   - Provide decision tree for pipeline construction

6. **Add Validation Rules**
   - Teach agent to verify join results aren't empty
   - Add guidance on troubleshooting empty lookups
   - Include ObjectId type checking

### Long-Term (Next Quarter)

7. **Implement Few-Shot Learning**
   - Collect real user questions and correct query patterns
   - Add 10-15 real examples to the prompt
   - Create category-based examples (correlation, trend, comparison, etc.)

8. **Add Query Plan Validation**
   - Before executing complex queries, require agent to:
     a. State the relationship path
     b. List collections to join
     c. Define grouping strategy
     d. Predict output structure
   - Add validation step in workflow

9. **Create Debugging Prompts**
   - If aggregation returns 0 results, prompt agent to:
     - Check field types
     - Verify collection relationships
     - Sample individual collections
     - Test joins incrementally

---

## Specific Code Changes Required

### Change 1: Update DATABASE_SCHEMA (Lines 139-176)

**Add after line 175:**
```python
### Analyze which creators have restaurants with specific status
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

### Change 2: Update System Prompt (After line 492)

**Add new section:**
```python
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
```

### Change 3: Update Example (Lines 502-505)

**Replace with:**
```python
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
```

### Change 4: Increase max_iterations (Line 473)

```python
max_iterations=15,  # Increased for complex multi-join queries
```

---

## Testing Recommendations

After implementing changes, test with these questions:

1. **Direct Correlation:** "Is there correlation between restaurant_not_found and creators?"
   - Expected: Multi-lookup aggregation with GROUP BY creator

2. **Top N Query:** "Which 5 creators have the most restaurant_not_found?"
   - Expected: Same as above with $limit: 5

3. **Filtered Correlation:** "Which Miami creators have restaurant_not_found issues?"
   - Expected: Additional $match or $lookup with city_boundaries

4. **Reverse Correlation:** "Do certain restaurant names fail more with specific creators?"
   - Expected: GROUP BY both creator and restaurant_name

5. **Time-Based:** "Has the restaurant_not_found rate increased for any creators?"
   - Expected: GROUP BY creator and time period

---

## Success Metrics

Track these to measure improvement:

1. **Query Correctness Rate:** % of correlation questions that use multi-collection aggregation
   - Target: >90%

2. **Avg Actions to Answer:** Number of tool calls needed for correlation queries
   - Current: Unknown (likely >8)
   - Target: 4-6 (count, sample, aggregate, report)

3. **User Satisfaction:** Questions requiring follow-up clarification
   - Current: High (your question required explanation)
   - Target: <20%

4. **Failed Queries:** Queries returning 0 results or generic answers
   - Current: Your query failed properly
   - Target: <10%

---

## Conclusion

The MongoDB agent's prompt engineering lacks:
1. **Multi-collection join examples** - Critical gap
2. **Correlation analysis workflow** - Missing entirely
3. **GROUP BY patterns** - Not explained
4. **Real-world question alignment** - Examples don't match usage

**Priority Actions:**
1. Add 3-collection join example ✓ (2 hours)
2. Add correlation workflow ✓ (1 hour)
3. Update example to match real question ✓ (30 mins)
4. Increase iterations ✓ (5 mins)

**Total Implementation Time:** ~4 hours

**Expected Impact:**
- 70-80% reduction in incorrect correlation analyses
- Agent will naturally chain lookups for multi-collection questions
- Better handling of "by creator", "per user", "correlation" questions

---

## Appendix: Correct Query for Your Question

```python
# Question: "Is there correlation between restaurant_not_found and creators?"

# Step 1: Get total count
count = mongo.db.restaurantsFromPosts.count_documents({"status": "restaurant_not_found"})
# Result: 187

# Step 2: Analyze by creator
results = list(mongo.db.restaurantsFromPosts.aggregate([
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
            "username": "$creator.username",
            "creator_id": "$creator._id"
        },
        "failed_restaurant_count": {"$sum": 1},
        "failed_restaurants": {"$push": "$restaurant_name"}
    }},
    {"$sort": {"failed_restaurant_count": -1}}
]))

# Step 3: Analyze distribution
total_creators = len(results)
avg_failures = 187 / total_creators if total_creators > 0 else 0
max_failures = results[0]["failed_restaurant_count"] if results else 0

# Step 4: Report findings
# "Analysis of 187 restaurant_not_found entries across X creators:
#  - @creator1: 45 failures (24% of total)
#  - @creator2: 32 failures (17% of total)
#  - Average: Y failures per creator
#  - Conclusion: Strong correlation - top 3 creators account for 50% of failures"
```

This is what the agent should have done automatically.
