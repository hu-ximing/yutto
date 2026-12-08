from __future__ import annotations

from typing import Any, cast

import pytest
from returns.result import Success

from yutto.api.ugc_video import (
    get_ugc_video_info,
    get_ugc_video_list,
    get_ugc_video_playurl,
    get_ugc_video_subtitles,
)
from yutto.core.execution import ExecutionScope
from yutto.types import AId, BvId, CId, EpisodeId
from yutto.utils.fetcher import Fetcher, create_client
from yutto.utils.functional import as_sync


@pytest.mark.api
@pytest.mark.ci_skip
@as_sync
async def test_get_ugc_video_info():
    bvid = BvId("BV1q7411v7Vd")
    aid = AId("84271171")
    avid = bvid
    episode_id = EpisodeId("300998")

    async with create_client() as client:
        scope = ExecutionScope(client)
        video_info = await get_ugc_video_info(scope, avid=avid)

        assert video_info["avid"] == aid or video_info["avid"] == bvid
        assert video_info["aid"] == aid
        assert video_info["bvid"] == bvid
        assert video_info["episode_id"] == episode_id
        assert video_info["is_bangumi"] is True

        assert video_info["pages"]
        assert video_info["pages"][0]["cid"] == CId("144541892")

        assert video_info["title"] == "【独播】我的三体之章北海传 第1集"


@pytest.mark.api
@pytest.mark.ci_skip
@as_sync
async def test_get_ugc_video_title():
    avid = BvId("BV1vZ4y1M7mQ")
    async with create_client() as client:
        scope = ExecutionScope(client)
        title = (await get_ugc_video_list(scope, avid))["title"]
        assert title == "用 bilili 下载 B 站视频"


@pytest.mark.api
@pytest.mark.ci_skip
@as_sync
async def test_get_ugc_video_list():
    avid = BvId("BV1vZ4y1M7mQ")
    async with create_client() as client:
        scope = ExecutionScope(client)
        ugc_video_list = (await get_ugc_video_list(scope, avid))["pages"]
        assert ugc_video_list[0]["id"] == 1
        assert ugc_video_list[0]["name"] == "bilili 特性以及使用方法简单介绍"
        assert ugc_video_list[0]["cid"] == CId("222190584")
        assert ugc_video_list[0]["metadata"] is not None
        assert ugc_video_list[0]["metadata"]["title"] == "bilili 特性以及使用方法简单介绍"
        assert ugc_video_list[0]["metadata"]["website"] == "https://www.bilibili.com/video/BV1vZ4y1M7mQ"

        assert ugc_video_list[1]["id"] == 2
        assert ugc_video_list[1]["name"] == "bilili 环境配置方法"
        assert ugc_video_list[1]["cid"] == CId("222200470")
        assert ugc_video_list[1]["metadata"] is not None
        assert ugc_video_list[1]["metadata"]["title"] == "bilili 环境配置方法"
        assert ugc_video_list[0]["metadata"]["website"] == "https://www.bilibili.com/video/BV1vZ4y1M7mQ"


@pytest.mark.api
@pytest.mark.ci_skip
@as_sync
async def test_get_ugc_video_playurl():
    avid = BvId("BV1vZ4y1M7mQ")
    cid = CId("222190584")
    async with create_client() as client:
        scope = ExecutionScope(client)
        playlist = await get_ugc_video_playurl(scope, avid, cid)
        assert len(playlist[0]) > 0
        assert len(playlist[1]) > 0


# The latest subtitle API needs login, so this test is skipped.
# We need to find a way to test theses APIs.
@pytest.mark.skip
@pytest.mark.api
@as_sync
async def test_get_ugc_video_subtitles():
    avid = BvId("BV1Ra411A7kN")
    cid = CId("253246252")
    async with create_client() as client:
        scope = ExecutionScope(client)
        subtitles = await get_ugc_video_subtitles(scope, avid=avid, cid=cid)
        assert len(subtitles) > 0
        assert len(subtitles[0]["lines"]) > 0


@pytest.mark.processor
@pytest.mark.parametrize(
    ("avid", "expected_key", "expected_value"),
    [
        (BvId("BV13EnG63ESV"), "bvid", "BV13EnG63ESV"),
        (AId("117461030542986"), "aid", "117461030542986"),
    ],
)
@as_sync
async def test_get_ugc_video_info_uses_wbi_view(
    monkeypatch: pytest.MonkeyPatch,
    avid: AId | BvId,
    expected_key: str,
    expected_value: str,
):
    captured: list[tuple[str, dict[str, Any] | None]] = []

    async def fake_fetch_json(
        scope: ExecutionScope,
        url: str,
        *,
        params: dict[str, Any] | None = None,
    ):
        captured.append((url, params))
        if url == "https://api.bilibili.com/x/web-interface/nav":
            return Success(
                {
                    "data": {
                        "wbi_img": {
                            "img_url": "https://i0.hdslb.com/bfs/wbi/7cd084941338484aae1ad9425b84077c.png",
                            "sub_url": "https://i0.hdslb.com/bfs/wbi/4932caff0ff746eab6f01bf08b70ac45.png",
                        }
                    }
                }
            )
        if url == "https://api.bilibili.com/x/web-interface/wbi/view":
            return Success(
                {
                    "code": 0,
                    "data": {
                        "bvid": "BV13EnG63ESV",
                        "aid": 117461030542986,
                        "pic": "https://example.com/cover.jpg",
                        "title": "测试标题",
                        "pubdate": 1700000000,
                        "desc": "测试简介",
                        "tname": "生活",
                        "owner": {
                            "name": "测试UP",
                            "face": "https://example.com/face.jpg",
                            "mid": 12345,
                        },
                        "pages": [{"cid": 42843178215, "part": "P1"}],
                    },
                }
            )
        if url.startswith("http://api.bilibili.com/x/tag/archive/tags"):
            return Success({"code": 0, "data": [{"tag_name": "测试标签"}]})
        raise AssertionError(f"unexpected url: {url}")

    monkeypatch.setattr(Fetcher, "fetch_json", fake_fetch_json)
    scope = ExecutionScope(cast("Any", object()))

    video_info = await get_ugc_video_info(scope, avid)

    assert video_info["bvid"] == BvId("BV13EnG63ESV")
    assert video_info["aid"] == AId("117461030542986")
    assert video_info["title"] == "测试标题"
    assert video_info["tag"] == ["测试标签"]
    assert captured[1][0] == "https://api.bilibili.com/x/web-interface/wbi/view"
    view_params = captured[1][1]
    assert view_params is not None
    assert view_params[expected_key] == expected_value
    assert ("aid" if expected_key == "bvid" else "bvid") not in view_params
    assert "w_rid" in view_params
    assert "wts" in view_params
