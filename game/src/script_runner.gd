class_name ScriptRunner
extends RefCounted
## Interpreter for the original game scripts. Behaviour follows the original code at
## 0x52000-0x54c10, including its quirks; see docs/scripts.md.
##
## Builtins may be coroutines, so run() and evaluate() must be awaited.

enum { OK = 0, FAILED = 1, STOPPED = 2 }
enum Kind { NUMBER, TEXT, FUNCTION }

const MAX_ARGS := 6
const MAX_NAME := 30
const _END_OF_TEXT := 0x1a
const _EXPRESSION_MARK := 0xfe

# Operators, numbered as in the original. Higher priority binds tighter.
const _MUL := 1
const _DIV := 2
const _ADD := 3
const _SUB := 4
const _LT := 5
const _LE := 6
const _EQ := 7
const _NE := 8
const _GE := 9
const _GT := 10
const _AND := 11
const _OR := 12
const _OPEN := 13
const _CLOSE := 14
const _PRIORITY := [0, 7, 7, 6, 6, 5, 5, 5, 5, 5, 5, 4, 3, 1, 2]


## A text variable. Passed to builtins by reference, so strcpy can change it.
class TextVariable:
	var text: PackedByteArray


## Called as handler(name: String, args: Array) for every builtin; returns an int.
## Arguments are int, PackedByteArray (quoted text) or TextVariable.
var call_handler: Callable
## Called with the label name when execution passes a label.
var label_handler: Callable
## Called with the raw bytes of a text statement; see format_text().
var text_handler: Callable
## Set by the game to abandon the running script after the current builtin.
var stop_requested := false

var status := OK
## Where in the source the last problem was, and what it was.
var error_position := 0
var error_message := ""

var _functions := {}
var _variables := {}
var _source := PackedByteArray()
var _position := 0
var _jumped := false
## Where the last expression ended.
var _end := 0


func register(function_name: String) -> void:
	_functions[function_name.to_upper()] = function_name


func set_number(variable: String, value: int) -> void:
	_variables[variable.to_upper().left(MAX_NAME)] = _wrap(value)


func set_text(variable: String, value: PackedByteArray) -> void:
	var key := variable.to_upper().left(MAX_NAME)
	if not _variables.get(key) is TextVariable:
		_variables[key] = TextVariable.new()
	_variables[key].text = value


## Unknown variables read as 0.
func get_number(variable: String) -> int:
	var value: Variant = _variables.get(variable.to_upper(), 0)
	return value if value is int else 0


func get_text(variable: String) -> PackedByteArray:
	var value: Variant = _variables.get(variable.to_upper())
	return value.text if value is TextVariable else PackedByteArray()


## Runs a script to its end. Returns the status. Scripts may be nested.
func run(source: PackedByteArray) -> int:
	var outer_source := _source
	var outer_position := _position
	_source = source
	_position = 0
	status = OK
	error_message = ""
	while status == OK:
		if _at(_position) == 0 or _at(_position) == _END_OF_TEXT:
			break
		_jumped = false
		_position = _skip_blank(_position)
		await _statement()
		if status == OK:
			_position = _skip_blank(_position)
	_source = outer_source
	_position = outer_position
	return status


func _statement() -> void:
	var start := _position
	if _is_keyword("GOTO"):
		_jump_first(_label_after_keyword())
	elif _is_keyword("UPTO"):
		jump_back(_label_after_keyword())
	elif _is_keyword("DOWNTO"):
		jump_ahead(_label_after_keyword())
	elif _is_keyword("END"):
		_position = _skip_word(_position)
	elif _is_keyword("IF"):
		var condition: Variant = await _expression(_skip_blank(_skip_word(_position)))
		if status != OK or _jumped:
			return
		_position = _end
		if condition is int and condition == 0:
			_skip_to_matching_end()
	else:
		var word_end := _skip_word(start)
		if word_end == start:
			await _text_statement()
			return
		var word := _word(start)
		_position = _skip_blank(word_end)
		match _at(_position):
			0x28: # (
				await _expression(start)
				if status == OK and not _jumped:
					_position = _end
			0x3a: # :
				_position += 1
				if label_handler.is_valid():
					await label_handler.call(word)
			0x3d: # =
				await _assign(word)
			0x5b: # [
				var index: Variant = await _expression(_position + 1)
				if status != OK or _at(_end) != 0x5d:
					_fail(_end, "Expected ]")
					return
				if _jumped:
					return
				_position = _skip_blank(_end + 1)
				if _at(_position) != 0x3d:
					_fail(_position, "Expected =")
					return
				await _assign(word + str(index))
			_:
				_fail(_position, "Unexpected character after '%s'" % word)


