// Changes to the original code: its bugs, and rules that get in the way. Each can be turned off. Addresses are the documented ones; see docs/findings.md.
#pragma once
#include <string_view>
#include <vector>
#include <cstdint>

struct Fix { uint32_t at; std::vector<uint8_t> was, now; };

// "Recruits": a town offers min(its men, leadership - men on all your ships). Once the fleet has more men than leadership, which
// overdue pay and hunger lower, no town offers anyone. Here the call that counts the fleet gives 0, so leadership limits each
// visit and not the whole fleet.
inline const Fix RECRUITS{ 0x3b63e, { 0xe8, 0x7d, 0xef, 0xff, 0xff }, { 0x31, 0xc0, 0x90, 0x90, 0x90 } }; // call 0x3a5c0 -> xor eax, eax

// The page of one kind of goods had its two prices the wrong way round: under "Maximum price was" the lowest one seen, under "Minimum price was"
// the highest. Here each reads the other's price and town. Always on.
inline const Fix PRICES[] = {
	{ 0x40cc4, { 0x8a, 0x81, 0x24, 0xc7, 0x4c, 0x00 }, { 0x8a, 0x81, 0x2d, 0xc7, 0x4c, 0x00 } }, // mov al, [ecx + town of the lowest]
	{ 0x40cd0, { 0x8b, 0xb9, 0x20, 0xc7, 0x4c, 0x00 }, { 0x8b, 0xb9, 0x29, 0xc7, 0x4c, 0x00 } }, // mov edi, [ecx + the lowest]
	{ 0x40d08, { 0x8a, 0x81, 0x2d, 0xc7, 0x4c, 0x00 }, { 0x8a, 0x81, 0x24, 0xc7, 0x4c, 0x00 } }, // mov al, [ecx + town of the highest]
	{ 0x40d14, { 0x8b, 0x81, 0x29, 0xc7, 0x4c, 0x00 }, { 0x8b, 0x81, 0x20, 0xc7, 0x4c, 0x00 } }, // mov eax, [ecx + the highest]
};

// Division by zero in a script stopped the original. No script is known to do it. Here the number stays as it is. Always on.
// mov eax, [esp]; mov edx, eax; mov edi, [esp+4]; sar edx, 31; idiv edi -> mov edi, [esp+4]; mov eax, [esp]; cdq; test edi, edi; jz over; idiv edi
inline const Fix DIVISION{ 0x53209, { 0x8b, 0x04, 0x24, 0x89, 0xc2, 0x8b, 0x7c, 0x24, 0x04, 0xc1, 0xfa, 0x1f, 0xf7, 0xff }, { 0x8b, 0x7c, 0x24, 0x04, 0x8b, 0x04, 0x24, 0x99, 0x85, 0xff, 0x74, 0x02, 0xf7, 0xff } };

// Mistakes in the original's scripts (docs/scripts.md). Always on. `now` is not longer than `was`; the rest becomes blanks.
struct ScriptFix { const char *was, *now; };
inline constexpr ScriptFix SCRIPTS[] = {
	// Tortuga: who had more than the debt to the governor lost all money and stayed in debt; who had less "paid" it and ended below zero.
	{ "if ( M > TortuMoney )", "if ( M < TortuMoney )" },
	{ "TortuMoney = M - TortuMoney", "TortuMoney = TortuMoney - M" },
	// Port Royal: who had exactly the sum lent by the governor paid nothing back.
	{ "if ( HeroMoney > ArchMoneyRet )", "if ( HeroMoney >=ArchMoneyRet )" },
	// Tortuga: when the governor throws the captain out, whether relations get worse depended on those with England (2) instead of France (5).
	{ "SaveRelation = relation ( 2, 6 )\r\n\tif ( SaveRelation >= -30 )\r\n\t\tset_relation ( 5, 6, -30 )", "SaveRelation = relation ( 5, 6 )\r\n\tif ( SaveRelation >= -30 )\r\n\t\tset_relation ( 5, 6, -30 )" },
	// The rescued captain of the 'Hercules' (299) stayed a prisoner. Captains 1 and 6 were changed instead.
	{ "cap_state_set   ( 1 )\r\n\tcap_country_set ( 6 )", "cap_state_set(299,1)\ncap_country_set(299,6)" },
	// Oak Island stayed on the map after the offer was refused. The third number is the kind of mark.
	{ "mark_delete ( x, y );", "mark_delete(x,y,17)" },
	// Yucatan: the governor of Tortuga waits 15 days for the Indian treasure, but it was only there for 8.
	{ "if ( ( date - Date9 ) < 8 )\r\n\ttreasure_present = 1", "if ( ( date-Date9 ) < 15 )\r\n\ttreasure_present = 1" },
	// Cumana: the innkeeper's news cost 75 coins even without that much money. In Maracaibo the talk waits until there is enough.
	{ "Work = get_hero_money ()\r\ntown_start(17)\r\nroom_start(2)\r\n\tdial_add ( \"cm_016\", 0, 178, 1, 1 )\r\n", "Work=get_hero_money()\nif(Work>74)\ntown_start(17)room_start(2)dial_add(\"cm_016\",0,178,1,1)end" },
	// Tavern: a ship's captain was looked up by the number of the ship.
	{ "\r\n\r\n\tstrcpy ( \"pir_cap_name\", get_cap_name ( pir0_ship_ind ) )\r\n\r\npirate:\r\n\r\n\t", "\nstrcpy(\"pir_cap_name\",get_cap_name(get_ship_captain(pir0_ship_ind)))\npirate:" },
	{ "if ( jew_ship_cap == -1 )", "if ( jew_cap_ind == -1 )" },
};
constexpr bool scripts_fit() { for (auto &f : SCRIPTS) if (std::string_view(f.now).size() > std::string_view(f.was).size()) return false; return true; }
static_assert(scripts_fit(), "a corrected script is longer than the original");
