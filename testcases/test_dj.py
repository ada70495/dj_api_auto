"""DJ 音乐播放器：歌单查询、播放、暂停、切歌、音量、均衡器、播放模式"""
import os

import allure
import pytest
import yaml

from api.dj_api import DjApi
from common.assert_handler import AssertHandler

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

with open(os.path.join(DATA_DIR, "dj_data.yaml"), "r", encoding="utf-8") as _f:
    DJ = yaml.safe_load(_f)


@allure.feature("DJ 音乐播放器")
class TestDjApi:

    @allure.story("查询歌单")
    def test_playlist(self, client):
        resp = DjApi(client).playlist()
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], 200, "业务码")
        a.eq(body["data"]["total"], len(body["data"]["list"]), "total 与列表长度一致")
        a.gt(body["data"]["total"], 0, "歌曲总数")
        for song in body["data"]["list"]:
            a.contains(song, "song_id", "歌曲字段 song_id")
            a.not_none(song.get("name"), "歌曲名称")
            a.gt(song.get("duration", 0), 0, "歌曲时长")
        a.finish()

    @allure.story("播放歌曲")
    @pytest.mark.parametrize("case", DJ["play_cases"], ids=lambda c: c["case_name"])
    def test_play(self, client, case):
        resp = DjApi(client).play(case["song_id"])
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], case["expect"]["code"], "业务码")
        if body["code"] == 200:
            a.eq(body["data"]["song_id"], case["song_id"], "播放的歌曲ID")
            a.eq(body["data"]["playing"], True, "播放状态")
            a.gt(body["data"]["duration"], 0, "歌曲时长")
        else:
            a.contains(body["msg"], case["expect"]["msg"], "错误提示")
        a.finish()

    @allure.story("暂停播放")
    def test_pause(self, client):
        dj = DjApi(client)
        dj.play(1)

        resp = dj.pause()
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], 200, "业务码")
        a.eq(body["data"]["playing"], False, "暂停后播放状态")
        a.eq(body["data"]["song_id"], 1, "暂停后仍指向当前歌曲")
        a.finish()

    @allure.story("未播放时暂停")
    def test_pause_without_playing(self, client):
        client.post("/__admin/reset")

        resp = DjApi(client).pause()
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], 400, "业务码")
        a.contains(body["msg"], "没有正在播放", "错误提示")
        a.finish()

    @allure.story("切换到下一首")
    def test_next_song(self, client):
        dj = DjApi(client)
        dj.play(1)

        resp = dj.next_song()
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], 200, "业务码")
        a.eq(body["data"]["song_id"], 2, "应切到第二首")
        a.eq(body["data"]["playing"], True, "切歌后处于播放状态")
        a.finish()

    @allure.story("未播放时切下一首")
    def test_next_without_playing(self, client):
        client.post("/__admin/reset")

        resp = DjApi(client).next_song()
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], 400, "业务码")
        a.contains(body["msg"], "没有正在播放", "错误提示")
        a.finish()

    @allure.story("切换到上一首")
    def test_prev_song(self, client):
        dj = DjApi(client)
        dj.play(2)

        resp = dj.prev_song()
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], 200, "业务码")
        a.eq(body["data"]["song_id"], 1, "应切回第一首")
        a.eq(body["data"]["playing"], True, "切歌后处于播放状态")
        a.finish()

    @allure.story("首曲向前切时循环到末曲")
    def test_prev_song_from_first(self, client):
        dj = DjApi(client)
        dj.play(1)

        resp = dj.prev_song()
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], 200, "业务码")
        a.eq(body["data"]["song_id"], len(DjApi(client).playlist().json()["data"]["list"]), "应循环到最后一首")
        a.finish()

    @allure.story("设置音量")
    @pytest.mark.parametrize("case", DJ["volume_cases"], ids=lambda c: c["case_name"])
    def test_volume(self, client, case):
        resp = DjApi(client).volume(case["volume"])
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], case["expect"]["code"], "业务码")
        if body["code"] == 200:
            a.eq(body["data"]["volume"], case["volume"], "音量已生效")
        else:
            a.contains(body["msg"], case["expect"]["msg"], "错误提示")
        a.finish()

    @allure.story("切换均衡器")
    @pytest.mark.parametrize("case", DJ["eq_cases"], ids=lambda c: c["case_name"])
    def test_eq(self, client, case):
        resp = DjApi(client).eq(case["mode"])
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], case["expect"]["code"], "业务码")
        if body["code"] == 200:
            a.eq(body["data"]["mode"], case["mode"], "均衡器已生效")
        else:
            a.contains(body["msg"], case["expect"]["msg"], "错误提示")
        a.finish()

    @allure.story("切换播放模式")
    @pytest.mark.parametrize("case", DJ["play_mode_cases"], ids=lambda c: c["case_name"])
    def test_play_mode(self, client, case):
        resp = DjApi(client).play_mode(case["mode"])
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], case["expect"]["code"], "业务码")
        if body["code"] == 200:
            a.eq(body["data"]["mode"], case["mode"], "播放模式已生效")
        else:
            a.contains(body["msg"], case["expect"]["msg"], "错误提示")
        a.finish()

    @allure.story("音量传入非整数被拒")
    def test_volume_with_non_integer(self, client):
        """音量只接受整数，字符串与浮点都不写入状态"""
        dj = DjApi(client)

        str_resp = dj.volume("60").json()
        a = AssertHandler()
        a.eq(str_resp["code"], 400, "字符串音量返回400")
        a.contains(str_resp["msg"], "0-100", "错误提示")
        a.finish()

        float_resp = dj.volume(60.5).json()
        a2 = AssertHandler()
        a2.eq(float_resp["code"], 400, "浮点音量返回400")
        a2.finish()

    @allure.story("音量连续设置后状态正确")
    def test_volume_sequence_state(self, client):
        """依次设置 50 → 0 → 100，每一步都从服务端状态读回音量"""
        dj = DjApi(client)

        for volume in DJ["volume_sequence"]:
            resp = dj.volume(volume).json()
            state = dj.status().json()["data"]

            a = AssertHandler()
            a.eq(resp["code"], 200, f"设置音量 {volume} 业务码")
            a.eq(resp["data"]["volume"], volume, f"响应音量 {volume}")
            a.eq(state["volume"], volume, f"服务端音量 {volume}")
            a.finish()

    @allure.story("均衡器切回默认档")
    def test_eq_reset_to_normal(self, client):
        """先切 rock 再切回 normal，服务端均衡器状态应为 normal"""
        dj = DjApi(client)
        dj.eq(DJ["eq_reset"]["from"])

        resp = dj.eq(DJ["eq_reset"]["to"]).json()
        state = dj.status().json()["data"]

        a = AssertHandler()
        a.eq(resp["code"], 200, "业务码")
        a.eq(resp["data"]["mode"], DJ["eq_reset"]["to"], "响应均衡器档位")
        a.eq(state["eq"], DJ["eq_reset"]["to"], "服务端均衡器状态")
        a.finish()

    @allure.story("暂停后重新播放恢复")
    def test_resume_after_pause(self, client):
        dj = DjApi(client)
        dj.play(1)
        dj.pause()

        resp = dj.play(1)
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], 200, "业务码")
        a.eq(body["data"]["song_id"], 1, "仍为暂停前的歌曲")
        a.eq(body["data"]["playing"], True, "重新播放后应恢复播放状态")
        a.finish()

    @allure.story("播放不存在的歌曲不改变播放状态")
    def test_play_missing_keeps_state(self, client):
        """播放失败只返回 404，不写入当前曲目，播放标记保持未播放"""
        client.post("/__admin/reset")
        dj = DjApi(client)

        resp = dj.play(DJ["play_missing_state"]["song_id"]).json()
        state = dj.status().json()["data"]

        a = AssertHandler()
        a.eq(resp["code"], 404, "业务码")
        a.contains(resp["msg"], "歌曲不存在", "错误提示")
        a.eq(state["playing"], False, "仍为未播放")
        a.eq(state["current"], None, "当前曲目为空")
        a.eq(state["current_name"], None, "当前曲目名称为空")
        a.finish()

    @allure.story("末曲向后切时循环回首曲")
    def test_next_song_from_last(self, client):
        """歌单末曲 next 回到第一首，播放状态保持"""
        dj = DjApi(client)
        last_id = dj.playlist().json()["data"]["list"][-1]["song_id"]
        first_id = dj.playlist().json()["data"]["list"][0]["song_id"]
        dj.play(DJ["last_song_next"]["song_id"])

        resp = dj.next_song()
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], 200, "业务码")
        a.eq(body["data"]["song_id"], first_id, "末曲向后切应回到首曲")
        a.eq(body["data"]["song_id"] != last_id, True, "切歌后不再是末曲")
        a.eq(body["data"]["playing"], True, "切歌后处于播放状态")
        a.finish()

    @allure.story("音量越界后保持已生效的上界值")
    def test_volume_overflow_keeps_state(self, client):
        """先设置 100 生效，再设 101 被拒，服务端音量仍是 100"""
        dj = DjApi(client)
        cfg = DJ["volume_overflow"]
        dj.volume(cfg["valid"])

        resp = dj.volume(cfg["overflow"]).json()
        state = dj.status().json()["data"]

        a = AssertHandler()
        a.eq(resp["code"], 400, "业务码")
        a.contains(resp["msg"], "0-100", "错误提示")
        a.eq(state["volume"], cfg["valid"], "越界设置不覆盖已生效的音量")
        a.finish()

    @allure.story("暂停后切下一首恢复播放")
    def test_next_after_pause_resumes(self, client):
        """暂停后当前曲目仍在，next 以它为准前进一首，并把状态改回播放中"""
        dj = DjApi(client)
        current = DJ["pause_next"]["song_id"]
        dj.play(current)
        dj.pause()

        resp = dj.next_song().json()
        state = dj.status().json()["data"]

        a = AssertHandler()
        a.eq(resp["code"], 200, "业务码")
        a.eq(resp["data"]["song_id"], current + 1, "从当前曲目前进一首")
        a.eq(resp["data"]["playing"], True, "切歌后恢复播放")
        a.eq(state["current"], current + 1, "服务端当前曲目")
        a.eq(state["playing"], True, "服务端播放状态")
        a.finish()

    @allure.story("切歌后时长与歌单一致")
    def test_next_song_duration_matches_playlist(self, client):
        """从歌单第 1 首 next 到第 2 首，返回的名称与时长取自歌单同一条记录"""
        dj = DjApi(client)
        cfg = DJ["duration_match"]
        songs = dj.playlist().json()["data"]["list"]
        start, expect = songs[cfg["from_index"]], songs[cfg["to_index"]]
        dj.play(start["song_id"])

        resp = dj.next_song().json()
        state = dj.status().json()["data"]

        a = AssertHandler()
        a.eq(resp["code"], 200, "业务码")
        a.eq(resp["data"]["song_id"], expect["song_id"], "切歌后的歌曲ID")
        a.eq(resp["data"]["duration"], expect["duration"], "返回时长应与歌单一致")
        a.eq(state["current_name"], expect["name"], "服务端当前曲目名称")
        a.eq(state["current"], expect["song_id"], "服务端当前曲目ID")
        a.finish()

    @allure.story("单曲循环模式下手动切歌")
    def test_single_mode_next_advances(self, client):
        """single 模式只影响自动续播，手动 next 仍按歌单顺序前进一首，模式保持不变"""
        dj = DjApi(client)
        cfg = DJ["single_mode_next"]
        dj.play_mode(cfg["mode"])
        dj.play(cfg["song_id"])

        resp = dj.next_song().json()
        state = dj.status().json()["data"]

        a = AssertHandler()
        a.eq(resp["code"], 200, "业务码")
        a.eq(resp["data"]["song_id"], cfg["expect_next"], "单曲模式下 next 仍前进一首")
        a.eq(resp["data"]["playing"], True, "切歌后处于播放状态")
        a.eq(state["play_mode"], cfg["mode"], "切歌不改变播放模式")
        a.finish()
