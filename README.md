# databricks_catalog_schema_table_name

A small Python helper for working with Databricks table names like:

```
main.sales.bronze__customers
```

Instead of gluing text together by hand, you describe each piece once. 
The package builds the full name for you and checks for common mistakes.

---

## What is a "catalog.schema.table" name?

In Databricks, every table has a three-part address, separated by dots:

```
  catalog   .  schema  .  table
  main      .  sales   .  bronze__customers
```

Each part can have smaller pieces of its own:

| Part        | Pieces it can have                       | Example               |
|-------------|------------------------------------------|-----------------------|
| **Catalog** | optional prefix, name, optional suffix   | `team_sales_dev`      |
| **Schema**  | optional prefix, name, optional suffix   | `area_reporting_core` |
| **Table**   | optional prefix, name, optional suffix   | `bronze__customers`   |

- A **prefix** goes in front of the name (for example `team`, `bronze`, `silver`, `gold`).
- A **suffix** goes after the name (for example `dev`, `prod`, `hist`).
- A **separator** is the text placed between pieces (for example `_` or `__`).

All three parts work the same way: `CatalogName`, `SchemaName` and `TableName` share
one base class, and only their default separators differ.

---

## Installation

You need **Python 3.11 or newer**.

```bash
pip install databricks_catalog_schema_table_name
```

---

## 1. Build a full table name

```python
from databricks_catalog_schema_table_name import (
    CatalogName,
    SchemaName,
    TableName,
    CatalogSchemaTable,
)

ref = CatalogSchemaTable(
    catalog=CatalogName(name="sales", suffix="dev"),
    schema=SchemaName(name="reporting"),
    table=TableName(prefix="bronze", name="customers"),
)

print(ref)
# sales_dev.reporting.bronze__customers
```

Catalogs and schemas can have prefixes too:

```python
ref = CatalogSchemaTable(
    catalog=CatalogName(prefix="team", name="sales", suffix="dev"),
    schema=SchemaName(prefix="area", name="reporting"),
    table=TableName(prefix="bronze", name="customers"),
)

print(ref)
# team_sales_dev.area_reporting.bronze__customers
```

Use it directly in Spark:

```python
df = spark.table(ref.str)
```

> `ref.str` and `str(ref)` both give you the full name as text.

---

## 2. Read an existing table name

Already have the name as text? Turn it into an object:

```python
ref = CatalogSchemaTable.from_string("sales_dev.reporting.bronze__customers")

print(ref.catalog.name)    # sales
print(ref.catalog.suffix)  # dev
print(ref.schema.name)     # reporting
print(ref.table.prefix)    # bronze
print(ref.table.name)      # customers
```

---

## 3. Change one piece

Objects never change in place. Each `with_...` method gives you a **new** object,
and the original stays the same.

```python
ref = CatalogSchemaTable.from_string("sales_dev.reporting.bronze__customers")

# Move from dev to prod
prod = ref.with_catalog(ref.catalog.with_suffix("prod"))
print(prod)   # sales_prod.reporting.bronze__customers

# Add a team prefix to the catalog
team = ref.with_catalog_prefix("team")
print(team)   # team_sales_dev.reporting.bronze__customers

# Add an area prefix to the schema
area = ref.with_schema_prefix("area")
print(area)   # sales_dev.area_reporting.bronze__customers

# Move from bronze to silver
silver = ref.with_table_prefix("silver")
print(silver) # sales_dev.reporting.silver__customers

# Point to a different table
orders = ref.with_table("gold__orders")
print(orders) # sales_dev.reporting.gold__orders

# The original is untouched
print(ref)    # sales_dev.reporting.bronze__customers
```

You can chain several changes:

```python
new = ref.with_catalog("main").with_schema("analytics").with_table_name("orders")
print(new)    # main.analytics.bronze__orders
```

### All the "change" methods

| On a full reference (`CatalogSchemaTable`) | What it changes              |
|--------------------------------------------|------------------------------|
| `with_catalog(...)`                        | the whole catalog            |
| `with_catalog_prefix(...)`                 | the catalog prefix           |
| `with_schema(...)`                         | the whole schema             |
| `with_schema_prefix(...)`                  | the schema prefix            |
| `with_table(...)`                          | the whole table              |
| `with_table_prefix(...)`                   | the table prefix             |
| `with_table_name(...)`                     | the table name               |
| `with_table_suffix(...)`                   | the table suffix             |
| `with_table_prefix_separator(...)`         | text between prefix and name |
| `with_table_suffix_separator(...)`         | text between name and suffix |

`with_catalog`, `with_schema` and `with_table` accept either text or a ready-made
`CatalogName` / `SchemaName` / `TableName`.

`CatalogName`, `SchemaName` and `TableName` all have the same methods of their own:
`with_prefix`, `with_name`, `with_suffix`, `with_prefix_separator` and
`with_suffix_separator`. For example, to change only a catalog's suffix:

