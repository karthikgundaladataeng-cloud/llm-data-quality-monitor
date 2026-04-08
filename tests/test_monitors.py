"""Tests for data quality monitors."""
import pytest
import pandas as pd
from monitors.statistical_monitor import StatisticalMonitor
from monitors.schema_monitor import SchemaMonitor
from monitors.rule_engine import RuleEngine


@pytest.fixture
def clean_df():
    return pd.DataFrame({
        "order_id": [1, 2, 3, 4, 5],
        "customer_id": [10, 20, 30, 40, 50],
        "total_amount": [100.0, 200.0, 300.0, 150.0, 50.0],
        "status": ["ACTIVE", "PENDING", "ACTIVE", "CANCELLED", "SHIPPED"],
        "email": ["a@b.com", "c@d.com", "e@f.com", "g@h.com", "i@j.com"],
    })


@pytest.fixture
def dirty_df():
    return pd.DataFrame({
        "order_id": [1, 2, 2, None, 5],  # duplicate + null
        "total_amount": [-50.0, 200.0, None, 300.0, 1_500_000.0],  # negatives + outlier
        "status": ["ACTIVE", "UNKNOWN", "DELETED", "ACTIVE", "PENDING"],  # invalid values
    })


class TestStatisticalMonitor:
    def test_clean_df_no_critical_issues(self, clean_df):
        monitor = StatisticalMonitor()
        result = monitor.run(clean_df, "orders")
        high_sev = [i for i in result["issues"] if i.get("severity") == "high"]
        assert len(high_sev) == 0

    def test_null_rate_detected(self, dirty_df):
        monitor = StatisticalMonitor()
        result = monitor.run(dirty_df, "orders")
        null_issues = [i for i in result["issues"] if i["type"] == "high_null_rate"]
        assert len(null_issues) > 0

    def test_outlier_detected(self):
        df = pd.DataFrame({"amount": [100.0] * 50 + [999999.0]})
        monitor = StatisticalMonitor()
        result = monitor.run(df, "test")
        outlier_issues = [i for i in result["issues"] if i["type"] == "outliers_detected"]
        assert len(outlier_issues) > 0


class TestSchemaMonitor:
    def test_no_drift_same_schema(self, clean_df):
        monitor = SchemaMonitor()
        monitor.set_baseline(clean_df)
        result = monitor.run(clean_df, "orders")
        assert result["schema_drift"] is False

    def test_dropped_column_detected(self, clean_df):
        monitor = SchemaMonitor()
        monitor.set_baseline(clean_df)
        df_dropped = clean_df.drop(columns=["email"])
        result = monitor.run(df_dropped, "orders")
        assert result["schema_drift"] is True
        assert any(i["type"] == "dropped_column" for i in result["issues"])

    def test_new_column_detected(self, clean_df):
        monitor = SchemaMonitor()
        monitor.set_baseline(clean_df)
        df_new = clean_df.copy()
        df_new["new_col"] = "x"
        result = monitor.run(df_new, "orders")
        assert any(i["type"] == "new_column" for i in result["issues"])


class TestRuleEngine:
    def test_not_null_passes(self, clean_df):
        engine = RuleEngine()
        result = engine.run(clean_df, [{"type": "not_null", "column": "order_id"}], "orders")
        assert result["passed"] is True

    def test_unique_violation_detected(self, dirty_df):
        engine = RuleEngine()
        result = engine.run(dirty_df, [{"type": "unique", "column": "order_id"}], "orders")
        assert not result["passed"]
        assert any(v["type"] == "unique" for v in result["violations"])

    def test_allowed_values_violation(self, dirty_df):
        engine = RuleEngine()
        rules = [{"type": "allowed_values", "column": "status", "values": ["ACTIVE", "PENDING", "CANCELLED"]}]
        result = engine.run(dirty_df, rules, "orders")
        assert not result["passed"]
