# llm-data-quality-monitor

LLM-powered data quality monitoring framework. Uses GPT-4o to detect anomalies, explain data issues in plain English, and suggest remediations. Alerts via Slack and generates HTML reports.

**Stack:** Python · Pandas · NumPy · OpenAI GPT-4o · LangChain

## Architecture

```
[Input DataFrame]
       |
  StatisticalMonitor  ← null rates, outliers (IQR), cardinality drift
  SchemaMonitor       ← new/dropped columns, type changes
  RuleEngine          ← configurable rules (range, regex, allowed values, unique)
       |
  LLMExplainer (GPT-4o)  ← plain-English issue explanations + fix suggestions
       |
  SlackReporter       ← Slack alert with AI summary
  HTMLReporter        ← HTML quality report
```

## Quick Start

```bash
pip install -r requirements.txt
export OPENAI_API_KEY=your-key

python -c "
import pandas as pd
from pipeline.quality_pipeline import QualityPipeline

df = pd.read_csv('orders.csv')
pipeline = QualityPipeline(html_output='report.html')
report = pipeline.run(df, 'orders')
print(f'Issues found: {report[\"issue_count\"]}')
"
```

## Rule Configuration (quality_rules.yaml)

```yaml
rules:
  - type: not_null
    column: order_id
  - type: range
    column: total_amount
    min: 0
    max: 1000000
  - type: allowed_values
    column: status
    values: [ACTIVE, PENDING, CANCELLED]
```
