"""UUID generation for new backend records."""

import sys
from uuid import UUID

if sys.version_info >= (3, 14):
    from uuid import uuid7
else:
    from uuid_utils.compat import uuid7


def new_id() -> UUID:
    """Allocate a UUIDv7 once when a record is created."""
    return uuid7()