func _assign(variable: String) -> void:
	var value: Variant = await _expression(_position + 1)
	if status == OK and not value is int:
		_fail(_position, "Only numbers can be assigned")
	var key := variable.to_upper()
	if _functions.has(key) or _variables.get(key) is TextVariable:
		_fail(_position, "'%s' is not a number variable" % variable)
	if status != OK:
		return
	set_number(variable, value)
	if not _jumped:
		_position = _end


func _text_statement() -> void:
	if _at(_position) != 0x22:
		_fail(_position, "Expected a statement")
		return
	var start := _position + 1
	var end := _closing_quote(start)
	if _at(end) != 0x22:
		_fail(end, "Unfinished text")
		return
	_position = end + 1
	if text_handler.is_valid():
		await text_handler.call(_source.slice(start, end))


## Skips a false IF block. Unlike everywhere else, ';' is not a comment here.
func _skip_to_matching_end() -> void:
	var depth := 1
	while true:
		var c := _at(_position)
		if c == 0 or c == _END_OF_TEXT:
			_fail(_position, "IF without END")
			return
		if c == 0x2f and _at(_position + 1) == 0x2f:
			_position = _line_end(_position + 2)
		elif c == 0x22:
			_position = _closing_quote(_position + 1)
		elif _is_keyword("IF"):
			depth += 1
		elif _is_keyword("END"):
			depth -= 1
			if depth == 0:
				_position = _skip_word(_position)
				return
		if _is_word(_at(_position)):
			_position = _skip_word(_position)
		else:
			_position += 1


# --- Labels ---------------------------------------------------------------

func _label_after_keyword() -> PackedByteArray:
	_position = _skip_blank(_skip_word(_position))
	return _source.slice(_position, _skip_word(_position))


## GOTO: the first such label in the script.
func _jump_first(label: PackedByteArray) -> void:
	_jump_to(_find_label(label, 0), label)


## DOWNTO: the next such label from here. Also used by dialogue choices.
func jump_ahead(label: PackedByteArray) -> void:
	_jump_to(_find_label(label, _position), label)


## UPTO: the closest such label before here.
func jump_back(label: PackedByteArray) -> void:
	var best := -1
	var found := _find_label(label, 0)
	while found >= 0 and found < _position:
		best = found
		found = _find_label(label, found + label.size())
	_jump_to(best, label)


func _jump_to(target: int, label: PackedByteArray) -> void:
	if label.is_empty():
		return
	if target < 0:
		_fail(_position, "No label '%s'" % label.get_string_from_ascii())
		return
	_position = target
	_jumped = true


## A label is a name followed by ':'. One at the very start of a script is never found.
func _find_label(label: PackedByteArray, from: int) -> int:
	if label.is_empty():
		return -1
	var wanted := label.get_string_from_ascii().to_upper().to_ascii_buffer()
	var p := from
	while _at(p) != 0 and _at(p) != _END_OF_TEXT:
		if _at(p) == 0x2f and _at(p + 1) == 0x2f:
			p = _line_end(p + 2) + 1
		elif _at(p) == 0x22:
			p = _closing_quote(p + 1) + 1
		elif _matches(p, wanted):
			var after := p + wanted.size()
			if p > 0 and not _is_word(_at(p - 1)) and _at(_skip_blank(after)) == 0x3a:
				return p
			p = maxi(_skip_word(_skip_blank(after)), p + 1)
		else:
			p += 1
	return -1


# --- Expressions ----------------------------------------------------------

