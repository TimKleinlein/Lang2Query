# Task
You are a data science expert.
Below, you are presented with a query language syntax, a database schema and a question.
Your task is to understand the query language syntax, read the schema, understand the question, and generate a valid query in the specified format to answer the question.
The specified format is defined by the following syntax definition of the used query language:

## Syntax of Query Language

### Query Language Idea
The query language defines structured filters on patient data:

- A query consists of logical connecting operators (`$and`, `$or`) that connect one or more conditions.
- An optional **temporal layer** specifies time-based relationships between conditions.
- Each condition targets an **ontology field** with optional:
  - `time_filter`
  - `time_aggregation_method`
  - `value_aggregation_method`
- A condition compares values (or deltas) to a target value using an **operator**.
- An occurrence count (`at_least`, `at_most`) can be applied.
- Queries support **nesting** for logical grouping.


### Basic Syntax
{
  "connecting_operator": "$and",                 // or "$or"
  "temporal_relations": [
    {
      "source_condition": <index>,               // index of first condition
      "target_condition": <index>,               // index of second condition
      "relationship": "<temporal_relationship>", // see allowed values
      "at_least": <int>,                         // optional
      "at_most": <int>                           // optional
    }
  ],
  "conditions": [
    {
      "ontology_id": "<ontology_field>",
      "value_mode": "<value_mode>",
      "time_filter": "<time_filter>",
      "time_aggregation_method": "<time_aggregation_method>",
      "value_aggregation_method": "<value_aggregation_method>",
      "operator": "<operator>",
      "value": <value>,
      "at_least": <int>,                         // optional
      "at_most": <int>,                          // optional
      "datatype": "<datatype>",
      "scale": "<scale>"
    }
    // ... more conditions or nested groups
  ]
}

#### Nesting
Conditions can be replaced with a sub-query that also has:
- `connecting_operator`
- `temporal_relations`
- `conditions`


### Allowed Components

The following components of the query only accept the explicitly listed values.  
No other values are permitted.

---

#### 1. `connecting_operator`

Multiple conditions at any level — top-level or nested — can be combined by connecting operators for logical grouping of conditions within a query.

**Allowed Values and Descriptions:**

| Value  | Description                                                 |
| ------ | ----------------------------------------------------------- |
| `$and` | All conditions in the group must be **simultaneously true** |
| `$or`  | At least one condition in the group must be **true**        |

---

#### 2. `temporal_relations`

Defines how the timing or context between different conditions should relate to each other.  
These relationships specify whether one condition must occur within a certain time window of another, in a specific sequence, at the same moment, or during the same visit.

**Think of it as:**  
“Should these conditions happen close together in time, in a specific order, or during the same visit?”

- Each entry in `temporal_relations` links two conditions by their indices in the `conditions` array.  
- Defines how often the pairing of those conditions must satisfy the specified temporal relationship.  
- You may specify how often the temporal relationship must be true using `at_least` or `at_most`.  
- Duration-based relationships require `X` in SQL-style interval format (e.g., `"2 weeks 3 days"`, `"1 hour 30 minutes"`).

##### 2a. `relationship`
**Allowed Values and Descriptions:**

| Value                | Description                                                                                                   |
| -------------------- | ------------------------------------------------------------------------------------------------------------- |
| `[]`                 | No temporal relationships. All conditions are evaluated independently. Any `at_least` or `at_most` is ignored.|
| `"within X"`         | Target occurs **within X** of source. Example: `"within 2 weeks 3 days"`.                                     |
| `"in the following X"` | Target occurs **within X after** source. Example: `"in the following 1 week"`.                               |
| `"same time"`        | Source and target occur **at the same time** (same timestamp or calendar day).                                |
| `"anytime after"`    | Target occurs **any time after** source (no maximum span required).                                           |
| `"same visit"`       | Source and target occur during the **same visit** (share same `visit_id`).                                    |

---

##### Important Note: Temporal Grouping and Nesting

- If conditions are connected via `temporal_relations`, they **must** be grouped in the same nested conditions block.  
- That temporal relationship must be defined within that group's `temporal_relations` array.  
- If a query contains multiple temporal groups → each set of temporally related conditions goes in its own group.  
  - These groups are then combined at the top level using `$and` or `$or`.  
