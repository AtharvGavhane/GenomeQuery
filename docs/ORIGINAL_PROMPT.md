# Original AI Prompt

Below is the exact prompt provided to generate and verify this project:

```text
Build a complete working local prototype for Case 2: Serverless Genomic Data Query Platform.

Existing setup:
- Windows operating system.
- Python, Node.js, npm and Docker installed.
- Floci is running at http://127.0.0.1:4566.
- AWS access key: test.
- AWS secret key: test.
- AWS region: us-east-1.
- S3 bucket: genomic-data.
- S3 object: genomic_data.csv.
- The dataset contains 500 synthetic records.
- Dataset columns: gene_id, gene, chromosome, position, mutation, expression.
- The existing backend/generate_dataset.py file has successfully generated and uploaded the dataset. Do not modify or delete it.

Backend requirements:
- Use Python Flask, Flask-CORS, Pandas and Boto3.
- Run the backend on port 5001.
- Connect to Floci S3 using path-style addressing.
- Retrieve the actual CSV dataset from S3.
- Implement an on-demand Python query function representing simulated serverless execution.
- Support filtering by gene name, chromosome, mutation type and minimum expression value.
- Measure actual query execution time in milliseconds.
- Return matching records, record count, execution time and query status.
- Validate query inputs.
- Return distinct outcomes for invalid queries and valid queries with no matching records.
- Handle S3 connection failures gracefully.
- Provide a health-check endpoint.

Frontend requirements:
- Use React and Vite.
- Run the frontend on port 5173.
- Create a professional, modern genomic research dashboard named GenomeQuery.
- Include total records, matching records, execution time and S3 connection status cards.
- Include query input fields, Execute Query and Reset buttons.
- Display actual backend results in a searchable or paginated table.
- Display loading, success, error and no-results states.
- Include a simple architecture visualization showing React, Flask, query function and S3.
- Do not hardcode query results.
- Use English for all labels.
- Clearly label the serverless function as a local simulation.

Testing requirements:
1. Query BRCA1 and verify matching records.
2. Submit an invalid chromosome value and verify validation failure.
3. Query a nonexistent gene such as XYZ999 and verify a successful query with zero matching records.
4. Verify that data is retrieved from the actual Floci S3 bucket.
5. Record expected and actual test results separately.

Submission requirements:
- Complete frontend and backend source code.
- README.md with installation and execution commands.
- requirements.txt.
- Architecture diagram.
- Test script and test_results.csv.
- Original AI prompt.
- Code explanation for viva.
- Instructions for capturing actual screenshots.

Keep the implementation simple, lightweight and suitable for a college cloud computing assignment.

Do not use paid AWS resources, real genomic patient data or external AI APIs. Do not modify other projects, Docker containers or existing S3 buckets. Do not use ports 3000 or 8000.

Create the required files in the current project directory and verify the application using actual backend tests. Do not fabricate test results or screenshots.
```
