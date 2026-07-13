import info_spider


class DummyResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def test_fetch_author_follower_count_uses_relation_api(monkeypatch):
    calls = []
    info_spider.FOLLOWER_COUNT_CACHE.clear()

    def fake_get(url, params=None, headers=None, timeout=None):
        calls.append(
            {
                "url": url,
                "params": params,
                "headers": headers,
                "timeout": timeout,
            }
        )
        return DummyResponse(
            {
                "code": 0,
                "data": {
                    "follower": 123456,
                },
            }
        )

    monkeypatch.setattr(info_spider.requests, "get", fake_get)

    follower_count = info_spider.fetch_author_follower_count(
        998877,
        cookie="SESSDATA=test",
    )

    assert follower_count == 123456
    assert calls[0]["url"] == info_spider.RELATION_STAT_API
    assert calls[0]["params"] == {"vmid": 998877}


def test_resolve_author_info_prefers_inline_fans():
    author_name, author_fans = info_spider.resolve_author_info(
        {
            "name": "up主",
            "mid": 123,
            "fans": 789,
        }
    )

    assert author_name == "up主"
    assert author_fans == 789


def test_resolve_author_info_falls_back_to_relation_api(monkeypatch):
    def fake_fetch(mid, cookie=None):
        assert mid == 123
        assert cookie == "SESSDATA=test"
        return 456789

    monkeypatch.setattr(
        info_spider,
        "fetch_author_follower_count",
        fake_fetch,
    )

    author_name, author_fans = info_spider.resolve_author_info(
        {
            "name": "up主",
            "mid": 123,
        },
        cookie="SESSDATA=test",
    )

    assert author_name == "up主"
    assert author_fans == 456789