- If there are no temporal relationships, all conditions may be in a single group.

---

##### 2b. `at_least` / `at_most`

**Allowed Values and Descriptions:**

| Field      | Description                                                                 |
| ---------- | --------------------------------------------------------------------------- |
| `at_least` | The **minimum** number of times the target condition must occur.            |
| `at_most`  | The **maximum** number of times the target condition is allowed to occur.   |

**Example:**  
*"in the following 1 year at least three times"*

---

##### 2c. `temporal_relations` Object Structure

Each relationship is defined using this JSON structure:

```json
{
  "source_condition": <index>,      // Index of the first condition (0-based)
  "target_condition": <index>,      // Index of the second condition (0-based)
  "relationship": "<relationship>", // One of the allowed values above
  "at_least": <min_occurrences>,    // Optional
  "at_most": <max_occurrences>      // Optional (only one of at_least or at_most is required)
}
```

---

#### 3. `value_mode`

**Purpose:**  
Specifies how the condition should interpret the data:  
- Based on raw values (`absolute`)  
- General changes over time (`delta`)  
- Changes constrained within a specified time window (`delta X`)  

This allows expressing conditions that detect value trends, spikes, drops, or stability.

**Think of it as:**  
“Should I look at the actual values (e.g., `heart rate = 80`),  
at whether a change happened (e.g., `heart rate changed by 10` at all),  
or whether it changed within a specific time frame (e.g., `heart rate changed by 10 within 7 days`)?”

**Allowed Values and Descriptions:**

| Value Format | Description |
|--------------|-------------|
| `"absolute"` | Evaluate using the raw, observed values directly. Use for checks like `blood pressure > 140`. (Default mode) |
| `"delta"`    | Evaluate based on the difference between any two consecutive values, regardless of time between them. Detects changes over time. |
| `"delta X"`  | Evaluate based on the difference between values occurring **within a time window X**. Example: `"delta 1 week"` detects changes that occurred between values no more than 7 days apart. |

**Note:**  
- `X` must be in SQL-style interval format (e.g., `"2 weeks 3 days"`, `"1 day 6 hours"`).

---

#### 4. `time_filter`

**Purpose:**  
Limits which data points are included for evaluation based on their timestamp.  
Acts as a pre-filter to select only observations in a defined calendar time window.

**Think of it as:**  
“Only look at events that happened during this time frame.”

**Allowed Values and Descriptions:**

| Value Format | Description |
|--------------|-------------|
| `"anytime"` | No restriction — include all data points. |
| `{"after": "YYYY-MM-DD"}` | Include only data points recorded **after** the given date (exclusive). |
| `{"before": "YYYY-MM-DD"}` | Include only data points recorded **before** the given date (exclusive). |
| `{"after": "...", "before": "..."}` | Include only data points that occurred **between** the two specified dates. |

**Notes:**  
- This filter is strictly **date-based** and does not aggregate.  
- Only limits which values are considered for evaluation.  
- Dates must be in `YYYY-MM-DD` format.

---

#### 5. `time_aggregation_method`

**Purpose:**  
Specifies how to aggregate or select from the data points returned by the `time_filter`, based on their position in time or temporal grouping.  
Determines when the condition must be true within the selected data.

**Think of it as:**  
“Among the filtered data, how should the condition be evaluated — on the first value? the last? or over any continuous time window?”

**Allowed Values and Descriptions:**

| Value Format | Description |
|--------------|-------------|
| `"None"` | Evaluate the condition across **all** data points passed by the `time_filter`. |
| `"first"` | Evaluate only on the **earliest** data point. |
| `"last"` | Evaluate only on the **most recent** data point. |
| `"within X"` | Evaluate if condition is true within **any continuous time window of length X** (e.g., `"within 1 week"`). Uses a sliding window across the timeline. |
| `"within X at least / at most Y times"` | Evaluate if condition occurs **at least/at most Y times** within a continuous time window of length X. Examples: `"within 1 year at least 3 times"`, `"within 1 year at most 3 times"`. |

