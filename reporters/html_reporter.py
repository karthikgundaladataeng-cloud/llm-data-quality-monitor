"""HTML report generator for data quality results."""
import logging
from datetime import datetime
from typing import Dict, Any
from pathlib import Path

logger = logging.getLogger(__name__)

HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>Data Quality Report: {table_name}</title>
<style>
  body {{ font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }}
  h1 {{ color: #333; }} h2 {{ color: #555; }}
  .summary {{ background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
  .issue {{ padding: 10px; margin: 8px 0; border-radius: 4px; }}
  .high {{ background: #ffe0e0; border-left: 4px solid #e53935; }}
  .medium {{ background: #fff3e0; border-left: 4px solid #fb8c00; }}
  .low {{ background: #e8f5e9; border-left: 4px solid #43a047; }}
  table {{ border-collapse: collapse; width: 100%; background: white; }}
  th, td {{ text-align: left; padding: 10px; border-bottom: 1px solid #ddd; }}
  th {{ background: #f0f0f0; }}
</style>
</head>
<body>
<h1>Data Quality Report</h1>
<div class="summary">
  <h2>{table_name}</h2>
  <p><b>Generated:</b> {timestamp}</p>
  <p><b>Rows Scanned:</b> {row_count:,}</p>
  <p><b>Issues Found:</b> {issue_count}</p>
  {llm_summary_html}
</div>
<h2>Issues</h2>
{issues_html}
<h2>Column Statistics</h2>
{stats_html}
</body>
</html>"""


class HTMLReporter:
    """Generates an HTML data quality report."""

    def generate(
        self,
        quality_report: Dict[str, Any],
        llm_explanation: Dict = None,
        output_path: str = None,
    ) -> str:
        """Generate HTML report and optionally write to file. Returns HTML string."""
        table_name = quality_report.get("table_name", "unknown")
        issues = quality_report.get("issues", [])

        issues_html = "".join([
            f'<div class="issue {i.get("severity", "low")}">'
            f'<b>[{i.get("type", "unknown")}]</b> {i.get("message", str(i))}</div>'
            for i in issues
        ]) or "<p>No issues detected.</p>"

        stats = quality_report.get("stats", {}).get("columns", {})
        rows = "".join([
            f"<tr><td>{col}</td><td>{s.get('dtype')}</td>"
            f"<td>{s.get('null_rate', 0):.1%}</td>"
            f"<td>{s.get('cardinality')}</td></tr>"
            for col, s in stats.items()
        ])
        stats_html = f"""<table><tr><th>Column</th><th>Type</th><th>Null Rate</th><th>Cardinality</th></tr>
{rows}</table>""" if rows else "<p>No stats available.</p>"

        summary_text = llm_explanation.get("summary", "") if llm_explanation else ""
        llm_html = f"<p><b>AI Summary:</b> {summary_text}</p>" if summary_text else ""

        html = HTML_TEMPLATE.format(
            table_name=table_name,
            timestamp=datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
            row_count=quality_report.get("row_count", 0),
            issue_count=len(issues),
            llm_summary_html=llm_html,
            issues_html=issues_html,
            stats_html=stats_html,
        )

        if output_path:
            Path(output_path).write_text(html, encoding="utf-8")
            logger.info(f"HTML report written to: {output_path}")

        return html
