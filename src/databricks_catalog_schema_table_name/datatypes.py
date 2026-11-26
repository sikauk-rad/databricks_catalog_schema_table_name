import builtins
from typing import Any, ClassVar, Self

from msgspec import UNSET, Struct, UnsetType

from .parsing import split_prefix, split_suffix
from .validation import validate_affix, validate_name, validate_separator


class StructWithAttribute(Struct, frozen = True):

    """
    Base class for frozen structs supporting attribute replacement.

    Provides a convenience method for creating modified copies of frozen struct instances
    with improved error reporting for invalid field names. Copies are always built 
    through the struct's constructor, so any validation defined in ``__post_init__`` is 
    re-applied to the new instance.
    """

    def with_attribute(
        self,
        **kwargs: Any,
    ) -> Self:

        """
        Return a copy of the struct with the given attributes replaced.

        Parameters
        ----------
        **kwargs : Any
            Field names and their new values. Each key must correspond to an existing 
            field on the struct.

        Returns
        -------
        Self
            A new struct instance with the specified fields replaced. All unspecified 
            fields retain their original values.

        Raises
        ------
        TypeError
            If any key in ``kwargs`` does not correspond to an existing field on the 
            struct. The error message lists the unrecognised field names. May also be 
            raised by ``__post_init__`` if a new value has an invalid type.
        ValueError
            If a new value fails validation in ``__post_init__``.
        """

        if (bad_keys := kwargs.keys() - {*self.__struct_fields__}):
            raise TypeError(f'attributes not recognised: {", ".join(sorted(bad_keys))}')
        else:
            fields = {field: getattr(self, field) for field in self.__struct_fields__}
            return type(self)(**(fields | kwargs))


    @property
    def str(self) -> builtins.str:

        """
        Render the object as a string.

        Returns
        -------
        str
            Equivalent to ``str(self)``.
        """

        return builtins.str(self)


