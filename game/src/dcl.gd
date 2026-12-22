class_name Dcl
## PKWARE DCL "implode" decompressor. Ported from tools/res_unpack.py.

const _LIT := [11,124,8,7,28,7,188,13,76,4,10,8,12,10,12,10,8,23,8,9,7,6,7,8,7,6,55,8,23,24,12,11,7,9,11,12,6,7,22,5,7,24,6,11,9,6,7,22,7,11,38,7,9,8,25,11,8,11,9,12,8,12,5,38,5,38,5,11,7,5,6,21,6,10,53,8,7,24,10,27,44,253,253,253,252,252,252,13,12,45,12,45,12,61,12,45,44,173]
const _LEN := [2,35,36,53,38,23]
const _DIST := [2,20,53,230,247,151,248]
const _LEN_BASE := [3,2,4,5,6,7,8,9,10,12,16,24,40,72,136,264]
const _LEN_EXTRA := [0,0,0,0,0,0,0,0,1,2,3,4,5,6,7,8]
const _END := 519
const _TABLE_BITS := 13

static var _lit_table := _build_table(_LIT)
static var _len_table := _build_table(_LEN)
static var _dist_table := _build_table(_DIST)


## Expands a run-length coded list of code lengths into a direct lookup table.
## Each entry is symbol << 4 | code length; 0 marks an unused code.
static func _build_table(rep: Array) -> PackedInt32Array:
	var lengths := PackedInt32Array()
	for b: int in rep:
		for i in (b >> 4) + 1:
			lengths.append(b & 15)
	var table := PackedInt32Array()
	table.resize(1 << _TABLE_BITS)
	var code := 0
	for length in range(1, _TABLE_BITS + 1):
		for symbol in lengths.size():
			if lengths[symbol] != length:
				continue
			# Codes are stored inverted, most significant bit first, in an LSB-first stream.
			var key := 0
			for i in length:
				key |= (((code >> (length - 1 - i)) & 1) ^ 1) << i
			for i in range(key, 1 << _TABLE_BITS, 1 << length):
				table[i] = symbol << 4 | length
			code += 1
		code <<= 1
	return table


## Decompresses src[start, end). Returns an empty array if the stream is damaged
## or does not produce exactly raw_size bytes.
static func explode(src: PackedByteArray, start: int, end: int, raw_size: int) -> PackedByteArray:
	var fail := PackedByteArray()
	if end - start < 3 or end > src.size() or raw_size < 0:
		return fail
	var coded_literals := src[start]
	var dict_bits := src[start + 1]
	if coded_literals > 1 or dict_bits < 4 or dict_bits > 6:
		return fail
	var lit_table := _lit_table
	var len_table := _len_table
	var dist_table := _dist_table
	var out := PackedByteArray()
	out.resize(raw_size)
	var n := 0
	var pos := start + 2
	var acc := 0
	var have := 0
	while true:
		# One token needs at most 31 bits.
		while have < 32:
			if pos < end:
				acc |= src[pos] << have
			elif pos > end + 8:
				return fail
			pos += 1
			have += 8
		if acc & 1 == 0:
			if n >= raw_size:
				return fail
			if coded_literals:
				var e := lit_table[(acc >> 1) & 0x1fff]
				if e == 0:
					return fail
				out[n] = e >> 4
				var used := (e & 15) + 1
				acc >>= used
				have -= used
			else:
				out[n] = (acc >> 1) & 255
				acc >>= 9
				have -= 9
			n += 1
			continue
		var entry := len_table[(acc >> 1) & 0x1fff]
		if entry == 0:
			return fail
		var bits := (entry & 15) + 1
		acc >>= bits
		have -= bits
		var extra: int = _LEN_EXTRA[entry >> 4]
		var length: int = _LEN_BASE[entry >> 4] + (acc & ((1 << extra) - 1))
		acc >>= extra
		have -= extra
		if length == _END:
			break
		entry = dist_table[acc & 0x1fff]
		if entry == 0:
			return fail
		bits = entry & 15
		acc >>= bits
		have -= bits
		var low := 2 if length == 2 else dict_bits
		var dist := ((entry >> 4) << low) + (acc & ((1 << low) - 1)) + 1
		acc >>= low
		have -= low
		if dist > n or n + length > raw_size:
			return fail
		for i in length:
			out[n] = out[n - dist]
			n += 1
	return out if n == raw_size else fail
