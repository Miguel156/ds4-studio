import asyncio

import pytest
from aiohttp.test_utils import TestClient, TestServer

from app.server import create_app
from tests.fakes import FakeDS4Device, FakeVirtualPad, make_report, ready_dependencies


def test_rest_and_websocket_with_fake_device(tmp_path):
    dev = FakeDS4Device()

    async def scenario():
        app = create_app(
            data_dir=tmp_path / "data",
            device_factory=lambda: dev,
            virtual_factory=FakeVirtualPad,
            dependency_manager=ready_dependencies(),
        )
        client = TestClient(TestServer(app))
        await client.start_server()
        try:
            health = await client.get("/api/health")
            data = await health.json()
            assert health.status == 200
            assert data["ok"] is True and data["app"] == "DS4 Studio"
            assert data["version"] == "1.1.0"
            assert data["dependencies_ok"] is True

            index = await client.get("/")
            html = await index.text()
            assert index.status == 200 and "DS4 Studio" in html

            cfg_resp = await client.get("/api/config")
            cfg = (await cfg_resp.json())["config"]
            assert set(cfg) == {"left", "right"}

            loop = asyncio.get_running_loop()

            async def wait_state(predicate, timeout=3.0):
                deadline = loop.time() + timeout
                last = None
                while loop.time() < deadline:
                    response = await client.get("/api/state")
                    last = await response.json()
                    if predicate(last):
                        return last
                    await asyncio.sleep(0.05)
                raise AssertionError(f"timeout aguardando estado; ultimo={last}")

            await wait_state(lambda s: s["device"]["connected"])
            dev.reports.append(make_report(lx=250, ly=128, rx=128, ry=128))
            state = await wait_state(
                lambda s: s["sticks"] is not None
                and abs(s["sticks"]["left"]["raw_avg"]["x"] - 250.0) < 0.01
            )
            assert state["input"]["raw"]["left"] == {"x": 250, "y": 128}

            new_cfg = cfg
            new_cfg["left"]["deadzone"] = 8.0
            put_resp = await client.put("/api/config", json=new_cfg)
            put_data = await put_resp.json()
            assert put_resp.status == 200
            assert put_data["config"]["left"]["deadzone"] == 8.0

            bad_resp = await client.put("/api/config", json={"left": {"deadzone": 999}})
            assert bad_resp.status == 400
            assert (await bad_resp.json())["ok"] is False

            ws = await client.ws_connect("/ws")
            hello = await asyncio.wait_for(ws.receive_json(), timeout=5)
            assert hello["type"] == "hello"
            assert hello["app"] == "DS4 Studio"
            assert "config" in hello and "state" in hello
            message = await asyncio.wait_for(ws.receive_json(), timeout=5)
            assert message["type"] == "state"
            assert "device" in message and "virtual" in message
            assert message["dependencies"]["hidapi"]["ok"] is True
            assert message["capabilities"]["live_feedback"] is True
            await ws.close()

            enable = await client.post("/api/command", json={"name": "enable_virtual", "payload": {}})
            assert (await enable.json())["ok"] is True
            capture = await client.post(
                "/api/command", json={"name": "capture_center", "payload": {"stick": "left"}}
            )
            capture_data = await capture.json()
            assert capture_data["ok"] is True
            assert capture_data["config"]["left"]["center_x"] == pytest.approx(250.0)

            missing = await client.get("/api/backups/nao_existe.json")
            assert missing.status == 404
        finally:
            await client.close()

    asyncio.run(scenario())
