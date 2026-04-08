"""Rule-based data quality checks — range, regex, referential integrity."""
import re
import logging
from typing import List, Dict, Any
import pandas as pd

logger = logging.getLogger(__name__)


class RuleEngine:
    """Executes configurable data quality rules against a DataFrame."""

    def run(self, df: pd.DataFrame, rules: List[Dict], table_name: str = "unknown") -> Dict[str, Any]:
        """
        Apply a list of quality rules to a DataFrame.

        Rule format examples:
        {"type": "range", "column": "age", "min": 0, "max": 120}
        {"type": "not_null", "column": "customer_id"}
        {"type": "regex", "column": "email", "pattern": r"^[^@]+@[^@]+\\.[^@]+$"}
        {"type": "allowed_values", "column": "status", "values": ["ACTIVE", "INACTIVE", "PENDING"]}
        {"type": "unique", "column": "order_id"}
        """
        violations = []
        for rule in rules:
            rule_violations = self._apply_rule(df, rule)
            violations.extend(rule_violations)

        return {
            "table_name": table_name,
            "rules_evaluated": len(rules),
            "violations": violations,
            "passed": len(violations) == 0,
        }

    def _apply_rule(self, df: pd.DataFrame, rule: Dict) -> List[Dict]:
        rule_type = rule.get("type")
        col = rule.get("column")
        violations = []

        if col and col not in df.columns:
            return [{"type": rule_type, "column": col, "message": f"Column '{col}' not found.", "severity": "high"}]

        try:
            if rule_type == "not_null":
                null_count = int(df[col].isna().sum())
                if null_count > 0:
                    violations.append({"type": "not_null", "column": col, "null_count": null_count,
                                       "message": f"{null_count} null values in '{col}'.", "severity": "high"})

            elif rule_type == "range":
                mn, mx = rule.get("min"), rule.get("max")
                series = pd.to_numeric(df[col], errors="coerce").dropna()
                if mn is not None:
                    below = int((series < mn).sum())
                    if below > 0:
                        violations.append({"type": "range_min", "column": col, "violations": below,
                                           "message": f"{below} values below minimum {mn}.", "severity": "medium"})
                if mx is not None:
                    above = int((series > mx).sum())
                    if above > 0:
                        violations.append({"type": "range_max", "column": col, "violations": above,
                                           "message": f"{above} values above maximum {mx}.", "severity": "medium"})

            elif rule_type == "regex":
                pattern = rule.get("pattern", "")
                non_null = df[col].dropna().astype(str)
                fails = int((~non_null.str.match(pattern)).sum())
                if fails > 0:
                    violations.append({"type": "regex", "column": col, "violations": fails,
                                       "message": f"{fails} values don't match pattern '{pattern}'.", "severity": "medium"})

            elif rule_type == "allowed_values":
                allowed = set(rule.get("values", []))
                invalid = df[col].dropna()
                invalid_count = int((~invalid.isin(allowed)).sum())
                if invalid_count > 0:
                    violations.append({"type": "allowed_values", "column": col, "violations": invalid_count,
                                       "message": f"{invalid_count} values not in allowed set {allowed}.", "severity": "high"})

            elif rule_type == "unique":
                dup_count = int(df[col].duplicated().sum())
                if dup_count > 0:
                    violations.append({"type": "unique", "column": col, "duplicates": dup_count,
                                       "message": f"{dup_count} duplicate values in '{col}'.", "severity": "high"})

        except Exception as e:
            violations.append({"type": rule_type, "column": col, "message": f"Rule evaluation error: {e}", "severity": "low"})

        return violations
