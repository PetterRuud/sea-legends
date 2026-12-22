extends Control
## Start screen: asks for the original game once, then browses its backgrounds.
## Left/Right change picture, P swaps palette. Replaced by the real game later.

@onready var picture: TextureRect = $Picture
@onready var caption: Label = $Caption
@onready var setup: Control = $Setup
@onready var message: Label = $Setup/Message
@onready var dialog: FileDialog = $FileDialog

var _items: Array[Dictionary] = []
var _current := 0
var _palette_shift := 0


func _ready() -> void:
	$Setup/Choose.pressed.connect(dialog.popup_centered)
	dialog.dir_selected.connect(_on_folder_chosen)
	if GameData.folder:
		_start()


func _on_folder_chosen(path: String) -> void:
	message.text = "Checking files..."
	await get_tree().process_frame
	await get_tree().process_frame
	var problems := GameData.choose(path)
	if problems.is_empty():
		_start()
		return
	var shown := "\n".join(problems.slice(0, 6))
	if problems.size() > 6:
		shown += "\n...and %d more" % (problems.size() - 6)
	message.text = "This copy cannot be used:\n" + shown


func _start() -> void:
	setup.hide()
	for archive_name in GameData.archive_names():
		var archive := GameData.archive(archive_name)
		if archive == null:
			continue
		for e in archive.entries:
			if e.name.get_extension() != "bkg":
				continue
			var palettes := archive.children(archive.entries[e.parent]).filter(
				func(s: ResArchive.Entry) -> bool: return s.name.get_extension() == "pal")
			if palettes:
				_items.append({archive = archive, entry = e, palette = palettes[0]})
	show_item(0)


func show_item(index: int) -> void:
	if _items.is_empty():
		return
	_current = posmod(index, _items.size())
	var item := _items[_current]
	var archive: ResArchive = item.archive
	picture.texture = IndexedImage.background(archive.read(item.entry))
	_apply_palette()
	caption.text = "%s / %s   %d of %d" % [archive.path.get_file(), item.entry.name, _current + 1, _items.size()]


func _apply_palette() -> void:
	var item := _items[posmod(_current + _palette_shift, _items.size())]
	var texture := IndexedImage.palette(item.archive.read(item.palette))
	(picture.material as ShaderMaterial).set_shader_parameter("palette", texture)


func _unhandled_key_input(event: InputEvent) -> void:
	if not event.is_pressed() or _items.is_empty():
		return
	match (event as InputEventKey).keycode:
		KEY_RIGHT:
			_palette_shift = 0
			show_item(_current + 1)
		KEY_LEFT:
			_palette_shift = 0
			show_item(_current - 1)
		KEY_P:
			_palette_shift += 1
			_apply_palette()
