class_name Subtitles
extends Control
## What is said in the cartoons, from the player's own files. The original only shows it when there is no digital sound.

const SIZE := 24  # letters, for a picture 480 high
const FOOT := 462.0  # the last line stands here
const PITCH := 27.0

var said := ""
var _cues: Array[Dictionary] = []  # first and last picture, and the lines


func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_preset(PRESET_FULL_RECT)


## `cues`: first and last picture, row and text in code page 437 of each line, see native/films.h.
func prepare(cues: Array) -> void:
	_cues.clear()
	var found := {}
	for cue: Array in cues:
		var line := ""
		for i in (cue[3] as String).length():
			line += NewText._letter((cue[3] as String).unicode_at(i), 1)
		var key := Vector2i(int(cue[0]), int(cue[1]))
		if not found.has(key):
			found[key] = {}
		if not found[key].has(int(cue[2])) and line.strip_edges():  # some are there twice
			found[key][int(cue[2])] = line
	for key: Vector2i in found:
		var rows: Array = found[key].keys()
		rows.sort()
		var lines := PackedStringArray()
		for row: int in rows:
			lines.append(found[key][row])
		if lines:
			_cues.append({"first": key.x, "last": key.y, "text": tidy(lines)})


## The words of one or two speakers, each with their name before what they say: Name: "..."
static func tidy(lines: PackedStringArray) -> String:
	var name := RegEx.create_from_string("^\\s*(\\w+):\\s*\"?")
	var parts: Array[PackedStringArray] = []
	for line in lines:
		var found := name.search(line)
		if found or parts.is_empty():
			parts.append(PackedStringArray([found.get_string(1) if found else ""]))
			line = line.substr(found.get_end() if found else 0)
		parts[-1].append(" ".join(line.replace("\"", " ").split(" ", false)).replace(" !", "!"))
	var out := PackedStringArray()
	for part in parts:
		var text := "\n".join(part.slice(1))
		out.append("%s: \"%s\"" % [part[0], text] if part[0] else text)
	return Spelling.correct("\n".join(out))


func at(picture: int) -> String:
	for cue in _cues:
		if picture >= cue.first and picture <= cue.last:
			return cue.text
	return ""


func say(text: String) -> void:
	if text != said:
		said = text
		queue_redraw()


func _draw() -> void:
	if said == "":
		return
	var scale_now := size.y / 480.0
	var font := Style.font()
	var letters := roundi(SIZE * scale_now)
	var lines := said.split("\n")
	for pass_ in 2:
		for i in lines.size():
			var where := Vector2(0, (FOOT - (lines.size() - 1 - i) * PITCH) * scale_now)
			if pass_ == 0:
				draw_string_outline(font, where, lines[i], HORIZONTAL_ALIGNMENT_CENTER, size.x, letters, roundi(7 * scale_now), Color(0, 0, 0, 0.85))
			else:
				draw_string(font, where, lines[i], HORIZONTAL_ALIGNMENT_CENTER, size.x, letters, Color("fff3d4"))
