"""LLM Explainer — sends quality issues to GPT-4o for plain-English explanations."""
import logging
import os
from typing import Dict, Any, List

logger = logging.getLogger(__name__)


class LLMExplainer:
    """Uses GPT-4o to explain data quality issues and suggest remediations."""

    SYSTEM_PROMPT = """You are a data quality expert. Given a list of data quality issues
found in a dataset, provide:
1. A plain-English explanation of each issue and its potential business impact.
2. Concrete, actionable remediation steps.
3. A priority ranking (critical/high/medium/low) based on business risk.

Be concise and technical-audience-friendly. Format as structured JSON."""

    def __init__(self, model: str = "gpt-4o"):
        self.model = model
        self._client = None

    def _get_client(self):
        if self._client is None:
            from openai import OpenAI
            self._client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))
        return self._client

    def explain(self, issues: List[Dict], table_name: str, context: Dict = None) -> Dict[str, Any]:
        """
        Send issues to GPT-4o and get plain-English explanations with fix suggestions.

        Args:
            issues: List of issue dicts from monitor outputs.
            table_name: Name of the table being monitored.
            context: Optional additional context (schema description, business purpose).

        Returns:
            Dict with 'explanations', 'priority_ranking', 'summary'.
        """
        if not issues:
            return {"explanations": [], "priority_ranking": "low", "summary": "No issues detected."}

        issue_text = "\n".join([
            f"- [{i['type']}] Column: {i.get('column', 'N/A')} | Severity: {i.get('severity', 'unknown')} | {i.get('message', str(i))}"
            for i in issues
        ])

        user_message = f"""Table: {table_name}

Data Quality Issues Found:
{issue_text}

Context: {context or 'General enterprise data table.'}

Please explain these issues and provide remediation steps."""

        try:
            client = self._get_client()
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
                temperature=0.1,
                max_tokens=1500,
                response_format={"type": "json_object"},
            )
            import json
            result = json.loads(response.choices[0].message.content)
            logger.info(f"LLM explained {len(issues)} issues for table: {table_name}")
            return result
        except Exception as e:
            logger.error(f"LLM explanation failed: {e}")
            return {
                "explanations": [{"issue": str(i), "explanation": "LLM unavailable"} for i in issues],
                "priority_ranking": "unknown",
                "summary": f"Could not generate LLM explanation: {str(e)}",
            }