```python
ref.with_catalog(ref.catalog.with_suffix("prod"))
```

To remove a prefix or suffix, pass `None`:

```python
ref.with_table_prefix(None)   # sales_dev.reporting.customers
```

---

## Default separators

| Piece                         | Default separator      | Example              |
|-------------------------------|------------------------|----------------------|
| Catalog prefix → name         | `_`                    | `team_sales`         |
| Catalog name → suffix         | `_`                    | `sales_dev`          |
| Schema prefix → name          | `_`                    | `area_reporting`     |
| Schema name → suffix          | `_`                    | `reporting_core`     |
| Table prefix → name           | `__` (two underscores) | `bronze__customers`  |
| Table name → suffix           | *(nothing)*            | `customershist`      |

You can change any of them, for example:

```python
table = TableName(prefix="silver", name="orders", suffix="hist", suffix_separator="_")
print(table)  # silver__orders_hist

catalog = CatalogName(prefix="team", name="sales", prefix_separator="__")
print(catalog)  # team__sales
```

---

## Things to watch out for

**1. Underscores in catalog and schema names.**
When reading text, the **last** `_` is treated as the start of a suffix:

```python
ref = CatalogSchemaTable.from_string("my_catalog.my_schema.customers")
print(ref.catalog.name)    # my
print(ref.catalog.suffix)  # catalog
```

The full name is still correct (`my_catalog.my_schema.customers`).
If you don't use suffixes, switch this off with `None`:

```python
ref = CatalogSchemaTable.from_string(
    "my_catalog.my_schema.customers",
    catalog_suffix_separator=None,
    schema_suffix_separator=None,
)
print(ref.catalog.name)    # my_catalog
```

**2. Catalog and schema prefixes are not read by default.**
Catalog and schema names often contain underscores, so reading a prefix is switched off
unless you ask for it. When you do, the **first** `_` ends the prefix and the **last**
`_` starts the suffix:

```python
ref = CatalogSchemaTable.from_string(
    "team_sales_dev.area_reporting.customers",
    catalog_prefix_separator="_",
    schema_prefix_separator="_",
    schema_suffix_separator=None,
)
print(ref.catalog.prefix)  # team
print(ref.catalog.name)    # sales
print(ref.catalog.suffix)  # dev
print(ref.schema.prefix)   # area
print(ref.schema.name)     # reporting
```

The same options exist on `with_catalog` and `with_schema` (`prefix_separator=...`),
and on `CatalogName.from_string` and `SchemaName.from_string`.

**3. Table suffixes are not read by default.**
To read `orders_hist` as name `orders` + suffix `hist`, say so:

```python
ref = CatalogSchemaTable.from_string(
    "main.sales.silver__orders_hist",
    table_suffix_separator="_",
)
print(ref.table.suffix)  # hist
```

**4. Adding a table suffix with no separator.**
The default table suffix separator is empty, so `with_table_suffix("hist")` gives
`customershist`. To get `customers_hist`, set the separator too:

```python
ref.with_table_attribute(suffix="hist", suffix_separator="_")
```

**5. Missing separators are fine.**
If the text has no prefix or suffix, that piece is simply left empty (`None`).
No error is raised.

```python
TableName.from_string("customers").prefix   # None
```

**6. Switching a separator off only affects reading.**
Passing `None` (or `""`) as a separator stops that piece from being read, but the
object keeps its usual default separator. This means objects you read from text still
compare equal to the same objects built by hand:

```python
CatalogName.from_string("main", suffix_separator=None) == CatalogName(name="main")
# True
```

**7. Separators must be given by name.**
`from_string` only accepts separators as keyword arguments:

```python
CatalogName.from_string("main_dev", suffix_separator="_")   # fine
CatalogName.from_string("main_dev", "_")                    # TypeError
```

---

## Errors you might see

The package stops you from building broken names.

| What you did                                  | Error        |
|-----------------------------------------------|--------------|
| Text with too few or too many dots (`main.sales`) | `ValueError: string must contain exactly two full stops.` |
| An empty piece (`main..customers`, `__customers`) | `ValueError: ... must be a non-empty string` |
| A dot inside a piece (`TableName(name="a.b")`) | `ValueError: ... must not contain .` |
| Plain text where an object is needed (`CatalogSchemaTable(catalog="main", ...)`) | `TypeError: catalog must be an instance of CatalogName.` |
| A field that doesn't exist (`with_attribute(wrong=1)`) | `TypeError: attributes not recognised: wrong` |

> Tip: when building a `CatalogSchemaTable` from scratch, wrap the catalog and
> schema in `CatalogName(...)` and `SchemaName(...)`. Or just use
> `CatalogSchemaTable.from_string("catalog.schema.table")`.

---

## For developers

```bash
pip install -e .[dev]   # install with dev tools
pytest                  # run tests
mypy src                # type checking
ruff check .            # linting
```

---

## License

MIT

## Author

Milan Kundra