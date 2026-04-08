"""Statistical data quality monitor — null rates, cardinality, distribution drift, outliers."""
import logging
from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


class StatisticalMonitor:
    """Computes statistical quality metrics on a DataFrame."""

    def __init__(self, baseline_df: Optional[pd.DataFrame] = None):
        self.baseline_df = baseline_df
        self.baseline_stats: Dict[str, Any] = {}
        if baseline_df is not None:
            self.baseline_stats = self._compute_stats(baseline_df)

    def run(self, df: pd.DataFrame, table_name: str = "unknown") -> Dict[str, Any]:
        """Run all statistical checks and return results."""
        current_stats = self._compute_stats(df)
        issues = []

        for col, stats in current_stats["columns"].items():
            # Null rate check
            if stats["null_rate"] > 0.1:
                issues.append({
                    "type": "high_null_rate",
                    "column": col,
                    "value": stats["null_rate"],
                    "threshold": 0.1,
                    "severity": "high" if stats["null_rate"] > 0.3 else "medium",
                })

            # Cardinality anomaly (column suddenly has more unique values than expected)
            if self.baseline_stats and col in self.baseline_stats.get("columns", {}):
                baseline_card = self.baseline_stats["columns"][col]["cardinality"]
                current_card = stats["cardinality"]
                if baseline_card > 0:
                    card_change = abs(current_card - baseline_card) / baseline_card
                    if card_change > 0.5:
                        issues.append({
                            "type": "cardinality_drift",
                            "column": col,
                            "baseline": baseline_card,
                            "current": current_card,
                            "pct_change": round(card_change * 100, 1),
                            "severity": "medium",
                        })

            # Outlier detection via IQR for numeric columns
            if stats.get("is_numeric"):
                outlier_count = self._detect_outliers(df[col])
                if outlier_count > 0:
                    issues.append({
                        "type": "outliers_detected",
                        "column": col,
                        "outlier_count": outlier_count,
                        "pct_of_rows": round(outlier_count / len(df) * 100, 2),
                        "severity": "low",
                    })

        return {
            "table_name": table_name,
            "row_count": len(df),
            "stats": current_stats,
            "issues": issues,
            "issue_count": len(issues),
        }

    def _compute_stats(self, df: pd.DataFrame) -> Dict[str, Any]:
        cols = {}
        for col in df.columns:
            series = df[col]
            is_numeric = pd.api.types.is_numeric_dtype(series)
            stats = {
                "dtype": str(series.dtype),
                "null_count": int(series.isna().sum()),
                "null_rate": round(series.isna().mean(), 4),
                "cardinality": int(series.nunique()),
                "is_numeric": is_numeric,
            }
            if is_numeric:
                non_null = series.dropna()
                if len(non_null) > 0:
                    stats.update({
                        "mean": round(float(non_null.mean()), 4),
                        "std": round(float(non_null.std()), 4),
                        "min": float(non_null.min()),
                        "max": float(non_null.max()),
                        "p25": float(non_null.quantile(0.25)),
                        "p75": float(non_null.quantile(0.75)),
                    })
            cols[col] = stats
        return {"columns": cols}

    def _detect_outliers(self, series: pd.Series) -> int:
        non_null = series.dropna()
        if len(non_null) < 10:
            return 0
        q1, q3 = non_null.quantile(0.25), non_null.quantile(0.75)
        iqr = q3 - q1
        lower, upper = q1 - 3 * iqr, q3 + 3 * iqr
        return int(((non_null < lower) | (non_null > upper)).sum())
