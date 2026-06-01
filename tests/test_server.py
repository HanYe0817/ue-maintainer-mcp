from __future__ import annotations


def test_server_imports() -> None:
    from ue_maintainer_mcp.server import mcp

    assert mcp.name == "ue-maintainer-mcp"