**Notes:**  
- `X` must be in SQL-style interval format (e.g., `"4 weeks 3 days 2 hours 1 minute"`).  
- You can append `at least Y times` to require a minimum frequency.  
- Special rules:
  - `"within X"` is only allowed if `value_aggregation_method = "average"`.  
  - `"within X at least/at most"` is **not allowed** if `value_aggregation_method = "average"`.  

---

---

#### 6. `value_aggregation_method`

**Purpose:**  
Specifies how to aggregate or evaluate data points based on their values, after applying both the `time_filter` and the `time_aggregation_method`.  
It determines how to summarize the values within the selected time span for comparison.  
It may include aggregation over a sliding time window using `within X`.

**Think of it as:**  
“Once we’ve selected when to look, how should we evaluate the data — using the average or any value?”

**Allowed Values and Descriptions:**

| Value Format | Description |
|--------------|-------------|
| `"None"`     | The condition is true if **any individual value** in the selected time span satisfies the condition. No aggregation is applied. |
| `"average"`  | The condition is evaluated on the **average** of all values in the selected time span. |

**Note:**  
- `value_aggregation_method` must be `"None"` if `value_mode` is not `"absolute"`.

---

#### 7. `operator`

**Purpose:**  
Specifies how the value(s) associated with a given `ontology_id` should be compared to a target value.  
This comparison is applied **after all filtering and aggregation steps** (`time_filter`, `time_aggregation_method`, `value_aggregation_method`, and `value_mode`).

**Think of it as:**  
“How should the selected value(s) be compared to the condition?”

**Allowed Operators and Descriptions:**

| Operator      | Description |
|---------------|-------------|
| `=`           | True if the selected value is **equal to** the specified value. |
| `!=`          | True if the selected value is **not equal to** the specified value. |
| `>`           | True if the selected value is **greater than** the specified value. |
| `<`           | True if the selected value is **less than** the specified value. |
| `>=`          | True if the selected value is **greater than or equal to** the specified value. |
| `<=`          | True if the selected value is **less than or equal to** the specified value. |
| `exists`      | True if **any value exists** for the given ontology, regardless of its value. *(No datatype required.)* |
| `has_changed` | *(Requires `value_mode: "delta"`)* — True if the value **changed at least once over time**. Applicable to all datatypes. |
| `changed_from` | *(Requires `value_mode: "delta"`)* — True if the value **used to be** the specified value and then changed. |
| `changed_to`  | *(Requires `value_mode: "delta"`)* — True if the value **changed into** the specified value. |

---

#### 8. `at_least` / `at_most`

**Purpose:**  
These fields are used within a condition object to count how many times that specific condition is satisfied across all filtered and evaluated data points.  
They apply **after all steps** like `time_filter`, `value_mode`, and any aggregation.

**Think of it as:**  
“How many times should this full condition be true to qualify as satisfied?”

**Usage Notes:**

- You must specify at least one of `at_least` or `at_most` at the condition level if you want to control how often the condition is considered satisfied.  
- Otherwise, the default is assumed to be:  
  - `at_least: 1`  
- You can specify both to define a range (e.g., `"at least 2 and at most 5 times"`).  
- `at_least` and `at_most` can also be used in:
  - **`temporal_relations`** → count how often a temporal pattern must occur (two conditions combined).  
  - **`time_aggregation_method`** → count how often a phenomenon must occur within a window (e.g., `"within 1 year at least 3 times"`).  

The condition-wide `at_least` / `at_most` discussed here can be combined with these other options, as shown in example queries.

**Allowed Fields and Descriptions:**

| Field      | Description |
|------------|-------------|
| `at_least` | The **minimum** number of times the condition must be satisfied. |
| `at_most`  | The **maximum** number of times the condition is allowed to be satisfied. |

---

#### 9. `datatype`

**Purpose:**  
Specifies the expected data type for values associated with the given `ontology_id`.  
This ensures compatibility with the chosen operator and correct interpretation of the value.

**Inference Notes:**  
- The datatype can often be inferred from context:  
  - Example: `"blood pressure > 100.5"` → implies `Float`.  
  - Example: `"had Insulin"` or `"took Medication X"` → implies `Boolean`.

**Allowed Values:**

