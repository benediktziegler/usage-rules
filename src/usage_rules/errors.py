"""Exception types raised by usage-rules."""


class UsageRulesError(Exception):
    """Base class for every error the CLI reports as ``usage-rules: error: ...``."""


class ConfigError(UsageRulesError):
    """The ``[tool.usage-rules]`` configuration is invalid or refers to missing rules."""


class DiscoveryError(UsageRulesError):
    """An installed package advertises usage rules that cannot be loaded."""


class RegionError(UsageRulesError):
    """A managed region in a target file is malformed."""
