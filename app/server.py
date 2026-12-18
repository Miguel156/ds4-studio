"""Servidor local do DS4 Studio: arquivos estaticos, REST e WebSocket em 127.0.0.1."""
from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from typing import Any

from aiohttp import WSMsgType, web

from . import __version__, paths
from .config_store import BackupStore, ConfigStore
from .dependencies import DependencyManager
from .service import DeviceService

log = logging.getLogger(__name__)
APP_NAME = "DS4 Studio"
STATIC_DIR = paths.static_dir()
INDEX_FILE = STATIC_DIR / "index.html"


class WebSocketHub:
    def __init__(self) -> None:
        self.clients: set[web.WebSocketResponse] = set()
        self._task: asyncio.Task | None = None

    async def handler(self, request: web.Request) -> web.StreamResponse:
        app = request.app
        service: DeviceService = app[SERVICE_KEY]
        config_store: ConfigStore = app[CONFIG_STORE_KEY]
        ws = web.WebSocketResponse(heartbeat=30, max_msg_size=1_048_576)
        await ws.prepare(request)
        await ws.send_json({
            "type": "hello", "app": APP_NAME, "version": __version__,
            "config": config_store.config, "state": service.get_snapshot(),
        })
        self.clients.add(ws)
        log.info("WebSocket conectado (%d cliente(s))", len(self.clients))
        try:
            async for msg in ws:
                if msg.type == WSMsgType.TEXT:
                    try:
                        data = json.loads(msg.data)
                    except Exception:
                        continue
                    if isinstance(data, dict) and data.get("type") == "ping":
                        # O frontend nao depende de pong; evita escritas concorrentes com o pusher.
                        pass
                elif msg.type == WSMsgType.ERROR:
                    break
        finally:
            self.clients.discard(ws)
            if not ws.closed:
                await ws.close()
            log.info("WebSocket desconectado (%d cliente(s) restantes)", len(self.clients))
        return ws

    async def pusher(self) -> None:
        service: DeviceService = self._service  # type: ignore[attr-defined]
        while True:
            await asyncio.sleep(1.0 / 30.0)
            if not self.clients:
                continue
            try:
                payload = {"type": "state", **service.get_snapshot()}
                text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
            except Exception:
                log.exception("Falha ao gerar snapshot")
                continue
            for ws in list(self.clients):
                if ws.closed:
                    self.clients.discard(ws)
                    continue
                try:
                    await ws.send_str(text)
                except Exception:
                    self.clients.discard(ws)

    def start(self, service: DeviceService) -> None:
        self._service = service
        self._task = asyncio.create_task(self.pusher(), name="ds4-studio-pusher")

    async def stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass
            self._task = None
        for ws in list(self.clients):
            try:
                await ws.close(code=1001, message=b"DS4 Studio encerrando")
            except Exception:
                pass
        self.clients.clear()


SERVICE_KEY = web.AppKey("service", DeviceService)
CONFIG_STORE_KEY = web.AppKey("config_store", ConfigStore)
BACKUP_STORE_KEY = web.AppKey("backup_store", BackupStore)
HUB_KEY = web.AppKey("hub", WebSocketHub)


def _json_error(message: str, status: int = 400) -> web.Response:
    return web.json_response({"ok": False, "error": message}, status=status)