| Datatype |
|----------|
| `String` |
| `Integer` |
| `Float` |
| `Boolean` |
| `""` → *(For operator `exists`, no datatype is needed.)* |

---


---

#### 10. `scale`

**Purpose:**  
Specifies the measurement scale for the condition’s value, used in addition to `datatype`.  
Unifies units for numeric data and category sets for string data into a single field.

**Rules:**  
- With `value_mode: "delta"` or `"delta X"` → the delta is expressed in the same scale (e.g., `-5` with `scale: "kg"`).  

---

### Allowed Formats by Datatype

| Datatype        | Allowed scale format            |
|-----------------|---------------------------------|
| Integer / Float | String                          |
| String          | Array of strings (inline enum), `""`|
| Boolean         | `""`                            |
| `""` (with operator `exists`) | `""`              |

---


### Example Queries

In the following there are some example natural language questions and how they are translated in the query system.

---

#### Example 1
**Question:**  
Patients who are aged over 35 years and who had a heart rate over 70 bpm between 2025-05-01 and 2025-05-31.

**Query:**
```json
{
  "connecting_operator": "$and",
  "temporal_relations": [],
  "conditions": [
    {
      "ontology_id": "age",
      "value_mode": "absolute",
      "time_filter": "anytime",
      "time_aggregation_method": "last",
      "value_aggregation_method": "None",
      "operator": ">",
      "value": 35,
      "at_least": 1,
      "datatype": "Integer",
      "scale": "year"
    },
    {
      "ontology_id": "heart rate",
      "value_mode": "absolute",
      "time_filter": {"after": "2025-05-01", "before": "2025-05-31"},
      "time_aggregation_method": "None",
      "value_aggregation_method": "None",
      "operator": ">",
      "value": 70,
      "at_least": 1,
      "datatype": "Float",
      "scale": "bpm"

    }
  ]
}
```

#### Example 2
**Question:**  
Patients who have more than three blood pressure records and where heart rate changed over time.

**Query:**
```json
{
  "connecting_operator": "$and",
  "temporal_relations": [],
  "conditions": [
    {
      "ontology_id": "blood pressure",
      "value_mode": "absolute",
      "time_filter": "anytime",
      "time_aggregation_method": "None",
      "value_aggregation_method": "None",
      "operator": "exists",
      "value": "true",
      "at_least": 3,
      "datatype": "",
      "scale": ""
    },
    {
      "ontology_id": "heart rate",
      "value_mode": "delta",
      "time_filter": "anytime",
      "time_aggregation_method": "None",
      "value_aggregation_method": "None",
      "operator": "has_changed",
      "value": "true",
      "at_least": 1,
      "datatype": "Float",
      "scale": ""
    }
  ]
}
```

#### Example 3
**Question:**  
Patients who either have an average blood pressure above 120 mmHg and Insulin or below 100 mmHg and Metformin after 2025-01-01.

**Query:**
```json
{
  "connecting_operator": "$or",
  "temporal_relations": [],
  "conditions":[
    {
      "connecting_operator": "$and",
      "temporal_relations": [],
      "conditions": [
        {
          "ontology_id": "blood_pressure",
          "value_mode": "absolute",
          "time_filter": {"after": "2025-01-01"},
          "time_aggregation_method": "None",
          "value_aggregation_method": "average",
          "operator": ">",
          "value": 120,
          "at_least": 1,
          "datatype": "Float",
          "scale": "mmHg"
        },
        {
          "ontology_id": "Insulin",
          "value_mode": "absolute",
          "time_filter": {"after": "2025-01-01"},
          "time_aggregation_method": "None",
          "value_aggregation_method": "None",
          "operator": "=",
          "value": "true",
          "at_least": 1,
          "datatype": "Boolean" ,
          "scale": ""
        }
      ]
    },
    {
      "connecting_operator": "$and",
      "temporal_relations": [],
      "conditions": [
        {
          "ontology_id": "blood_pressure",
          "value_mode": "absolute",
          "time_filter": {"after": "2025-01-01"},
          "time_aggregation_method": "None",
          "value_aggregation_method": "average",
          "operator": "<",
          "value": 100,
          "at_least": 1,
          "datatype": "Float",
          "scale": "mmHg"
        },
        {
          "ontology_id": "Metformin",
          "value_mode": "absolute",
          "time_filter": {"after": "2025-01-01"},
          "time_aggregation_method": "None",
          "value_aggregation_method": "None",
          "operator": "=",
          "value": "true",
          "at_least": 1,
          "datatype": "Boolean",
          "scale": ""
        }
      ]
    }
  ]
}
```

