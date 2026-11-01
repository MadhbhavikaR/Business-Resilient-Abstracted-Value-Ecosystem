"""Public BRAVE SDK contracts for extension authors.

Import from this module when you build an extension in another repository.
It provides stable contract classes without needing to know BRAVE internals.
"""

from brave_sdk.core.bus.output import Output
from brave_sdk.core.extensions.cli_contract import CliExtensionContract
from brave_sdk.core.extensions.cli_invocation import CliInvocation
from brave_sdk.core.extensions.contract import ExtensionContract

__all__ = [
    "CliExtensionContract",
    "CliInvocation",
    "ExtensionContract",
    "Output",
]
