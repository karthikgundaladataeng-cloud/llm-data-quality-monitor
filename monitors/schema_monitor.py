"""Schema drift monitor — detects new columns, dropped columns, type changes."""
import logging
from typing import Dict, Any, List
import pandas as pd

logger = logging.getLogger(__name__)


class SchemaMonitor:
    """Detects schema drift between baseline and current DataFrame."""

    def __init__(self, baseline_schema: Dict[str, str] = None):
        """
        Args:
            baseline_schema: Dict of column_name → dtype string.
        """
        self.baseline_schema = baseline_schema or {}

    def set_baseline(self, df: pd.DataFrame) -> None:
        """Set baseline schema from a DataFrame."""
        self.baseline_schema = {col: str(df[col].dtype) for col in df.columns}
        logger.info(f"Baseline schema set with {len(self.baseline_schema)} columns.")

    def run(self, df: pd.DataFrame, table_name: str = "unknown") -> Dict[str, Any]:
        """Compare current DataFrame schema against baseline."""
        current_schema = {col: str(df[col].dtype) for col in df.columns}
        issues: List[Dict] = []

        if not self.baseline_schema:
            logger.warning("No baseline schema set — skipping drift detection.")
            return {"table_name": table_name, "schema_drift": False, "issues": []}

        baseline_cols = set(self.baseline_schema.keys())
        current_cols = set(current_schema.keys())

        # New columns
        new_cols = current_cols - baseline_cols
        for col in new_cols:
            issues.append({
                "type": "new_column",
                "column": col,
                "dtype": current_schema[col],
                "severity": "low",
                "message": f"New column '{col}' ({current_schema[col]}) not in baseline.",
            })

        # Dropped columns
        dropped_cols = baseline_cols - current_cols
        for col in dropped_cols:
            issues.append({
                "type": "dropped_column",
                "column": col,
                "baseline_dtype": self.baseline_schema[col],
                "severity": "high",
                "message": f"Column '{col}' has been removed.",
            })

        # Type changes
        common_cols = baseline_cols & current_cols
        for col in common_cols:
            b_dtype = self.baseline_schema[col]
            c_dtype = current_schema[col]
            if b_dtype != c_dtype:
                issues.append({
                    "type": "type_change",
                    "column": col,
                    "baseline_dtype": b_dtype,
                    "current_dtype": c_dtype,
                    "severity": "high",
                    "message": f"Column '{col}' type changed: {b_dtype} → {c_dtype}.",
                })

        return {
            "table_name": table_name,
            "schema_drift": len(issues) > 0,
            "baseline_column_count": len(baseline_cols),
            "current_column_count": len(current_cols),
            "issues": issues,
        }
