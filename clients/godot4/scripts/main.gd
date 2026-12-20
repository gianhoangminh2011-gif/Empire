extends Node2D

@onready var api: EmpireAPI = $EmpireAPI
@onready var world: Node2D = $World
@onready var status_label: Label = $CanvasLayer/TopBar/StatusLabel
@onready var step_btn: Button = $CanvasLayer/TopBar/StepButton
@onready var spawn_btn: Button = $CanvasLayer/TopBar/SpawnButton
@onready var reset_btn: Button = $CanvasLayer/TopBar/ResetButton

var _bot_seq: int = 1

func _ready() -> void:
	_build_showcase_sprites()
	api.state_received.connect(_on_state_received)
	api.request_failed.connect(_on_request_failed)
	step_btn.pressed.connect(func(): api.step_world([]))
	spawn_btn.pressed.connect(func():
		var bid := "g%d" % _bot_seq
		_bot_seq += 1
		api.step_world([{"type": "spawn", "bot_id": bid, "role": "gatherer"}])
	)
	reset_btn.pressed.connect(func():
		_bot_seq = 1
		api.reset_world(2027)
	)
	api.fetch_state()

func _build_showcase_sprites() -> void:
	# Shared hand-painted 2.5D isometric assets from clients/godot4/assets/
	var castle := Sprite2D.new()
	castle.texture = load("res://assets/castle_blue.png")
	castle.position = Vector2(360, 390)
	castle.scale = Vector2(1.0, 1.0)
	world.add_child(castle)

	var tribe := Sprite2D.new()
	tribe.texture = load("res://assets/tribe_camp.png")
	tribe.position = Vector2(640, 270)
	tribe.scale = Vector2(0.78, 0.78)
	world.add_child(tribe)

	var citadel := Sprite2D.new()
	citadel.texture = load("res://assets/citadel_red.png")
	citadel.position = Vector2(920, 390)
	citadel.scale = Vector2(1.0, 1.0)
	world.add_child(citadel)

func _on_state_received(data: Dictionary) -> void:
	if not data.has("state"):
		return
	var s: Dictionary = data["state"]
	var r: Dictionary = s.get("resources", {})
	status_label.text = "Ngày %s | %s | Dân %s/%s | 🌾 %s 🪵 %s 🪨 %s ⛓ %s 💰 %s" % [
		str(s.get("day", s.get("tick", 0))),
		str(s.get("era", "ancient")),
		str(s.get("alive_count", 0)),
		str(s.get("max_population", 0)),
		str(r.get("food", 0)),
		str(r.get("wood", 0)),
		str(r.get("stone", 0)),
		str(r.get("iron", 0)),
		str(r.get("gold", 0)),
	]

func _on_request_failed(message: String) -> void:
	status_label.text = "Chưa nối empire.server (%s) — chạy: PYTHONPATH=src python3 -m empire.server" % message
