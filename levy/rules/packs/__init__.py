"""Importing this package registers every rule pack."""
from . import us_federal, us_in, in_gst, gb_vat  # noqa: F401
from ..pack import get_pack, REGISTRY  # noqa: F401
