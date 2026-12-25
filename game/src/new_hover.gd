class_name NewHover
extends Node
## Shows that the pointer is over text that can be clicked, with "New graphics": its letters get lighter, as the original does it with an answer. The library says which part of the picture
## a click there would hit (native/hover.h); how the text in it looks then is decided here. The texts (new_text.gd) and the words of the buttons (new_pages.gd) ask for it when they are drawn.

signal changed  # how much a text is lit: they are to be drawn again

enum Kind { NONE, BUTTON, ROW, HEADING, ANSWER }  # as in native/hover.h

const FADE := 0.08  # seconds
const LETTERS := Color8(255, 216, 138)  # lighter than the dark ones of the menus, and not white, which is what is chosen
const BEHIND := Color(0.16, 0.08, 0.03, 0.85)  # the shadow they need then

static var _lit: Array[Dictionary] = []  # part, kind, words, by: 0 to 1; the one under the pointer is the last

var _over := false  # whether there is one under it
var _text: NewText


## How much the pointer is over a text at this place, 0 to 1.
static func at(part: Rect2) -> float:
	var most := 0.0
	for one in _lit:
		if one.by > most and one.part.has_point(part.get_center()):
			most = one.by
	return most


func _exit_tree() -> void:
	_lit.clear()


## Takes what picture_target() of the library returned with the newest picture. The text may be null.
func show_target(target: PackedVector2Array, text: NewText) -> void:
	_text = text
	var kind := int(target[0].x) if target else Kind.NONE
	var part := Rect2(target[0].y, target[1].x, target[1].y, target[2].x) if target else Rect2()
	_over = kind != Kind.NONE
	var kept: Array[Dictionary] = []
	var now := {"part": part, "kind": kind, "by": 0.0}
	for one in _lit:
		if one.kind == kind and one.part == part:
			now = one
		elif one.words == _words(one.part):  # else there is something else now
			kept.append(one)
	if _over:
		now.words = _words(part)
		kept.append(now)
	_lit = kept


func _process(delta: float) -> void:
	var other := false
	var last := _lit.size() - 1 if _over else _lit.size()
	for i in range(_lit.size() - 1, -1, -1):
		var by := move_toward(_lit[i].by, float(i == last), delta / FADE)
		other = other or by != _lit[i].by
		_lit[i].by = by
		if by == 0 and i != last:
			_lit.remove_at(i)
	if other:
		changed.emit()


## What is written there now.
func _words(part: Rect2) -> String:
	return _text.words(part) if _text else ""
