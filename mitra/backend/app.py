"""Local HTTP and persistent WebSocket API for MITRA."""

import asyncio
import json
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from mitra.actions.executor import ActionExecutor
from mitra.ai.gemini import GeminiAssistant
from mitra.config import DATABASE_PATH
from mitra.errors import ActionExecutionError, InvalidActionInput, ServiceError
from mitra.memory.database import LocalMemoryDatabase
from mitra.system_monitor import get_system_info


class StrictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ChatRequest(StrictRequest):
    text: str = Field(min_length=1, max_length=4000)
    language: Literal["en-US", "kn-IN"] = "en-US"

    @field_validator("text")
    @classmethod
    def require_nonempty_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Text cannot be blank.")
        return value


class ActionRequest(StrictRequest):
    action: Literal["open_url", "get_system_info"]
    parameters: dict[str, Any] = Field(default_factory=dict)


class MemoryRequest(StrictRequest):
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def require_nonempty_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Memory content cannot be blank.")
        return value


def create_app(
    database_path: str = str(DATABASE_PATH),
    assistant: Any | None = None,
    actions: ActionExecutor | None = None,
) -> FastAPI:
    app = FastAPI(title="MITRA Local API", version="0.1.0")
    app.state.memory = LocalMemoryDatabase(database_path)
    app.state.assistant = assistant or GeminiAssistant()
    app.state.actions = actions or ActionExecutor()

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "assistant_configured": bool(app.state.assistant.configured),
        }

    async def generate_response(request: ChatRequest) -> str:
        try:
            response = await asyncio.to_thread(
                app.state.assistant.generate, request.text, request.language
            )
        except ServiceError as exc:
            app.state.memory.record_command(
                request.text, f"{exc.code}: {exc}", status="error"
            )
            raise
        app.state.memory.record_command(request.text, response, status="success")
        return response

    @app.post("/chat")
    async def chat(request: ChatRequest) -> dict[str, str]:
        try:
            response = await generate_response(request)
        except ServiceError as exc:
            raise HTTPException(
                status_code=exc.status_code,
                detail={"code": exc.code, "message": str(exc)},
            ) from exc
        return {"response": response}

    @app.post("/actions")
    def run_action(request: ActionRequest) -> dict[str, Any]:
        try:
            result = app.state.actions.execute(request.action, request.parameters)
        except InvalidActionInput as exc:
            raise HTTPException(
                status_code=422, detail={"code": "invalid_action", "message": str(exc)}
            ) from exc
        except ActionExecutionError as exc:
            raise HTTPException(
                status_code=502, detail={"code": "action_failed", "message": str(exc)}
            ) from exc
        app.state.memory.record_command(
            request.action, json.dumps(result, ensure_ascii=False), status="success"
        )
        return {"action": request.action, "result": result}

    @app.get("/system")
    def system_info() -> dict[str, Any]:
        return get_system_info()

    @app.get("/memory")
    def list_memories() -> dict[str, Any]:
        return {"items": app.state.memory.list_memories()}

    @app.post("/memory")
    def save_memory(request: MemoryRequest) -> dict[str, Any]:
        return {"item": app.state.memory.add_memory(request.content)}

    @app.delete("/memory/{memory_id}")
    def delete_memory(memory_id: int) -> dict[str, bool]:
        if not app.state.memory.delete_memory(memory_id):
            raise HTTPException(
                status_code=404, detail={"code": "memory_not_found", "message": "Memory not found."}
            )
        return {"deleted": True}

    @app.get("/history")
    def history(limit: int = Query(default=50, ge=1, le=200)) -> dict[str, Any]:
        return {"items": app.state.memory.list_history(limit)}

    @app.websocket("/ws")
    async def websocket_chat(websocket: WebSocket) -> None:
        await websocket.accept()
        while True:
            try:
                raw_message = await websocket.receive_text()
            except WebSocketDisconnect:
                return

            try:
                data = json.loads(raw_message)
                request = ChatRequest.model_validate(data)
            except (json.JSONDecodeError, ValidationError, TypeError):
                await websocket.send_json(
                    {
                        "type": "error",
                        "error": {
                            "code": "invalid_request",
                            "message": "Send a JSON object with non-empty text and an optional supported language.",
                        },
                    }
                )
                continue

            try:
                response = await generate_response(request)
            except ServiceError as exc:
                await websocket.send_json(
                    {
                        "type": "error",
                        "error": {"code": exc.code, "message": str(exc)},
                    }
                )
                continue
            await websocket.send_json({"type": "response", "response": response})

    return app


app = create_app()