## Evaluates an expression at a position in the source and sets _end. All operators
## work on 32-bit numbers and always evaluate both sides; && and || are bitwise.
func _expression(from: int) -> Variant:
	var operators: Array[int] = [0]
	var values: Array = []
	var p := from
	var have_value := false
	var negative := false
	while true:
		p = _skip_blank(p)
		var c := _at(p)
		if not have_value:
			if c == 0x28: # (
				operators.append(_OPEN)
				p += 1
				continue
			if c == 0x2d: # -
				if negative:
					return _fail(p, "Double minus")
				negative = true
				p += 1
				continue
			var value: Variant = await _operand(p)
			if status != OK:
				return 0
			p = _end
			if negative:
				if not value is int:
					return _fail(p, "Minus before something that is not a number")
				value = _wrap(-value)
			values.append(value)
			negative = false
			have_value = true
			continue

		var operator := 0
		var length := 1
		var next := _at(p + 1)
		match c:
			0x28: # (
				var result: Variant = await _call(values.pop_back(), p)
				if status != OK:
					return 0
				values.append(result)
				p = _end
				continue
			0x29: operator = _CLOSE
			0x2a: operator = _MUL
			0x2f: operator = _DIV
			0x2b: operator = _ADD
			0x2d: operator = _SUB
			0x26: # & or &&
				operator = _AND
				length = 2 if next == 0x26 else 1
			0x7c: # | or ||
				operator = _OR
				length = 2 if next == 0x7c else 1
			0x3c: # < or <=
				operator = _LE if next == 0x3d else _LT
				length = 2 if next == 0x3d else 1
			0x3e: # > or >=
				operator = _GE if next == 0x3d else _GT
				length = 2 if next == 0x3d else 1
			0x3d, 0x21: # == or !=
				if next != 0x3d:
					return _fail(p, "Expected ==" if c == 0x3d else "Expected !=")
				operator = _EQ if c == 0x3d else _NE
				length = 2
			_:
				if not _reduce(operators, values, _CLOSE, p):
					return 0
				if operators.pop_back() != 0:
					return _fail(p, "Missing )")
				_end = p
				return values.pop_back()

		p += length
		have_value = false
		if not _reduce(operators, values, operator, p):
			return 0
		if operator != _CLOSE:
			operators.append(operator)
		elif operators.pop_back() == 0:
			# This ) belongs to whoever asked for the expression.
			_end = p - 1
			return values.pop_back()
		else:
			have_value = true
	return 0


## Applies waiting operators that bind at least as tightly as the new one.
func _reduce(operators: Array[int], values: Array, operator: int, p: int) -> bool:
	while _PRIORITY[operators[-1]] >= _PRIORITY[operator]:
		var right: Variant = values.pop_back()
		var left: Variant = values.pop_back()
		if not (left is int and right is int):
			_fail(p, "Arithmetic on something that is not a number")
			return false
		var result := 0
		match operators.pop_back():
			_MUL: result = _wrap(left * right)
			_DIV:
				if right == 0:
					_fail(p, "Division by zero")
					return false
				result = _wrap(left / right)
			_ADD: result = _wrap(left + right)
			_SUB: result = _wrap(left - right)
			_LT: result = int(left < right)
			_LE: result = int(left <= right)
			_EQ: result = int(left == right)
			_NE: result = int(left != right)
			_GE: result = int(left >= right)
			_GT: result = int(left > right)
			_AND: result = left & right
			_OR: result = left | right
		values.append(result)
	return true


## A number, a variable, name[index] (the variable "name" + index) or a function name.
func _operand(p: int) -> Variant:
	if _is_digit(_at(p)):
		var number := 0
		while _is_digit(_at(p)):
			number = _wrap(number * 10 + _at(p) - 0x30)
			p += 1
		_end = p
		return number
	var end := _skip_word(p)
	if end == p:
		return _fail(p, "Expected a value")
	var variable := _word(p)
	p = _skip_blank(end)
	if _at(p) == 0x5b: # [
		var index: Variant = await _expression(p + 1)
		if status != OK or _at(_end) != 0x5d or not index is int:
			_fail(p, "Bad index")
			error_position = p
			return 0
		p = _skip_blank(_end + 1)
		variable += str(index)
	_end = p
	var key := variable.to_upper()
	if _functions.has(key):
		return StringName(_functions[key])
	return _variables.get(key, 0)


