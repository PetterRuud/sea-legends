class_name Spelling
## Corrects mistakes in the German and French words of the original's films. Each rule: what is wrong, and what is right.

const RULES := {
	# German
	"nehmem": "nehmen", "duvon": "du von", "Gray ihn unr": "Gray ihr unr", "geschwächt,ist": "geschwächt, ist", "Tage.Vergib": "Tage. Vergib", "Zeit,aber": "Zeit, aber",
	"Los,verschwinden": "Los, verschwinden", "vereint,wird": "vereint, wird", "gegenüber Miguel!": "gegenüber, Miguel!",
	# French
	"beau joir": "beau jour", "d'orielle": "d'oreille", "s'ect fair": "s'est fait", "les mere agit": "les mers agit", "- Soit vigilant": "- Sois vigilant", "l ui-m": "lui-m", "lui-mém": "lui-mêm",
	"Allons nous-en": "Allons-nous-en", "Chef,j'ai": "Chef, j'ai", "Donne-la moi": "Donne-la-moi", "rencontrons Miguel": "rencontrons, Miguel",
}


static func correct(text: String) -> String:
	for wrong: String in RULES:
		var right: String = RULES[wrong]
		text = text.replace(wrong, right)
		if wrong.count(" ") == 1 and right.count(" ") == 1:
			text = text.replace(wrong.replace(" ", "\n"), right.replace(" ", "\n"))  # at the end of a line
	return text


## The same for a line whose letters have a number each, as when they appear: a changed part shares the numbers of what it replaces.
static func correct_line(text: String, numbers: Array) -> Array:
	for wrong: String in RULES:
		var at := text.find(wrong)
		if at < 0:
			continue
		var right: String = RULES[wrong]
		var had := numbers.slice(at, at + wrong.length())
		var gets := []
		for i in right.length():
			gets.append(had[i * had.size() / right.length()])
		text = text.left(at) + right + text.substr(at + wrong.length())
		numbers = numbers.slice(0, at) + gets + numbers.slice(at + had.size())
	return [text, numbers]
