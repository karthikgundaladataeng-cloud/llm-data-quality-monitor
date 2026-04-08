"""Quality pipeline orchestrator — runs all monitors and reporters."""
import logging
from typing import Dict, Any, List, Optional
import pandas as pd

from monitors.statistical_monitor import StatisticalMonitor
from monitors.schema_monitor import SchemaMonitor
from monitors.llm_explainer import LLMExplainer
from monitors.rule_engine import RuleEngine
from reporters.slack_reporter import SlackReporter
from reporters.html_reporter import HTMLReporter

logger = logging.getLogger(__name__)


class QualityPipeline:
    """Orchestrates data quality monitoring across all monitors and reporters."""

    def __init__(
        self,
        rules: List[Dict] = None,
        baseline_df: pd.DataFrame = None,
        slack_webhook: str = None,
        enable_llm: bool = True,
    ):
        self.rules = rules or []
        self.statistical_monitor = StatisticalMonitor(baseline_df)
        self.schema_monitor = SchemaMonitor()
        if baseline_df is not None:
            self.schema_monitor.set_baseline(baseline_df)
        self.rule_engine = RuleEngine()
        self.llm_explainer = LLMExplainer() if enable_llm else None
        self.slack_reporter = SlackReporter(slack_webhook) if slack_webhook else None
        self.html_reporter = HTMLReporter()

    def run(
        self,
        df: pd.DataFrame,
        table_name: str,
        html_output: Optional[str] = None,
        context: Dict = None,
    ) -> Dict[str, Any]:
        """Run all quality checks on a DataFrame and generate reports."""
        logger.info(f"Running quality pipeline on '{table_name}' ({len(df)} rows)")

        # Run monitors
        stat_result = self.statistical_monitor.run(df, table_name)
        schema_result = self.schema_monitor.run(df, table_name)
        rule_result = self.rule_engine.run(df, self.rules, table_name)

        # Combine all issues
        all_issues = (
            stat_result.get("issues", [])
            + schema_result.get("issues", [])
            + rule_result.get("violations", [])
        )

        combined_report = {
            "table_name": table_name,
            "row_count": len(df),
            "issue_count": len(all_issues),
            "issues": all_issues,
            "stats": stat_result.get("stats", {}),
            "schema_drift": schema_result.get("schema_drift", False),
            "rules_passed": rule_result.get("passed", True),
        }

        # LLM explanation
        llm_result = None
        if self.llm_explainer and all_issues:
            llm_result = self.llm_explainer.explain(all_issues, table_name, context)
            combined_report["llm_explanation"] = llm_result

        # HTML report
        if html_output:
            self.html_reporter.generate(combined_report, llm_result, html_output)

        # Slack alert
        if self.slack_reporter and all_issues:
            summary = llm_result.get("summary", "") if llm_result else ""
            self.slack_reporter.send_alert(combined_report, summary)

        logger.info(f"Quality pipeline complete: {len(all_issues)} issues found.")
        return combined_report
