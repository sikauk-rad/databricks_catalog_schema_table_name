import re

import pytest

from databricks_catalog_schema_table_name import CatalogName, SchemaName
from databricks_catalog_schema_table_name.datatypes import AffixedName


@pytest.fixture(params=[CatalogName, SchemaName], ids=["CatalogName", "SchemaName"])
def name_cls(request):
    """Run every test for both CatalogName and SchemaName."""
    return request.param


class TestDefaults:
    def test_defaults(self, name_cls):
        obj = name_cls(name="main")
        assert obj.prefix is None
        assert obj.name == "main"
        assert obj.suffix is None
        assert obj.prefix_separator == "_"
        assert obj.suffix_separator == "_"

    def test_requires_keyword_arguments(self, name_cls):
        with pytest.raises(TypeError):
            name_cls("main")

    def test_inherits_from_affixed_name(self, name_cls):
        assert issubclass(name_cls, AffixedName)


class TestStr:
    def test_without_affixes(self, name_cls):
        assert str(name_cls(name="main")) == "main"

    def test_with_suffix(self, name_cls):
        assert str(name_cls(name="sdna_innovation", suffix="dev")) == "sdna_innovation_dev"

    def test_with_prefix(self, name_cls):
        assert str(name_cls(prefix="team", name="sales")) == "team_sales"

    def test_with_prefix_and_suffix(self, name_cls):
        obj = name_cls(prefix="team", name="sales", suffix="dev")
        assert str(obj) == "team_sales_dev"

    def test_with_custom_suffix_separator(self, name_cls):
        obj = name_cls(name="main", suffix="dev", suffix_separator="__")
        assert str(obj) == "main__dev"

    def test_with_custom_prefix_separator(self, name_cls):
        obj = name_cls(prefix="team", name="sales", prefix_separator="__")
        assert str(obj) == "team__sales"

    def test_with_empty_separators(self, name_cls):
        obj = name_cls(
            prefix="team",
            name="main",
            suffix="dev",
            prefix_separator="",
            suffix_separator="",
        )
        assert str(obj) == "teammaindev"

    def test_str_property(self, name_cls):
        obj = name_cls(prefix="team", name="main", suffix="dev")
        assert obj.str == "team_main_dev"


class TestWithMethods:
    def test_with_name(self, name_cls):
        obj = name_cls(name="main", suffix="dev")
        updated = obj.with_name("other")

        assert str(updated) == "other_dev"
        assert obj.name == "main"

    def test_with_prefix(self, name_cls):
        obj = name_cls(name="main", suffix="dev")
        updated = obj.with_prefix("team")

        assert str(updated) == "team_main_dev"
        assert obj.prefix is None

    def test_with_prefix_none_removes_prefix(self, name_cls):
        updated = name_cls(prefix="team", name="main").with_prefix(None)

        assert updated.prefix is None
        assert str(updated) == "main"

    def test_with_prefix_separator(self, name_cls):
        obj = name_cls(prefix="team", name="main")
        updated = obj.with_prefix_separator("__")

        assert str(updated) == "team__main"
        assert obj.prefix_separator == "_"

    def test_with_suffix(self, name_cls):
        obj = name_cls(name="main", suffix="dev")
        updated = obj.with_suffix("prod")

        assert str(updated) == "main_prod"
        assert obj.suffix == "dev"

    def test_with_suffix_none_removes_suffix(self, name_cls):
        updated = name_cls(name="main", suffix="dev").with_suffix(None)
        assert updated.suffix is None
        assert str(updated) == "main"

    def test_with_suffix_separator(self, name_cls):
        obj = name_cls(name="main", suffix="dev")
        updated = obj.with_suffix_separator("__")

        assert str(updated) == "main__dev"
        assert obj.suffix_separator == "_"

    def test_with_attribute_multiple_fields(self, name_cls):
        updated = name_cls(name="main").with_attribute(prefix="team", suffix="dev")
        assert str(updated) == "team_main_dev"

    def test_with_methods_keep_the_same_class(self, name_cls):
        updated = name_cls(name="main").with_prefix("team").with_suffix("dev")
        assert type(updated) is name_cls

    def test_with_methods_still_validate(self, name_cls):
        with pytest.raises(ValueError, match=re.escape("name must be a non-empty string.")):
            name_cls(name="main").with_name("")

        with pytest.raises(
            ValueError, match=re.escape("prefix must be a non-empty string or None.")
        ):
            name_cls(name="main").with_prefix("")

    def test_with_attribute_invalid_raises_type_error(self, name_cls):
        with pytest.raises(TypeError, match="attributes not recognised: wrong_field"):
            name_cls(name="main").with_attribute(wrong_field="x")