def create_app(data_dir: str | Path | None = None,
               device_factory=None, virtual_factory=None,
               dependency_manager: DependencyManager | None = None) -> web.Application:
    data_path = Path(data_dir) if data_dir is not None else paths.default_data_dir()
    config_store = ConfigStore(data_path)
    backup_store = BackupStore(data_path)
    service = DeviceService(config_store, backup_store,
                            device_factory=device_factory, virtual_factory=virtual_factory,
                            dependencies=dependency_manager)
    hub = WebSocketHub()

    app = web.Application()
    app[CONFIG_STORE_KEY] = config_store
    app[BACKUP_STORE_KEY] = backup_store
    app[SERVICE_KEY] = service
    app[HUB_KEY] = hub

    @web.middleware
    async def error_middleware(request: web.Request, handler):
        try:
            return await handler(request)
        except web.HTTPException:
            raise
        except ValueError as exc:
            return _json_error(str(exc), 400)
        except FileNotFoundError as exc:
            return _json_error(str(exc) or "Arquivo nao encontrado.", 404)
        except Exception as exc:
            log.exception("Erro nao tratado em %s %s", request.method, request.path)
            return _json_error(f"Erro interno: {exc}", 500)

    async def index(request: web.Request) -> web.StreamResponse:
        if not INDEX_FILE.is_file():
            return _json_error("Interface nao encontrada (app/static/index.html).", 500)
        return web.FileResponse(INDEX_FILE, headers={"Cache-Control": "no-store"})

    async def favicon(request: web.Request) -> web.StreamResponse:
        path = STATIC_DIR / ("favicon.ico" if request.path.endswith(".ico") else "assets/favicon.svg")
        if path.is_file():
            return web.FileResponse(path)
        raise web.HTTPNotFound()

    async def health(request: web.Request) -> web.Response:
        snap = service.get_snapshot()
        return web.json_response({
            "ok": True, "status": "ok", "app": APP_NAME, "version": __version__,
            "connected": snap["device"]["connected"], "virtual_enabled": snap["virtual"]["enabled"],
            "packaged": paths.is_frozen(), "dependencies_ok": snap["dependencies_alert"] is None,
        })

    async def get_state(request: web.Request) -> web.Response:
        return web.json_response(service.get_snapshot())

    async def get_config(request: web.Request) -> web.Response:
        return web.json_response({"ok": True, "config": config_store.config})

    async def put_config(request: web.Request) -> web.Response:
        try:
            body = await request.json()
        except Exception as exc:
            return _json_error(f"JSON invalido: {exc}", 400)
        if isinstance(body, dict) and set(body) == {"config"} and isinstance(body["config"], dict):
            body = body["config"]
        try:
            config = config_store.update(body)
        except ValueError as exc:
            return _json_error(str(exc), 400)
        return web.json_response({"ok": True, "config": config})

    async def reset_config(request: web.Request) -> web.Response:
        return web.json_response({"ok": True, "config": config_store.reset()})

    async def command(request: web.Request) -> web.Response:
        try:
            body = await request.json()
        except Exception as exc:
            return _json_error(f"JSON invalido: {exc}", 400)
        if not isinstance(body, dict) or not isinstance(body.get("name"), str):
            return _json_error("Corpo esperado: {\"name\": str, \"payload\": {...}}.", 400)
        name = body["name"]
        payload = body.get("payload") or {}
        if not isinstance(payload, dict):
            return _json_error("payload deve ser um objeto.", 400)
        try:
            future = service.request_command(name, payload)
            result = await asyncio.wait_for(asyncio.wrap_future(future), timeout=180.0)
        except asyncio.TimeoutError:
            return web.json_response({"ok": False, "error": "O controle demorou demais para responder."}, status=200)
        except Exception as exc:
            log.exception("Falha no comando %s", name)
            return web.json_response({"ok": False, "error": str(exc)}, status=200)
        return web.json_response(result)

    async def list_backups(request: web.Request) -> web.Response:
        return web.json_response({"ok": True, "backups": backup_store.list()})

    async def get_backup(request: web.Request) -> web.Response:
        name = request.match_info.get("name", "")
        try:
            payload = backup_store.get(name)
        except FileNotFoundError:
            return _json_error("Backup nao encontrado.", 404)
        except Exception as exc:
            return _json_error(f"Backup invalido: {exc}", 400)
        headers = {"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"}
        return web.json_response(payload, headers=headers)

    app.router.add_get("/", index)
    app.router.add_get("/favicon.ico", favicon)
    app.router.add_get("/favicon.svg", favicon)
    app.router.add_get("/ws", hub.handler)
    app.router.add_get("/api/health", health)
    app.router.add_get("/api/state", get_state)
    app.router.add_get("/api/config", get_config)
    app.router.add_put("/api/config", put_config)
    app.router.add_post("/api/config/reset", reset_config)
    app.router.add_post("/api/command", command)
    app.router.add_get("/api/backups", list_backups)
    app.router.add_get("/api/backups/{name}", get_backup)
    if STATIC_DIR.is_dir():
        app.router.add_static("/static", STATIC_DIR, show_index=False)

    async def on_startup(app: web.Application) -> None:
        service.start()
        hub.start(service)
        log.info("%s %s iniciado em %s", APP_NAME, __version__, data_path)

    async def on_cleanup(app: web.Application) -> None:
        await hub.stop()
        service.stop()

    app.middlewares.append(error_middleware)
    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)
    return app


def main(argv: list[str] | None = None) -> None:
    import argparse
    parser = argparse.ArgumentParser(description="DS4 Studio - servidor local")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--data-dir", default=None)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    app = create_app(args.data_dir or paths.default_data_dir())
    web.run_app(app, host=args.host, port=args.port, print=None, access_log=None)


if __name__ == "__main__":
    main()
