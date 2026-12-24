extends Control
## Start screen: asks for the original game once, then offers to play it in one of the languages on the CD.
## With `-- --browse` it shows the backgrounds instead: Left/Right change picture, P swaps palette.

@onready var picture: TextureRect = $Picture
@onready var caption: Label = $Caption
@onready var setup: HangingSigns = $Setup
@onready var harbour: TextureRect = $Harbour
@onready var message: Label = %Message
@onready var play: Button = %Play
@onready var language: OptionButton = %Language
@onready var dialog: FileDialog = $FileDialog
@onready var licences: AcceptDialog = $Licences

const SIGNS := Rect2(1231, 88, 434, 0)  # on the picture

var _items: Array[Dictionary] = []
var _current := 0
var _palette_shift := 0
var _autosave := ""  # what "Continue" loads; the quick save when empty
var _updater := Updater.new()
var _corner := HBoxContainer.new()  # the version, and a sign when there is a newer one


func _ready() -> void:
	theme = Style.theme()
	setup.add_title(31)
	_show_version()
	resized.connect(_place)
	_place.call_deferred()
	get_window().content_scale_aspect = Window.CONTENT_SCALE_ASPECT_EXPAND
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	%Choose.pressed.connect(dialog.popup_centered)
	%Another.pressed.connect(dialog.popup_centered)
	%Quit.pressed.connect(get_tree().quit)
	dialog.dir_selected.connect(_on_folder_chosen)
	play.pressed.connect(_play)
	%Resume.pressed.connect(func() -> void:
		Game.load_at_start = _autosave.is_empty()
		Game.autosave_at_start = _autosave
		_play())
	%Settings.pressed.connect(_show_settings)
	SettingsPanel.apply()
	SettingsPanel.fit_window()
	%ShowLicences.pressed.connect(licences.popup_centered)
	($Licences/Text as TextEdit).text = "Godot Engine\n\n%s\n\nSound chip emulation (ymfm)\n\n%s\n\nPicture filters\n\n%s\n%s\nRepainted pictures (Real-ESRGAN)\n\n%s\n\nLettering (Josefin Slab)\n\n%s\n\nLettering of the book (Quintessential)\n\n%s\n\nNew ships\n\n%s\n\nThe book of the introduction\n\n%s\n\nIts script (Felipa)\n\n%s" % [
		Engine.get_license_text(), FileAccess.get_file_as_string("res://data/ymfm_license.txt"),
		_notice("res://shaders/painted.gdshader"), _notice("res://shaders/outlines.gdshader"),
		FileAccess.get_file_as_string("res://data/repaint_license.txt"),
		FileAccess.get_file_as_string("res://data/josefin_slab_license.txt"), FileAccess.get_file_as_string("res://data/quintessential_license.txt"),
		FileAccess.get_file_as_string("res://data/ships/license.txt"), FileAccess.get_file_as_string("res://data/book/license.txt"),
		FileAccess.get_file_as_string("res://data/book/felipa_license.txt")]
	for text in ["English", "Deutsch", "Français"]:  # the numbers the original uses
		language.add_item(text)
	language.select(GameData.setting("language", 0))
	language.item_selected.connect(func(index: int) -> void: GameData.save_setting("language", index))
	if GameData.folder:
		_ready_to_play()
	else:
		%Choose.grab_focus()
	add_child(_updater)
	_updater.found.connect(_tell_of_update)
	if GameData.setting("look_for_updates", true):
		_updater.check(GameData.setting("skipped_update", ""))
	get_tree().create_timer(5).timeout.connect(Updater.clean_up)  # by then the program before an update has ended


func _show_version() -> void:
	var version := Label.new()
	version.text = "Version " + Updater.current_version()
	version.add_theme_font_size_override("font_size", 13)
	version.add_theme_color_override("font_color", Color.WHITE)
	version.add_theme_color_override("font_outline_color", Color(Style.INK, 0.85))
	version.add_theme_constant_override("outline_size", 5)
	_corner.add_child(version)
	_corner.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_corner.add_theme_constant_override("separation", 10)
	add_child(_corner)
	_corner.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT, Control.PRESET_MODE_MINSIZE, 10)
	_corner.grow_vertical = Control.GROW_DIRECTION_BEGIN


