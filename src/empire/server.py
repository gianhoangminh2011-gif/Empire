"""Zero-dependency JSON API server bridging WorldEngine to Web or Godot 4 clients."""

import json
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from empire.agents.governor import Directive, DirectiveTier, OrderedDirective
from empire.world.engine import (
    AddDirectiveCommand,
    Command,
    SpawnCommand,
    WorldState,
    step,
)


def state_to_dict(state: WorldState) -> dict[str, Any]:
    return {
        "tick": state.tick,
        "day": state.season.current_day(state.tick),
        "era": state.era,
        "seed": state.seed,
        "resources": asdict(state.resources),
        "max_population": state.roster.max_population,
        "alive_count": state.roster.alive_count,
        "bots": [
            {
                "bot_id": b.bot_id,
                "role": b.role,
                "alive": b.alive,
                "current_task_id": b.current_task_id,
                "completed_tasks": b.completed_tasks,
                "survival_ticks": b.survival_ticks,
                "stats": {
                    "max_hp": b.stats.max_hp,
                    "attack": b.stats.attack,
                    "speed": b.stats.speed,
                    "carry_capacity": b.stats.carry_capacity,
                },
            }
            for b in state.roster.all_bots()
        ],
        "completed_directives": sorted(state.completed_directives),
        "active_directives": [
            {
                "directive_id": d.directive.directive_id,
                "kind": d.directive.kind,
                "target_key": d.directive.target_key,
                "target_amount": d.directive.target_amount,
                "tier": d.tier.name,
                "order": d.order,
            }
            for d in state.directives
        ],
    }


def parse_command(payload: dict[str, Any]) -> Command:
    cmd_type = payload.get("type")
    if cmd_type == "spawn":
        return SpawnCommand(
            bot_id=str(payload["bot_id"]),
            role=str(payload["role"]),
        )
    if cmd_type == "add_directive":
        tier_name = str(payload.get("tier", "HIGH")).upper()
        tier = DirectiveTier[tier_name]
        return AddDirectiveCommand(
            OrderedDirective(
                directive=Directive(
                    directive_id=str(payload["directive_id"]),
                    governor_id=str(payload.get("governor_id", "gov1")),
                    kind=payload.get("kind", "stockpile_resource"),
                    target_key=str(payload["target_key"]),
                    target_amount=int(payload["target_amount"]),
                    priority=int(payload.get("priority", 3)),
                ),
                tier=tier,
                order=int(payload.get("order", 1)),
            )
        )
    raise ValueError(f"Loại lệnh không hợp lệ: {cmd_type}")


class EmpireSession:
    """In-memory immutable session holding the latest WorldState snapshot."""

    def __init__(self, seed: int = 2027) -> None:
        self.state = WorldState.new_game(seed=seed)

    def reset(self, seed: int = 2027) -> dict[str, Any]:
        self.state = WorldState.new_game(seed=seed)
        return {"state": state_to_dict(self.state), "events": []}

    def advance(self, raw_commands: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        cmds = tuple(parse_command(c) for c in (raw_commands or []))
        next_state, events = step(self.state, cmds)
        self.state = next_state
        return {
            "state": state_to_dict(self.state),
            "events": [asdict(ev) for ev in events],
        }


def make_handler(session: EmpireSession) -> type[BaseHTTPRequestHandler]:
    class EmpireRequestHandler(BaseHTTPRequestHandler):
        def _send_json(self, status: int, body: dict[str, Any]) -> None:
            raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(raw)

        def do_OPTIONS(self) -> None:  # noqa: N802
            self.send_response(HTTPStatus.NO_CONTENT)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/api/state":
                self._send_json(HTTPStatus.OK, {"state": state_to_dict(session.state)})
                return
            self._send_json(
                HTTPStatus.OK,
                {
                    "service": "empire-bots-api",
                    "endpoints": ["GET /api/state", "POST /api/step", "POST /api/reset"],
                },
            )

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            try:
                payload = json.loads(raw_body) if raw_body.strip() else {}
                if self.path == "/api/reset":
                    result = session.reset(seed=int(payload.get("seed", 2027)))
                    self._send_json(HTTPStatus.OK, result)
                    return
                if self.path == "/api/step":
                    result = session.advance(payload.get("commands", []))
                    self._send_json(HTTPStatus.OK, result)
                    return
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint không tồn tại."})
            except (ValueError, KeyError, json.JSONDecodeError) as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

        def log_message(self, format: str, *args: object) -> None:
            return

    return EmpireRequestHandler


def main() -> None:
    session = EmpireSession(seed=2027)
    server = ThreadingHTTPServer(("127.0.0.1", 8000), make_handler(session))
    print("Empire Bots JSON API đang chạy tại http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐã dừng server.")


if __name__ == "__main__":
    main()
