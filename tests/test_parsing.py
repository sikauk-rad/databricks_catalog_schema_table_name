import pytest

from databricks_catalog_schema_table_name.parsing import split_prefix, split_suffix


class TestSplitPrefix:
    def test_splits_on_separator(self):
        assert split_prefix(string="bronze__customers", prefix_separator="__") == (
            "bronze",
            "customers",
        )

    def test_splits_on_first_occurrence(self):
        assert split_prefix(string="a__b__c", prefix_separator="__") == ("a", "b__c")

    def test_separator_not_found(self):
        assert split_prefix(string="customers", prefix_separator="__") == (
            None,
            "customers",
        )

    @pytest.mark.parametrize("separator", [None, ""])
    def test_falsy_separator_disables_prefix(self, separator):
        assert split_prefix(string="bronze__customers", prefix_separator=separator) == (
            None,
            "bronze__customers",
        )


class TestSplitSuffix:
    def test_splits_on_separator(self):
        assert split_suffix(string="orders_hist", suffix_separator="_") == (
            "orders",
            "hist",
        )

    def test_splits_on_last_occurrence(self):
        assert split_suffix(string="my_orders_hist", suffix_separator="_") == (
            "my_orders",
            "hist",
        )

    def test_separator_not_found(self):
        assert split_suffix(string="orders", suffix_separator="_") == ("orders", None)

    @pytest.mark.parametrize("separator", [None, ""])
    def test_falsy_separator_disables_suffix(self, separator):
        assert split_suffix(string="orders_hist", suffix_separator=separator) == (
            "orders_hist",
            None,
        )
