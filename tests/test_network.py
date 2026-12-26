import pytest

from app.network import diagnose


def test_healthy_network_has_no_findings():
    assert diagnose("healthy") == []


@pytest.mark.parametrize("scenario,expected", [
    ("no_gateway", "internet gateway is attached"),
    ("no_route", "no 0.0.0.0/0 route"),
    ("blocked_egress", "no outbound"),
    ("no_public_ip", "no public IP"),
])
def test_fault_is_detected(scenario, expected):
    assert any(expected in finding for finding in diagnose(scenario))