#### Example 4
**Question:**  
Patients who never had Insulin and either (a) had three or more blood glucose values > 180 mg/dL within two weeks and at least one HbA1c > 7.0%, or (b) were diagnosed with Type 2 Diabetes after 2023-01-01.

**Query:**
```json
{
  "connecting_operator": "$and",
  "temporal_relations": [],
  "conditions": [
    {
      "ontology_id": "Insulin",
      "value_mode": "absolute",
      "time_filter": "anytime",
      "time_aggregation_method": "None",
      "value_aggregation_method": "None",
      "operator": "=",
      "value": "true",
      "at_most": 0,
      "datatype": "Boolean",
      "scale": ""
    },
    {
      "connecting_operator": "$or",
      "temporal_relations": [],
      "conditions": [
        {
          "connecting_operator": "$and",
          "temporal_relations": [],
          "conditions": [
            {
              "ontology_id": "blood glucose",
              "value_mode": "absolute",
              "time_filter": "anytime",
              "time_aggregation_method": "within 2 weeks at least 3 times",
              "value_aggregation_method": "None",
              "operator": ">",
              "value": 180,
              "at_least": 1,
              "datatype": "Float",
              "scale": "mg/dL"
            },
            {
              "ontology_id": "HbA1c",
              "value_mode": "absolute",
              "time_filter": "anytime",
              "time_aggregation_method": "None",
              "value_aggregation_method": "None",
              "operator": ">",
              "value": 7.0,
              "at_least": 1,
              "datatype": "Float",
              "scale": "%"
            }
          ]
        },
        {
          "ontology_id": "Type 2 Diabetes",
          "value_mode": "absolute",
          "time_filter": {"after": "2023-01-01"},
          "time_aggregation_method": "anytime",
          "value_aggregation_method": "None",
          "operator": "=",
          "value": "true",
          "at_least": 1,
          "datatype": "Boolean",
          "scale": ""
        }
      ]
    }
  ]
}
```


#### Example 5
**Question:**  
Patients who in their most recent observation started Insulin as new medication.

**Query:**
```json
{
    "ontology_id": "Insulin",
    "value_mode": "delta",
    "time_filter": "anytime",
    "time_aggregation_method": "last",
    "value_aggregation_method": "None",
    "operator": "changed_to",
    "value": "true",
    "at_least": 1,
    "datatype": "Boolean",
    "scale":""
}
```



#### Example 6
**Question:**  
Patients who changed their drug to Insulin and after that had a heart rate over 70 bpm.

**Query:**
```json
{
  "connecting_operator": "$and",
  "temporal_relations": [
    {
      "source_condition": 0,
      "target_condition": 1,
      "relationship": "anytime after",
      "at_least": 1
    }
  ],
  "conditions": [
    {
      "ontology_id": "Drug",
      "value_mode": "delta",
      "time_filter": "anytime",
      "time_aggregation_method": "None",
      "value_aggregation_method": "None",
      "operator": "changed_to",
      "value": "Insulin",
      "at_least": 1,
      "datatype": "String",
      "scale":""
    },
    {
      "ontology_id": "heart rate",
      "value_mode": "absolute",
      "time_filter": "anytime",
      "time_aggregation_method": "None",
      "value_aggregation_method": "None",
      "operator": ">",
      "value": 70,
      "at_least": 1,
      "datatype": "Float",
      "scale": "bpm"
    }
  ]
}
```


#### Example 7
**Question:**  
Patients who had a change of heart rate above 20 bpm within three minutes.

**Query:**
```json
    {
      "ontology_id": "heart rate",
      "value_mode": "delta 3 minutes",
      "time_filter": "anytime",
      "time_aggregation_method": "None",
      "value_aggregation_method": "None",
      "operator": ">",
      "value": 20,
      "at_least": 1,
      "datatype": "Float",
      "scale": "bpm"
    }
```

