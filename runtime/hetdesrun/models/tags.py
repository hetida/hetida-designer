"""Tags of transformation revisions and filtering by them"""

import re
import unicodedata
from collections.abc import Collection
from enum import StrEnum
from typing import Annotated, Any

from pydantic import BeforeValidator, Field

# Reserved for the base components and workflows shipped with hetida designer. The frontend
# and the MCP tools offer no new revisions of transformation revisions with this tag and do
# not allow to add it. The API accepts it, since deploying the base transformations needs it.
BASE_TAG = "base"

MAX_TAG_LENGTH = 30


def _normalize_tag(value: Any) -> Any:
    """Strip whitespace and use one encoding for e.g. umlauts, which unicode has several of

    The case is kept.
    """
    if isinstance(value, str):
        return unicodedata.normalize("NFC", value.strip())
    return value


# \w matches letters of any language (including umlauts), digits and the underscore.
# No quotes, so that a tag can be found in the json text of the tags stored in the db.
Tag = Annotated[
    str,
    Field(min_length=1, max_length=MAX_TAG_LENGTH, pattern=re.compile(r"^[\w.\-]+$")),
    BeforeValidator(_normalize_tag),
]


class TagConjunction(StrEnum):
    OR = "or"
    AND = "and"


def normalized_tag_list(tags: Collection[str]) -> list[str]:
    """Without duplicates and in a stable order, for comparisons and exported files"""
    return sorted(set(tags))


def tags_match(
    tags: Collection[str], filter_tags: Collection[str], conjunction: TagConjunction
) -> bool:
    """Whether tags contain at least one (OR) respectively all (AND) of the filter tags

    Upper and lower case are distinguished. The db query (see tags_condition in
    hetdesrun.persistence.dbservice.revision) must filter in the same way.
    """
    combine = all if conjunction is TagConjunction.AND else any
    return combine(tag in tags for tag in filter_tags)
