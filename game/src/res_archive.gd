class_name ResArchive
extends RefCounted
## Read-only access to an original .RES or .ANR archive. Layout: docs/findings.md.

const RECORD_SIZE := 28
const METHOD_DCL := 5


class Entry:
	var index: int
	var name: String
	var packed: bool
	## Meaning unknown; kept as stored.
	var kind: int
	## Number of entries below this one, at any depth.
	var descendants: int
	var offset: int
	var size: int
	## Index of the containing entry; -1 for the archive root.
	var parent := -1


var path: String
## Entry 0 is the archive itself. Children follow their parent directly.
var entries: Array[Entry] = []
var _file: FileAccess


## Returns null, after logging why, if the file is not a valid archive.
static func open(archive_path: String) -> ResArchive:
	var archive := ResArchive.new()
	archive.path = archive_path
	archive._file = FileAccess.open(archive_path, FileAccess.READ)
	if archive._file == null:
		push_error("Cannot open %s: %s" % [archive_path, error_string(FileAccess.get_open_error())])
		return null
	var problem := archive._read_directory()
	if problem:
		push_error("%s: %s" % [archive_path, problem])
		return null
	return archive


func _read_directory() -> String:
	var length := _file.get_length()
	if length < 2 + RECORD_SIZE:
		return "too short"
	var count := _file.get_16()
	if count == 0 or 2 + count * RECORD_SIZE > length:
		return "bad entry count"
	var d := _file.get_buffer(count * RECORD_SIZE)
	var open_parents: Array[int] = []
	for i in count:
		var o := i * RECORD_SIZE
		var e := Entry.new()
		e.index = i
		e.name = d.slice(o, o + 13).get_string_from_ascii()
		e.packed = d[o + 13] != 0
		e.kind = d.decode_u16(o + 14)
		e.descendants = d.decode_u16(o + 16)
		e.offset = d.decode_u32(o + 18)
		e.size = d.decode_u32(o + 22)
		if e.offset + e.size > length or i + e.descendants >= count:
			return "entry %d is out of range" % i
		while open_parents and open_parents[-1] + entries[open_parents[-1]].descendants < i:
			open_parents.pop_back()
		if open_parents:
			e.parent = open_parents[-1]
		if e.descendants:
			open_parents.append(i)
		entries.append(e)
	return ""


func find(entry_name: String) -> Entry:
	for e in entries:
		if e.index > 0 and e.name.nocasecmp_to(entry_name) == 0:
			return e
	return null


func children(parent: Entry) -> Array[Entry]:
	var result: Array[Entry] = []
	var i := parent.index + 1
	while i <= parent.index + parent.descendants:
		result.append(entries[i])
		i += entries[i].descendants + 1
	return result


func has_data(e: Entry) -> bool:
	return e.index > 0 and e.offset > 0 and e.size > 0


## The entry's bytes, decompressed. Empty, after logging why, on failure.
func read(e: Entry) -> PackedByteArray:
	if not has_data(e):
		return PackedByteArray()
	_file.seek(e.offset)
	var raw := _file.get_buffer(e.size)
	if not e.packed:
		return raw
	if raw.size() < 10:
		push_error("%s: %s: packed entry is too short" % [path, e.name])
		return PackedByteArray()
	var method := raw.decode_u16(0)
	if method != METHOD_DCL:
		push_error("%s: %s: unsupported packing method %d" % [path, e.name, method])
		return PackedByteArray()
	var raw_size := raw.decode_u32(2)
	var out := Dcl.explode(raw, 10, 10 + raw.decode_u32(6), raw_size)
	if out.is_empty() and raw_size > 0:
		push_error("%s: %s: damaged data" % [path, e.name])
	return out