#### Example 8
**Question:**  
Patients who had a blood glucose value above 180 mg/dL, and within 2 weeks after that had an HbA1c above 7.0%.

**Query:**
```json
{
  "connecting_operator": "$and",
  "temporal_relations": [
    {
      "source_condition": 0,
      "target_condition": 1,
      "relationship": "in the following 2 weeks",
      "at_least": 1
    }
  ],
  "conditions": [
    {
      "ontology_id": "blood glucose",
      "value_mode": "absolute",
      "time_filter": "anytime",
      "time_aggregation_method": "None",
      "value_aggregation_method": "None",
      "operator": ">",
      "value": 180,
      "at_least": 1,
      "datatype": "Float",
      "scale": "mg/dL"
    },
    {
      "ontology_id": "HbA1c",
      "value_mode": "absolute",
      "time_filter": "anytime",
      "time_aggregation_method": "None",
      "value_aggregation_method": "None",
      "operator": ">",
      "value": 7.0,
      "at_least": 1,
      "datatype": "Float",
      "scale": "%"
    }
  ]
}
```


#### Example 9
**Question:**  
Patients who are married and whose employment status is part-time.

**Query:**
```json
{
  "connecting_operator": "$and",
  "temporal_relations": [],
  "conditions": [
    {
      "ontology_id": "marrital status",
      "value_mode": "absolute",
      "time_filter": "anytime",
      "time_aggregation_method": "None",
      "value_aggregation_method": "None",
      "operator": "=",
      "value": "Married",
      "at_least": 1,
      "datatype": "String",
      "scale": ["Married", "Single", "Widower"]
    },
    {
      "ontology_id": "employment status",
      "value_mode": "absolute",
      "time_filter": "anytime",
      "time_aggregation_method": "None",
      "value_aggregation_method": "None",
      "operator": "=",
      "value": "part-time",
      "at_least": 1,
      "datatype": "String",
      "scale": ["full-time", "part-time", "unemployed"]
    }
  ]
}
```

#### Example 10
**Question:**  
Patients who at least four times in the 10 years after a change in medication had three emergency room visits within a year at least twice.

**Query:**
```json
{
  "connecting_operator": "$and",
  "temporal_relations": [
    {
      "source_condition": 0,
      "target_condition": 1,
      "relationship": "in the following 10 years",
      "at_least": 4
    }
  ],
  "conditions": [
    {
      "ontology_id": "medication",
      "value_mode": "delta",
      "time_filter": "anytime",
      "time_aggregation_method": "None",
      "value_aggregation_method": "None",
      "operator": "has_changed",
      "value": true,
      "at_least": 1,
      "datatype": "Boolean",
      "scale": ""
    },
    {
      "ontology_id": "emergency room visit",
      "value_mode": "absolute",
      "time_filter": "anytime",
      "time_aggregation_method": "within 1 year at least 3 times",
      "value_aggregation_method": "None",
      "operator": "=",
      "value": true,
      "at_least": 2,
      "datatype": "Boolean",
      "scale": ""
    }
  ]
}
```

## Available Ontologies

To solve your task you can use the following ontologies existing in the database schema:
{{DATABASE SCHEMA}}

If an ontology from the database schema is used, use the entire exact name and not only a part of it!
If an ontology is required by the question but it is not in the database schema, set it to "WARNING" in the created query.

{{ONTOLOGY_DESCRIPTIONS}}

Some of the available ontologies have scales connected to them. They can only be used with these scales, never with another scale! If the question is giving another or no unit or category and you want to use this specific ontology, convert them to the allowed scale.
These ontogies have the following scales connected to them:
{{ONTOLOGY_ALLOWED_SCALES}}

## Final Instructions and Question
Question:
{{QUESTION}}

Priority should be given to ontologies that have been explicitly matched with the question’s context.
Take a deep breath and think step by step to find the correct query in the specified format for the given Question.
Respond by providing only JSON of the final query and no further information, same as in the examples. Do not provide any additional explainations on how you derived the solution.