class AffixedName(StructWithAttribute, frozen = True, kw_only = True):

    """
    Base class for catalog, schema, and table names.

    Encapsulates a core name together with an optional prefix, an optional suffix, and 
    the separators joining them. The full name can be reconstructed via ``str()``.

    Subclasses must provide defaults for ``prefix_separator`` and ``suffix_separator``, 
    and must set the class variables ``parsing_prefix_separator`` and 
    ``parsing_suffix_separator``, which control how :meth:`from_string` splits a raw 
    string when no separator is given explicitly.

    Parameters
    ----------
    prefix : str or None, optional
        Optional prefix component prepended to the name. Must be non-empty and must not 
        contain ``'.'`` if given. Defaults to ``None``.
    name : str
        The core name. Must be non-empty and must not contain ``'.'``.
    suffix : str or None, optional
        Optional suffix component appended to the name. Must be non-empty and must not 
        contain ``'.'`` if given. Defaults to ``None``.
    prefix_separator : str
        String separating the prefix from the name. Must not contain ``'.'``.
    suffix_separator : str
        String separating the name from the suffix. Must not contain ``'.'``.

    Attributes
    ----------
    parsing_prefix_separator : str or None
        Class-level separator used by :meth:`from_string` to extract the prefix when no 
        ``prefix_separator`` is given. ``None`` means no prefix is extracted.
    parsing_suffix_separator : str or None
        Class-level separator used by :meth:`from_string` to extract the suffix when no 
        ``suffix_separator`` is given. ``None`` or ``''`` means no suffix is extracted.
    """

    parsing_prefix_separator: ClassVar[str | None]
    parsing_suffix_separator: ClassVar[str | None]

    prefix: str | None = None
    name: str
    suffix: str | None = None
    prefix_separator: str
    suffix_separator: str


    def __post_init__(
        self,
    ) -> None:

        """
        Validate the components after initialisation.

        Raises
        ------
        TypeError
            If any component has an invalid type.
        ValueError
            If the name, prefix, or suffix is empty, or if any component contains 
            ``'.'``.
        """

        validate_name(self.name)
        validate_affix(self.prefix, 'prefix')
        validate_separator(self.prefix_separator, 'prefix_separator')
        validate_affix(self.suffix, 'suffix')
        validate_separator(self.suffix_separator, 'suffix_separator')


    def __str__(self) -> str:

        """
        Render the full name as a string.

        Returns
        -------
        str
            The concatenation of prefix, name, and suffix using their respective 
            separators. Components that are ``None`` are omitted, along with their 
            separators.
        """

        rendered_name = self.name

        if (prefix := self.prefix) is not None:
            rendered_name = f'{prefix}{self.prefix_separator}{rendered_name}'

        if (suffix := self.suffix) is not None:
            rendered_name = f'{rendered_name}{self.suffix_separator}{suffix}'

        return rendered_name


    def with_prefix(
        self,
        prefix: str | None,
    ) -> Self:

        """
        Return a copy with the prefix replaced.

        Parameters
        ----------
        prefix : str or None
            The new prefix value. Set to ``None`` to remove the prefix.

        Returns
        -------
        Self
            A new instance with the updated prefix.
        """

        return self.with_attribute(prefix = prefix)


    def with_prefix_separator(
        self,
        prefix_separator: str,
    ) -> Self:

        """
        Return a copy with the prefix separator replaced.

        Parameters
        ----------
        prefix_separator : str
            The new prefix separator value.

        Returns
        -------
        Self
            A new instance with the updated prefix separator.
        """

        return self.with_attribute(prefix_separator = prefix_separator)


    def with_name(
        self,
        name: str,
    ) -> Self:

        """
        Return a copy with the core name replaced.

        Parameters
        ----------
        name : str
            The new name value.

        Returns
        -------
        Self
            A new instance with the updated name.
        """

        return self.with_attribute(name = name)


    def with_suffix(
        self,
        suffix: str | None,
    ) -> Self:

        """
        Return a copy with the suffix replaced.

        Parameters
        ----------
        suffix : str or None
            The new suffix value. Set to ``None`` to remove the suffix.

        Returns
        -------
        Self
            A new instance with the updated suffix.
        """

        return self.with_attribute(suffix = suffix)


    def with_suffix_separator(
        self,
        suffix_separator: str,
    ) -> Self:

        """
        Return a copy with the suffix separator replaced.

        Parameters
        ----------
        suffix_separator : str
            The new suffix separator value.

        Returns
        -------
        Self
            A new instance with the updated suffix separator.
        """

        return self.with_attribute(suffix_separator = suffix_separator)


    @classmethod
    def from_string(
        cls,
        string: str,
        *,
        prefix_separator: str | None | UnsetType = UNSET,
        suffix_separator: str | None | UnsetType = UNSET,
    ) -> Self:

        """
        Parse an instance from a raw string.

        The prefix is split from the start of the string on the first occurrence of 
        ``prefix_separator``. The suffix is then split from the end of the remainder on 
        the last occurrence of ``suffix_separator``. If a separator is falsy (empty 
        string or ``None``) or does not occur in the string, the corresponding affix is 
        treated as absent.

        A falsy separator only disables parsing of its affix: the resulting instance 
        keeps the class's default separator for that affix, so it compares equal to an 
        instance built directly with the constructor.

        Parameters
        ----------
        string : str
            The raw string to parse.
        prefix_separator : str or None, optional
            Separator used to split the prefix from the remainder of the string. If not 
            given, the class variable ``parsing_prefix_separator`` is used.
        suffix_separator : str or None, optional
            Separator used to split the suffix from the name. If not given, the class 
            variable ``parsing_suffix_separator`` is used.

        Returns
        -------
        Self
            A new instance with components populated from the string.

        Raises
        ------
        ValueError
            If a parsed component fails validation, e.g. an empty name or an empty 
            affix.
        """

        if isinstance(prefix_separator, UnsetType):
            prefix_separator = cls.parsing_prefix_separator

        if isinstance(suffix_separator, UnsetType):
            suffix_separator = cls.parsing_suffix_separator

        prefix, remainder = split_prefix(
            string = string,
            prefix_separator = prefix_separator,
        )
        name, suffix = split_suffix(
            string = remainder,
            suffix_separator = suffix_separator,
        )

        # Falsy separators are left out so that the struct's own defaults apply.
        explicit_separators: dict[str, str] = {}

        if prefix_separator:
            explicit_separators['prefix_separator'] = prefix_separator

        if suffix_separator:
            explicit_separators['suffix_separator'] = suffix_separator

        return cls(
            prefix = prefix,
            name = name,
            suffix = suffix,
            **explicit_separators,
        )