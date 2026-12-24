from __future__ import annotations

import asyncio

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse


class DashboardServer:
    def __init__(self, settings, screen_pipeline, runtime, voice_pipeline=None):
        self.settings, self.screen, self.runtime, self.voice = (
            settings,
            screen_pipeline,
            runtime,
            voice_pipeline,
        )
        self.clients: set[WebSocket] = set()
        self.app = FastAPI(title="NEXUS AI", version="1.0.0")
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
            allow_methods=["*"],
            allow_headers=["*"],
        )
        self._routes()

    def _routes(self):
        @self.app.get("/")
        async def root():
            return HTMLResponse(
                """<!doctype html><html><head><title>NEXUS AI</title><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{font:15px system-ui;background:#0b1020;color:#e5e7eb;margin:0;padding:32px}main{max-width:900px;margin:auto}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px}.card{background:#151d32;border:1px solid #283550;border-radius:12px;padding:18px}.num{font-size:28px;color:#5eead4}input{width:70%;padding:12px;border-radius:8px;border:0}button{padding:12px;border:0;border-radius:8px;background:#14b8a6;color:#001b19;font-weight:bold;cursor:pointer}.stop{background:#ef4444;color:white}pre{white-space:pre-wrap;background:#151d32;padding:16px;border-radius:10px}small{color:#94a3b8}</style></head><body><main><h1>NEXUS AI</h1><p>Concurrent voice-and-vision desktop agent · local dashboard</p><div class='grid' id='metrics'></div><h2>Send instruction</h2><input id='cmd' placeholder='e.g. Open a new browser tab'><button onclick='send()'>Send</button> <button class='stop' onclick='stopAgent()'>Emergency stop</button><h2>Activity</h2><pre id='log'>Connecting…</pre><small>Actions are dry-run by default. Enable NEXUS_EXECUTE_ACTIONS only after reviewing the safety notes.</small></main><script>const log=document.querySelector('#log');let ws;function connect(){ws=new WebSocket(`ws://${location.host}/ws`);ws.onmessage=e=>{const d=JSON.parse(e.data);if(d.type==='metrics'){document.querySelector('#metrics').innerHTML=Object.entries(d.data).map(([k,v])=>`<div class="card"><small>${k}</small><div class="num">${typeof v==='number'?Number(v).toFixed(1):v}</div></div>`).join('')}else{log.textContent=JSON.stringify(d,null,2)+'\\n'+log.textContent}};ws.onclose=()=>setTimeout(connect,1500)}connect();async function send(){const text=document.querySelector('#cmd').value;await fetch('/api/instruction',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text})});document.querySelector('#cmd').value=''}async function stopAgent(){await fetch('/api/stop',{method:'POST'})}</script></body></html>"""
            )

        @self.app.get("/api/health")
        async def health():
            return {
                "status": "ok",
                "gemini_configured": bool(self.settings.gemini_api_key),
                "execution_enabled": self.settings.execute_actions,
            }

        @self.app.post("/api/instruction")
        async def instruction(payload: dict):
            text = str(payload.get("text", ""))[:2000]
            await self.runtime.submit_instruction(text)
            return {"accepted": bool(text)}

        @self.app.post("/api/stop")
        async def stop():
            self.runtime.executor.emergency_stop()
            await self.runtime.emit({"type": "safety", "message": "Emergency stop activated"})
            return {"stopped": True}

        @self.app.post("/api/resume")
        async def resume():
            self.runtime.executor.reset_stop()
            return {"stopped": False}

        @self.app.websocket("/ws")
        async def websocket(ws: WebSocket):
            await ws.accept()
            self.clients.add(ws)
            try:
                while True:
                    event_task = asyncio.create_task(self.runtime.events.get())
                    try:
                        event = await asyncio.wait_for(event_task, timeout=1.0)
                        await ws.send_json(event)
                    except TimeoutError:
                        event_task.cancel()
                        metrics = {
                            "capture_fps": self.screen.metrics.fps,
                            "frames_captured": self.screen.metrics.captured,
                            "frames_published": self.screen.metrics.published,
                            "replaced_frames": self.screen.buffer.replaced,
                            **self.runtime.metrics,
                        }
                        if self.voice:
                            metrics.update({f"voice_{k}": v for k, v in self.voice.metrics.items()})
                        await ws.send_json({"type": "metrics", "data": metrics})
            except (WebSocketDisconnect, RuntimeError):
                self.clients.discard(ws)
