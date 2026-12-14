"""Plan a sync: turn configuration and discovered rule sources into a :class:`Workspace`."""

from usage_rules import config, discover, formats, select, workspace


def build(cfg: config.Config, sources: dict[str, discover.RuleSource]) -> workspace.Workspace:
    """Compute the desired state of every target without touching the disk.

    Args:
        cfg: Validated configuration.
        sources: Discovered rule sources by name.

    Returns:
        A workspace holding the planned files; call ``changes()`` or ``apply()`` on it.

    Raises:
        ConfigError: A selector refers to rules that are not installed.
        RegionError: A target file contains malformed managed regions.
    """
    ws = workspace.Workspace(cfg.root)
    for target in cfg.targets:
        ws.watch(file=target.file, directory=target.dir)
        formats.RENDERERS[target.format](ws, target, select.resolve(target, sources))
    ws.prune()
    return ws
