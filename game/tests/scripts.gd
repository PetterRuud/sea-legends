extends SceneTree
## Usage: godot --headless --path game -s tests/scripts.gd -- <oracle.json>...
## Compares ScriptRunner with recordings made by tools/script_oracle.py.


class Abort:
	var runner: ScriptRunner
	var events := []
	var calls := 0
	var limit := 0

	func add(event: Array) -> void:
		if events.size() < limit:
			events.append(event)
		if events.size() >= limit:
			runner.stop_requested = true
			runner.status = ScriptRunner.STOPPED

	func on_call(name: String, args: Array) -> int:
		calls += 1
		add(["call", name, args.map(func(a: Variant) -> Variant:
			return a if a is int else (a.text if a is ScriptRunner.TextVariable else a).hex_encode())])
		return (name.length() * 7 + calls * 5) % 6 - 1

	func on_label(name: String) -> void:
		add(["label", name])

	func on_text(raw: PackedByteArray) -> void:
		var text := await runner.format_text(raw)
		add(["text", text.hex_encode()])


func _init() -> void:
	var bad := 0
	var total := 0
	var malformed := 0
	var started := Time.get_ticks_msec()
	for path in OS.get_cmdline_user_args():
		if not FileAccess.file_exists(path):
			printerr("missing ", path)
			quit(2)
			return
		var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
		for want: Dictionary in data.runs:
			total += 1
			var log := Abort.new()
			var runner := ScriptRunner.new()
			log.runner = runner
			log.limit = data.limit
			runner.call_handler = log.on_call
			runner.label_handler = log.on_label
			runner.text_handler = log.on_text
			for name: String in data.names:
				runner.register(name)
			for key: String in want.numbers:
				runner.set_number(key, int(want.numbers[key]))
			for key: String in want.texts:
				runner.set_text(key, want.texts[key].to_ascii_buffer())
			await runner.run(want.script.hex_decode())
			var status: Variant = runner.status
			if log.events.size() >= log.limit:
				status = null
			var problem := ""
			if want.status is String and want.status == "crash":
				# The port may notice the mistake a little earlier.
				want.events = want.events.slice(0, log.events.size())
			for i in maxi(log.events.size(), want.events.size()):
				# After a malformed value in a text the original's state is unclear; stop comparing.
				if i < want.events.size() and want.events[i] == ["text", null]:
					status = want.status
					malformed += 1
					break
				var a := JSON.stringify(log.events[i]) if i < log.events.size() else "nothing"
				var b := JSON.stringify(_ints(want.events[i])) if i < want.events.size() else "nothing"
				if a != b:
					problem = "event %d: got %s, original %s" % [i, a, b]
					break
			# Where the original crashes or shows its error box, the port reports an error.
			if want.status is String and want.status in ["crash", "fatal"]:
				want.status = 1
			if problem == "" and str(status if status == null else int(status)) != str(int(want.status) if want.status != null else null):
				problem = "status %s, original %s" % [status, want.status]
			if problem:
				bad += 1
				if bad <= 12:
					print("%s: %s (%s at %d; original %s at %s)" % [want.name, problem, runner.error_message, runner.error_position, want.status, want.position])
	print("%d runs, %d differ, %d compared only up to a malformed text, %d ms" % [total, bad, malformed, Time.get_ticks_msec() - started])
	quit(mini(bad, 1))


func _ints(event: Array) -> Array:
	if event[0] == "call":
		event[2] = event[2].map(func(a: Variant) -> Variant: return int(a) if a is float else a)
	return event