class TestFromString:
    def test_splits_suffix_on_last_separator(self, name_cls):
        obj = name_cls.from_string("sdna_innovation_dev")

        assert obj.prefix is None
        assert obj.name == "sdna_innovation"
        assert obj.suffix == "dev"
        assert obj.prefix_separator == "_"
        assert obj.suffix_separator == "_"

    def test_does_not_parse_prefix_by_default(self, name_cls):
        obj = name_cls.from_string("team_sales_dev")

        assert obj.prefix is None
        assert obj.name == "team_sales"
        assert obj.suffix == "dev"

    def test_no_separator_in_string_means_no_affixes(self, name_cls):
        obj = name_cls.from_string("main", prefix_separator="_")

        assert obj.prefix is None
        assert obj.name == "main"
        assert obj.suffix is None
        assert obj.prefix_separator == "_"
        assert obj.suffix_separator == "_"

    def test_with_prefix_separator(self, name_cls):
        obj = name_cls.from_string("team_sales_dev", prefix_separator="_")

        assert obj.prefix == "team"
        assert obj.name == "sales"
        assert obj.suffix == "dev"

    def test_prefix_splits_on_first_and_suffix_on_last_occurrence(self, name_cls):
        obj = name_cls.from_string("team_sales_eu_dev", prefix_separator="_")

        assert obj.prefix == "team"
        assert obj.name == "sales_eu"
        assert obj.suffix == "dev"

    def test_prefix_only(self, name_cls):
        obj = name_cls.from_string(
            "team_sales_dev",
            prefix_separator="_",
            suffix_separator=None,
        )

        assert obj.prefix == "team"
        assert obj.name == "sales_dev"
        assert obj.suffix is None

    def test_custom_separators(self, name_cls):
        obj = name_cls.from_string(
            "team__my_catalog__dev",
            prefix_separator="__",
            suffix_separator="__",
        )

        assert obj.prefix == "team"
        assert obj.name == "my_catalog"
        assert obj.suffix == "dev"
        assert obj.prefix_separator == "__"
        assert obj.suffix_separator == "__"

    @pytest.mark.parametrize("separator", [None, ""])
    def test_falsy_suffix_separator_disables_suffix(self, name_cls, separator):
        obj = name_cls.from_string("sdna_innovation_dev", suffix_separator=separator)

        assert obj.name == "sdna_innovation_dev"
        assert obj.suffix is None
        assert obj.suffix_separator == "_"

    @pytest.mark.parametrize("separator", [None, ""])
    def test_falsy_prefix_separator_disables_prefix(self, name_cls, separator):
        obj = name_cls.from_string(
            "team_sales",
            prefix_separator=separator,
            suffix_separator=None,
        )

        assert obj.prefix is None
        assert obj.name == "team_sales"
        assert obj.prefix_separator == "_"

    def test_separators_are_keyword_only(self, name_cls):
        with pytest.raises(TypeError):
            name_cls.from_string("main_dev", "_")

    def test_returns_correct_class(self, name_cls):
        assert type(name_cls.from_string("main_dev")) is name_cls

    def test_empty_name_raises(self, name_cls):
        with pytest.raises(ValueError, match=re.escape("name must be a non-empty string.")):
            name_cls.from_string("_dev")

    def test_empty_suffix_raises(self, name_cls):
        with pytest.raises(
            ValueError, match=re.escape("suffix must be a non-empty string or None.")
        ):
            name_cls.from_string("main_")

    def test_empty_prefix_raises(self, name_cls):
        with pytest.raises(
            ValueError, match=re.escape("prefix must be a non-empty string or None.")
        ):
            name_cls.from_string("_sales", prefix_separator="_", suffix_separator=None)

    @pytest.mark.parametrize(
        ("string", "prefix_separator", "suffix_separator"),
        [
            ("main", None, "_"),
            ("main_dev", None, "_"),
            ("sdna_innovation_dev", None, "_"),
            ("sdna_innovation_dev", None, None),
            ("main__dev", None, "__"),
            ("team_main_dev", "_", "_"),
            ("team_main", "_", None),
            ("team__main_dev", "__", "_"),
        ],
    )
    def test_round_trip(self, name_cls, string, prefix_separator, suffix_separator):
        obj = name_cls.from_string(
            string,
            prefix_separator=prefix_separator,
            suffix_separator=suffix_separator,
        )
        assert str(obj) == string


class TestValidation:
    @pytest.mark.parametrize(
        ("kwargs", "error", "message"),
        [
            ({"name": ""}, ValueError, "name must be a non-empty string."),
            ({"name": "ma.in"}, ValueError, "name must not contain .."),
            ({"name": 123}, TypeError, "name must be a string."),
            ({"name": "main", "prefix": ""}, ValueError,
             "prefix must be a non-empty string or None."),
            ({"name": "main", "prefix": "te.am"}, ValueError, "prefix must not contain .."),
            ({"name": "main", "prefix": 1}, TypeError, "prefix must be a string or None."),
            ({"name": "main", "suffix": ""}, ValueError,
             "suffix must be a non-empty string or None."),
            ({"name": "main", "suffix": "d.ev"}, ValueError, "suffix must not contain .."),
            ({"name": "main", "suffix": 1}, TypeError, "suffix must be a string or None."),
            ({"name": "main", "prefix_separator": "."}, ValueError,
             "prefix_separator must not contain .."),
            ({"name": "main", "prefix_separator": None}, TypeError,
             "prefix_separator must be a string."),
            ({"name": "main", "suffix_separator": "."}, ValueError,
             "suffix_separator must not contain .."),
            ({"name": "main", "suffix_separator": None}, TypeError,
             "suffix_separator must be a string."),
        ],
    )
    def test_invalid_values_raise(self, name_cls, kwargs, error, message):
        with pytest.raises(error, match=re.escape(message)):
            name_cls(**kwargs)


class TestBehaviour:
    def test_is_frozen(self, name_cls):
        obj = name_cls(name="main")
        with pytest.raises(AttributeError):
            obj.name = "other"

    def test_equal_and_hashable(self, name_cls):
        a = name_cls(name="main", suffix="dev")
        b = name_cls.from_string("main_dev")

        assert a == b
        assert len({a, b}) == 1

    def test_equal_and_hashable_with_prefix(self, name_cls):
        a = name_cls(prefix="team", name="main", suffix="dev")
        b = name_cls.from_string("team_main_dev", prefix_separator="_")

        assert a == b
        assert len({a, b}) == 1

    def test_disabled_separators_compare_equal_to_defaults(self, name_cls):
        parsed = name_cls.from_string(
            "main",
            prefix_separator=None,
            suffix_separator=None,
        )
        assert parsed == name_cls(name="main")

    def test_catalog_and_schema_are_different_types(self):
        assert CatalogName(name="main") != SchemaName(name="main")
