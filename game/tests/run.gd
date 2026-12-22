extends SceneTree
## Usage: godot --headless --path game -s tests/run.gd -- <game folder> <expected.tsv>
## Compares every archive entry with tools/leaf_hashes.py output.

var failures := 0


func check(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
		printerr("FAIL ", what)


func sha(bytes: PackedByteArray) -> String:
	var h := HashingContext.new()
	h.start(HashingContext.HASH_SHA256)
	if bytes:
		h.update(bytes)
	return h.finish().hex_encode()


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		printerr("need: <game folder> <expected.tsv>")
		quit(2)
		return
	var data_script := load("res://src/game_data.gd")
	var folder: String = data_script.locate(args[0])
	var t := Time.get_ticks_msec()
	check(folder != "", "locate game folder")
	check(data_script.check(folder, true).is_empty(), "original accepted")
	print("verify folder: %d ms" % (Time.get_ticks_msec() - t))
	check(data_script.check(args[0].path_join("nowhere"), false).size() == 61, "missing files reported")
	check(Dcl.explode(PackedByteArray([1, 6, 0, 0, 0]), 0, 5, 10).is_empty(), "damaged stream rejected")
	check(SpriteImage.decode(PackedByteArray([0, 4, 4, 0, 0, 0, 2, 0, 2, 0, 0x43, 1])) == null, "cut-off image rejected")

	var expected := {}
	for line in FileAccess.get_file_as_string(args[1]).split("\n", false):
		var f := line.split("\t")
		expected[f[0] + ":" + f[1]] = f
	var seen := 0
	var images := 0
	var image_time := 0
	var slowest := 0
	var slowest_name := ""
	var total := 0
	for file_name in DirAccess.get_files_at(folder):
		if not file_name.get_extension().to_upper() in ["RES", "ANR"]:
			continue
		var archive := ResArchive.open(folder.path_join(file_name))
		check(archive != null, "open " + file_name)
		if archive == null:
			continue
		for e in archive.entries:
			if not archive.has_data(e):
				continue
			seen += 1
			var key := "%s:%d" % [file_name.to_upper(), e.index]
			if not expected.has(key):
				check(false, "unexpected entry " + key)
				continue
			t = Time.get_ticks_usec()
			var bytes := archive.read(e)
			t = Time.get_ticks_usec() - t
			total += t
			if t > slowest:
				slowest = t
				slowest_name = "%s/%s (%d bytes)" % [file_name, e.name, bytes.size()]
			check(sha(bytes) == expected[key][3], "%s %s content" % [key, e.name])
			var want: PackedStringArray = expected[key]
			check(SpriteImage.is_sprite(bytes) == (want.size() > 4), "%s %s is image" % [key, e.name])
			if want.size() > 4:
				images += 1
				t = Time.get_ticks_usec()
				var sprite := SpriteImage.decode(bytes)
				image_time += Time.get_ticks_usec() - t
				var got := [] if sprite == null else [sprite.width, sprite.height, sprite.anchor.x, sprite.anchor.y, sha(sprite.pixels)]
				check(got.map(str) == Array(want.slice(4)), "%s %s image" % [key, e.name])
	check(seen == expected.size(), "entry count %d, expected %d" % [seen, expected.size()])
	print("entries %d, read %d ms, slowest %.1f ms %s" % [seen, total / 1000, slowest / 1000.0, slowest_name])
	print("images %d, decoded in %d ms" % [images, image_time / 1000])
	print("PASS" if failures == 0 else "FAILURES: %d" % failures)
	quit(mini(failures, 1))
