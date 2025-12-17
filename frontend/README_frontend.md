# Lang2Query Frontend

This directory contains the **Angular frontend** for the Lang2Query tool.

The frontend provides an interactive graphical interface to:
- Upload and describe a data schema.
- Generate complex data queries from medical questions in natural language.
- Inspect and refine the generated queries in an intuitive GUI.
- Translate the final query into SQL.

---

## Getting Started

### Prerequisites

- Node.js and npm installed (recommended LTS version).
- The Lang2Query **backend** running (see the backend `README.md` for details).

### Installation

From the repository root, navigate into the frontend folder:

```bash
cd frontend
npm install
```

### Running the Frontend

Start the Angular application with:

```bash
npm start
```

Then open your browser and navigate to:

```text
http://localhost:4200
```

(or whichever port your Angular app is configured to use).

Once it is running, you will see the main Lang2Query interface with navigation to go through the full workflow.

---

## Lang2Query – What the Tool Does

Lang2Query helps generate **complex data queries** from **medical questions**.

1. You provide a medical question in natural language.
2. The tool creates a structured query in an intermediate query language.
3. You can interactively review and adjust that query in a GUI.
4. Finally, you can translate the query into SQL.

**Prerequisite:** Before generating queries, you must upload a schema description file that explains the underlying data schema.

---

## General Workflow & Navigation

The recommended sequence (and the main navigation flow in the app) is:

1. **Upload Schema**
2. **Generate Query**
3. **Control / Edit Query**
4. **Translate Query to SQL**

Use the navigation controls in the interface (e.g. buttons or menu items) to move from one step to the next in this order.

![Home View](docs/home_view.png)

---

## 1. Upload Schema

In the first step, you upload a file that describes the underlying schema.

- File format: **CSV**
- Each row represents one schema node.
- Required columns:  
  - `Name`  
  - `Scale`  
  - `Description`

The **Scale** field defines either:
- A unit, or  
- A list of allowed values, or  
- None of both.

**Examples:**

```text
Name,Scale,Description
Age,"{'unit': 'years', 'allowed_values': None}","Patient age in completed years."
Smoking status,"{'unit': None, 'allowed_values': ['Never', 'Former', 'Current']}","Smoking behavior of the patient."
Allergy: Penicillin,"{'unit': None, 'allowed_values': None}","Indicates whether a penicillin allergy is recorded."
```

**In the UI:**
- Navigate to the **Upload Schema** section.
- Use the file upload control to select your `.csv` schema file.
- Confirm the upload and wait until the schema is processed.

![Upload Schema View](docs/upload_schema_view.png)

---

## 2. Generate Query

After the schema is uploaded, go to the **Generate Query** section.

1. Enter your **medical question in natural language** into the input field.
2. Click **“Send”** (or the equivalent action button).
3. The frontend sends the request to the LLM-powered backend.
4. After a short processing time, a **generated query** appears.

You will then see an option to **“Control”** or **“Edit”** the generated query to inspect and adjust it.

![Generate Query View](docs/generate_query_view.png)
![Generate Query View2](docs/generate_query_view2.png)



---

## 3. Control Query (Adjust & Edit)

In the **Control Query** interface, you can review and fine-tune the generated query.

### 3.1 Adding and Removing Conditions

- Each **condition** in the query is shown as a **rectangle** in the GUI.
- You can **add** a new condition by clicking an **“Add”** button near the desired position.
- You can **remove** an existing condition by clicking **“Remove”** on that condition.
- Conditions can be connected via **AND** or **OR**.

![Query Multiple Conditions View](docs/query_multiple_conditions_view.png)

#### Nested Conditions

The tool supports **nested conditions** (e.g., `(X AND Y) OR Z`).

- To nest conditions, click **“Add”** at the nesting position you want.
- The UI will group the selected conditions as a nested block.

![Query Nested Conditions View](docs/query_nested_conditions_view.png)

---

### 3.2 Adding Temporal Relations Between Conditions

You can specify **temporal relations** between conditions:

- Use **“+TR”** to add a temporal relation.
- Use **“-TR”** to remove a temporal relation.
- When adding a relation, you must specify:
  - The **source condition index**
  - The **target condition index**  
    (each condition’s index is shown in the upper-left corner of its rectangle).

Once created, you can define the temporal relationship as one of:

- **Within** (x weeks and x days)
- **In the following** (x weeks and x days)
- **Anytime after**
- **Same time**
- **Same visit**

Optionally, you can specify **frequency constraints** for the temporal relation:

- **“at least”** N times
- **“at most”** N times

![Query Temporal Relation View](docs/query_temporal_relation_view.png)

---

### 3.3 Editing Individual Conditions

You can edit each condition using the full power of the query language.

![Query Single Condition View](docs/query_single_condition_view.png)

Each line in the condition editor corresponds to a component that can be adjusted. If a component is not needed, it can be left blank. The main components are:

1. **Time Filter**  
   - Specify if the condition is **before** or **after** a specific date.  
   - Date format: `YYYY-MM-DD`.

2. **Frequency**  
   - Set how often the condition must hold.  
   - Use **“at least”** and/or **“at most”** with numeric values.  
   - At least one of the two must be defined (default is **at least = 1**).

3. **Time Aggregation**  
   - Choose how to aggregate or select data points:  
     - **“in their first observation”**  
     - **“in their last observation”**  
     - **“within”** (requires specifying a time window in weeks and days, and optionally a frequency).

4. **Value Aggregation**  
   - Decide whether to use **individual values** or an **average**.

5. **Schema Concept**  
   - Select the schema concept this condition refers to (matches entries from the uploaded schema).  
   - Select the corresponding **data type**.  
   - If available, click the **“Scale”** button to show the scale linked to that schema node.

6. **Value Mode & Comparison**  
   - Choose whether to look at **absolute values** or **changes**.  
   - Select a comparison operator (e.g., `>`, `<`, `=`, etc.).  
   - Enter the **target value** for the condition.

---

### 3.4 Full Query (Text Representation)

At the bottom of the control interface, you will find a **full text representation** of the query in the intermediate query language.

- This helps you verify the structure in a more compact, textual form.
- Any changes you make in the GUI are reflected in this text representation.

---

## 4. Translate Query to SQL

When you are satisfied with the query:

1. Navigate to the **Translate Query** step (or use the corresponding button).
2. Click **“Translate query”**.
3. The tool sends the intermediate query to the backend to convert it into **SQL**.

The resulting SQL query can then be:
- Reviewed in the UI.
- Copied for use in your data analysis environment.

![Translate Query View](docs/translate_query_view.png)

---

## Notes

- Make sure your backend and all required environment variables for the LLM endpoint are configured and running.
- The exact naming of buttons and sections may vary slightly depending on the current UI version, but the overall workflow remains:
  **Upload Schema → Generate Query → Control Query → Translate to SQL**.