func _call(function: Variant, p: int) -> Variant:
	if not function is StringName:
		return _fail(p, "Call to something that is not a function")
	var args := []
	p = _skip_blank(p + 1)
	while args.size() < MAX_ARGS and _at(p) not in [0x29, 0, _END_OF_TEXT]:
		p = _skip_blank(p)
		if _at(p) == 0x22:
			var close := _closing_quote(p + 1)
			if _at(close) != 0x22:
				return _fail(close, "Unfinished text")
			args.append(_source.slice(p + 1, close))
			p = _skip_blank(close + 1)
		else:
			args.append(await _expression(p))
			if status != OK:
				return 0
			p = _end
		if _at(p) == 0x2c:
			p += 1
		elif _at(p) != 0x29:
			return _fail(p, "Expected , or )")
	var result: Variant = await call_handler.call(String(function), args)
	_end = p + 1
	if stop_requested:
		status = STOPPED
		return 0
	return _wrap(result) if result is int else 0


# --- Text -----------------------------------------------------------------

## Prepares a text for display: joins lines, collapses blanks and fills in values
## marked with character 0xFE. Returns nothing if a value is malformed; the script goes on.
func format_text(raw: PackedByteArray) -> PackedByteArray:
	var outer_source := _source
	var outer_status := status
	_source = raw
	var out := PackedByteArray()
	var p := _skip_blank(0)
	while true:
		var c := _at(p)
		if c == 0 or c == _END_OF_TEXT or c == 0x22:
			break
		if _is_blank(c):
			out.append(0x20)
			p = _skip_blank(p)
		elif c != _EXPRESSION_MARK:
			out.append(c)
			p += 1
		else:
			p += 1
			var value: Variant = _variables.get(_word(p).to_upper())
			if value is TextVariable:
				out.append_array(value.text)
				p = _skip_word(p)
			else:
				value = await _expression(p)
				if status != OK:
					if status == FAILED:
						status = outer_status
					out.clear()
					break
				out.append_array(str(value).to_ascii_buffer())
				p = _end
				if _at(p) == _EXPRESSION_MARK:
					p += 1
				elif _is_blank(_at(p - 1)):
					p -= 1
	if out.size() > 0 and out[-1] == 0x20:
		out.resize(out.size() - 1)
	_source = outer_source
	return out


# --- Reading the source ---------------------------------------------------

func _fail(p: int, message: String) -> int:
	if status == OK:
		status = FAILED
		error_position = p
		error_message = message
	return 0


static func _wrap(value: int) -> int:
	return ((value + 0x80000000) & 0xffffffff) - 0x80000000


func _at(p: int) -> int:
	return _source[p] if p < _source.size() else 0


static func _is_digit(c: int) -> bool:
	return c >= 0x30 and c <= 0x39


static func _is_word(c: int) -> bool:
	return (c >= 0x30 and c <= 0x39) or (c >= 0x41 and c <= 0x5a) or c == 0x5f or (c >= 0x61 and c <= 0x7a)


static func _is_blank(c: int) -> bool:
	return c == 0x20 or c == 9 or c == 10 or c == 13


func _skip_word(p: int) -> int:
	while _is_word(_at(p)):
		p += 1
	return p


func _word(p: int) -> String:
	return _source.slice(p, _skip_word(p)).get_string_from_ascii()


## Skips blanks and comments. Both // and ; start a comment.
func _skip_blank(p: int) -> int:
	while true:
		while _is_blank(_at(p)):
			p += 1
		if _at(p) == 0x3b:
			p = _line_end(p + 1)
		elif _at(p) == 0x2f and _at(p + 1) == 0x2f:
			p = _line_end(p + 2)
		else:
			break
	return p


## The CR of the next CR LF, or the end of the script.
func _line_end(p: int) -> int:
	while true:
		var c := _at(p)
		if c == 0 or c == _END_OF_TEXT or (c == 13 and _at(p + 1) == 10):
			break
		p += 1
	return p


func _closing_quote(p: int) -> int:
	while _at(p) not in [0, _END_OF_TEXT, 0x22]:
		p += 1
	return p


func _matches(p: int, upper: PackedByteArray) -> bool:
	for i in upper.size():
		var c := _at(p + i)
		if c >= 0x61 and c <= 0x7a:
			c -= 0x20
		if c != upper[i]:
			return false
	return true


func _is_keyword(keyword: String) -> bool:
	return _matches(_position, keyword.to_ascii_buffer()) and not _is_word(_at(_position + keyword.length()))
