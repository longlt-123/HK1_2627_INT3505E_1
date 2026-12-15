from unittest.mock import Mock, patch

import pytest

from uetshop_sdk import APIError, UetShopClient


def response(status, **headers):
    result = Mock(status_code=status, headers=headers)
    result.json.return_value = {"ok": True} if status == 200 else {"error": {"code": "oops", "message": "test"}}
    return result


@patch("uetshop_sdk.client.time.sleep")
def test_retry_429_and_5xx(sleep):
    c = UetShopClient("sk_test_c1", base="http://localhost:5000/")
    c.session.request = Mock(side_effect=[response(429, **{"Retry-After": "3"}), response(503), response(200)])
    assert c.pricing() == {"ok": True}
    assert [call.args[0] for call in sleep.call_args_list] == [3, 2]
    assert c.session.headers["X-API-Key"] == "sk_test_c1"


@pytest.mark.parametrize("status,attempts", [(401, 1), (400, 1), (500, 3), (429, 3)])
@patch("uetshop_sdk.client.time.sleep")
def test_error_status_and_retry_budget(sleep, status, attempts):
    c = UetShopClient("sk_live_demo", retries=2)
    c.session.request = Mock(return_value=response(status))
    with pytest.raises(APIError) as exc:
        c.list_returns()
    assert exc.value.status == status and exc.value.code == "oops"
    assert c.session.request.call_count == attempts and sleep.call_count == attempts - 1


def test_bad_key():
    with pytest.raises(ValueError):
        UetShopClient("wrong")