func _tell_of_update(release: Dictionary) -> void:
	var sign_ := Button.new()
	sign_.text = "%s is out" % release.version
	sign_.add_theme_font_size_override("font_size", 13)
	sign_.add_theme_stylebox_override("normal", SignBox.new(Style.LIT))
	_corner.add_child(sign_)
	sign_.pressed.connect(func() -> void:
		var page := UpdatePage.new(_updater, release)
		setup.hide()
		_corner.hide()
		add_child(page)
		page.closed.connect(func(skipped: bool) -> void:
			page.queue_free()
			setup.show()
			_corner.show()
			if skipped:
				GameData.save_setting("skipped_update", release.version)
				sign_.queue_free()
				play.grab_focus()
			else:
				sign_.grab_focus()))
	if Updater.argument("--update-test"):
		sign_.pressed.emit()
		_updater.install(release)


## The comment at the top of a shader, which holds its licence.
static func _notice(path: String) -> String:
	var text := ""
	for line in (load(path) as Shader).code.split("\n").slice(1):
		if not line.begins_with("//"):
			break
		text += line.trim_prefix("//").strip_edges() + "\n"
	return text


## Shows the play button, or the picture browser.
func _ready_to_play() -> void:
	if GameData.setting("new_graphics", false):
		NewIcons.prepare()  # so that they are there when the game starts
		NewPapers.prepare()
	if "--browse" in OS.get_cmdline_user_args():
		_browse()
		return
	# The other languages are only on the CD.
	language.visible = not GameData.cd.is_empty()
	if not language.visible:
		GameData.save_setting("language", 0)
	%Ahoy.hide()
	play.show()
	_offer_to_continue()
	play.grab_focus()
	%Choose.hide()
	%Another.show()


## With the newest of the quick save and the automatic ones, as far as the settings allow them.
func _offer_to_continue() -> void:
	var quick: bool = GameData.setting("save_anywhere", false) and FileAccess.file_exists(Game.QUICK_SAVE)
	var saves := Autosave.all() if Autosave.is_on() else ([] as Array[Dictionary])
	_autosave = ""
	if saves and not (quick and FileAccess.get_modified_time(Game.QUICK_SAVE) > saves[0].made):
		_autosave = saves[0].path
	%Resume.visible = quick or not _autosave.is_empty()
	%Resume.text = "Continue autosave" if _autosave else "Continue quick save"


## The harbour fills the window, and the signs hang from its beam.
func _place() -> void:
	var picture_size := harbour.texture.get_size()
	var scale_ := maxf(size.x / picture_size.x, size.y / picture_size.y)
	harbour.size = picture_size * scale_
	# When the window is narrower, more of the left side goes than of the right, where the signs are.
	harbour.position.x = clampf(size.x / 2 - harbour.size.x * 0.62, size.x - harbour.size.x, 0)
	setup.position = harbour.position + SIGNS.position * scale_
	setup.size = Vector2(SIGNS.size.x * scale_, 0)


func _show_settings() -> void:
	var panel := SettingsPanel.new()
	add_child(panel)
	panel.closed.connect(func() -> void:
		panel.queue_free()
		%Settings.grab_focus()
		if GameData.folder:
			_ready_to_play())


func _play() -> void:
	get_tree().change_scene_to_file("res://src/game.tscn")


func _on_folder_chosen(path: String) -> void:
	%Ahoy.show()
	message.text = "Checking the files..."
	await get_tree().process_frame
	await get_tree().process_frame
	var problems := GameData.choose(path)
	if problems.is_empty():
		_ready_to_play()
		return
	var shown := "\n".join(problems.slice(0, 6))
	if problems.size() > 6:
		shown += "\n...and %d more" % (problems.size() - 6)
	message.text = "This copy cannot be used:\n" + shown


func _browse() -> void:
	setup.hide()
	_corner.hide()
	harbour.hide()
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
