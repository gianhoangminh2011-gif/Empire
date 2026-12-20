extends Node
class_name EmpireAPI

signal state_received(data: Dictionary)
signal request_failed(message: String)

@export var base_url: String = "http://127.0.0.1:8000"

var _http: HTTPRequest

func _ready() -> void:
	_http = HTTPRequest.new()
	add_child(_http)
	_http.request_completed.connect(_on_request_completed)

func fetch_state() -> void:
	_http.request(base_url + "/api/state", [], HTTPClient.METHOD_GET)

func step_world(commands: Array = []) -> void:
	var body := JSON.stringify({"commands": commands})
	_http.request(
		base_url + "/api/step",
		["Content-Type: application/json"],
		HTTPClient.METHOD_POST,
		body
	)

func reset_world(seed_value: int = 2027) -> void:
	var body := JSON.stringify({"seed": seed_value})
	_http.request(
		base_url + "/api/reset",
		["Content-Type: application/json"],
		HTTPClient.METHOD_POST,
		body
	)

func _on_request_completed(result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	if result != HTTPRequest.RESULT_SUCCESS or response_code >= 400:
		request_failed.emit("HTTP error: %d" % response_code)
		return
	var parsed = JSON.parse_string(body.get_string_from_utf8())
	if typeof(parsed) == TYPE_DICTIONARY:
		state_received.emit(parsed)
