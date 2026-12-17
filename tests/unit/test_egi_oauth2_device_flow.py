import json

import pytest

from esgcet.util import egi_oauth2_device_flow as egi
from esgcet.util.egi_oauth2_device_flow import OAuthDeviceFlowPKCE


@pytest.fixture
def make_flow(tmp_path, monkeypatch):
    """Build an OAuthDeviceFlowPKCE without network access, using a temp token file."""
    monkeypatch.setattr(
        egi.requests,
        "get",
        lambda url, *a, **k: type(
            "R", (), {"json": lambda self: {"template": "scope-{data_node}"}}
        )(),
    )

    def _make(refresh_file, data_node="esgf-node.example.org"):
        return OAuthDeviceFlowPKCE(
            client_id="cid",
            client_secret="",
            device_endpoint="https://example.test/device",
            token_endpoint="https://example.test/token",
            scope_endpoint="https://example.test/scope",
            data_node=data_node,
            refresh_file=str(refresh_file),
        )

    return _make


def test_load_token_returns_empty_when_node_missing(tmp_path, make_flow):
    """A token file with entries for other nodes must not crash for a new node."""
    token_file = tmp_path / "tokens.json"
    token_file.write_text(json.dumps({"other-node.example.org": {"access_token": "x"}}))

    flow = make_flow(token_file, data_node="esgf-node.example.org")

    assert flow.token_data == {}


def test_load_token_returns_empty_for_legacy_flat_format(tmp_path, make_flow):
    """A pre-per-node token file (flat dict of token fields) must not crash."""
    token_file = tmp_path / "tokens.json"
    token_file.write_text(json.dumps({"access_token": "x", "refresh_token": "y"}))

    flow = make_flow(token_file)

    assert flow.token_data == {}


def test_load_token_returns_stored_node_entry(tmp_path, make_flow):
    """The entry for this node is returned when present."""
    stored = {"access_token": "x", "expires_at": 9e12}
    token_file = tmp_path / "tokens.json"
    token_file.write_text(json.dumps({"esgf-node.example.org": stored}))

    flow = make_flow(token_file)

    assert flow.token_data == stored
