// Changes to the original code: its bugs, and rules that get in the way. "Always on" says which cannot be turned off. Addresses are the documented ones; see docs/findings.md.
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

// Other mistakes in the compiled code, see docs/bugs.md. Always on. Those that take more than other bytes are in repairs.h.
inline const Fix BUGS[] = {
	{ 0x2bf97, { 0x0f, 0x84, 0x3c, 0xfe, 0xff, 0xff }, { 0x90, 0x90, 0x90, 0x90, 0x90, 0x90 } }, // shots: a first, rough test took "hits the front" for "misses"; the exact one after it decides
	{ 0x4db58, { 0x74, 0x1b }, { 0x75, 0x0c } }, { 0x4db5e, { 0x74, 0x15 }, { 0x75, 0x06 } }, // prisoners: only "Unknown" is left out, not every name with a U, n or k at its place
	{ 0x40eb6, { 0x8b, 0x55, 0x52 }, { 0x8b, 0x55, 0x4a } }, { 0x40f2c, { 0x8b, 0x45, 0x52 }, { 0x8b, 0x45, 0x4a } }, // "Nearest friendly town": flag and name of that one, for goods,
	{ 0x41572, { 0x8b, 0x55, 0x5e }, { 0x8b, 0x55, 0x6e } }, { 0x415df, { 0x8b, 0x45, 0x5e }, { 0x8b, 0x45, 0x6e } }, // for ships and guns
	{ 0x41b5d, { 0x8b, 0x55, 0xd4 }, { 0x8b, 0x55, 0xe4 } }, { 0x41bcf, { 0x8b, 0x45, 0xd4 }, { 0x8b, 0x45, 0xe4 } }, // and for shipyards
	{ 0x42017, { 0xb8, 0xc4, 0x98, 0x56, 0x00 }, { 0xb8, 0x28, 0x99, 0x56, 0x00 } }, // no town known: "No info available yet."
	{ 0x3f814, { 0x66, 0x89, 0x35, 0xc6, 0xd3, 0x54, 0x00, 0x66, 0x89, 0x35, 0xc4, 0xd3, 0x54, 0x00, 0x66, 0x89, 0x35, 0xc8, 0xd3, 0x54, 0x00 }, // ship's log: a new one has room for 100 lines,
		{ 0x66, 0xc7, 0x05, 0x78, 0xcc, 0x4c, 0x00, 0x64, 0x00, 0x90, 0x90, 0x90, 0x90, 0x90, 0x90, 0x90, 0x90, 0x90, 0x90, 0x90, 0x90 } }, // so say so (three zeros were written twice)
	{ 0x4733f, { 0xba, 0x64, 0, 0, 0 }, { 0xba, 0x63, 0, 0, 0 } }, { 0x47446, { 0xba, 0x64, 0, 0, 0 }, { 0xba, 0x63, 0, 0, 0 } }, // sails: rounded up, not one more
	{ 0x46ed4, { 0x75, 0x35 }, { 0x74, 0x35 } }, { 0x4728d, { 0x75, 0x28 }, { 0x74, 0x28 } }, // repairs that cost nothing need no money
	{ 0x6e68f, { 0x0f, 0xbf }, { 0xeb, 0x62 } }, { 0x6e6aa, { 0x0f, 0xbf }, { 0xeb, 0x47 } }, { 0x6e6e3, { 0x76, 0xaa }, { 0x76, 0xb3 } }, { 0x6e6e9, { 0x74, 0xbf }, { 0x74, 0xc8 } }, // forts: each counted by its own size only
	{ 0x6be21, { 0x83, 0xf8, 0x02 }, { 0x83, 0xf8, 0x03 } }, { 0x6bd4c, { 0x83, 0xfa, 0x02 }, { 0x83, 0xfa, 0x03 } }, // a captured town: all shops, also the third of Tortuga
};
// Other ships' trade: what a shop needs is read from another town's shop. Corrected, a third fewer merchants set out and prices differ
// more, so trading pays better than the game was balanced for. A setting of its own, off by default.
inline const Fix TRADE{ 0x6c059, { 0x0f, 0xbf, 0xcf, 0x69, 0xc9, 0xd0, 0, 0, 0 }, { 0x90, 0x90, 0x90, 0x90, 0x90, 0x90, 0x90, 0x90, 0x90 } };
// Hardest level: the last of the 16 numbers that make fleets larger is missing. They go 0.38, 0.39, 0.40, 0. With the setting for battles.
inline const Fix FLEETS{ 0xcd230, { 0, 0, 0, 0, 0, 0, 0, 0 }, { 0x3d, 0x0a, 0xd7, 0xa3, 0x70, 0x3d, 0xda, 0x3f } }; // 0.41

// Mistakes in the original's scripts (docs/scripts.md). Always on. `now` is not longer than `was`; the rest becomes blanks.
struct ScriptFix { const char *was, *now; };
inline constexpr ScriptFix SCRIPTS[] = {
	// Tortuga: who had more than the debt to the governor lost all money and stayed in debt; who had less "paid" it and ended below zero.
	{ "if ( M > TortuMoney )", "if ( M < TortuMoney )" },
	{ "TortuMoney = M - TortuMoney", "TortuMoney = TortuMoney - M" },
	// Port Royal: who had exactly the sum lent by the governor paid nothing back.
	{ "if ( HeroMoney > ArchMoneyRet )", "if ( HeroMoney >=ArchMoneyRet )" },
	// Tortuga: when the governor throws the captain out, whether relations get worse depended on those with England (2) instead of France (5).
	{ "SaveRelation = relation ( 2, 6 )\r\n\tif ( SaveRelation >= -30 )\r\n\t\tset_relation ( 5, 6, -30 )\r\n\tend\r\ntown_start(5)\r\nroom_start(2)\r\n\t\tdial_delete ( \"_mi_9_2\" )", "SaveRelation=relation(5,6)\nif(SaveRelation>=-30)set_relation(5,6,-30)end\nStoryEnds=3 event_add(5,111,134)\ntown_start(5)room_start(2)dial_delete(\"_mi_9_2\")" },
	// The rescued captain of the 'Hercules' (299) stayed a prisoner. Captains 1 and 6 were changed instead.
	{ "cap_state_set   ( 1 )\r\n\tcap_country_set ( 6 )", "cap_state_set(299,1)\ncap_country_set(299,6)" },
	// Oak Island stayed on the map after the offer was refused. The third number is the kind of mark.
	{ "mark_delete ( x, y );", "mark_delete(x,y,17)" },
	// Yucatan: the governor of Tortuga waits 15 days for the Indian treasure, but it was only there for 8.
	{ "if ( ( date - Date9 ) < 8 )\r\n\ttreasure_present = 1", "if ( ( date-Date9 ) < 15 )\r\n\ttreasure_present = 1" },
	// Cumana: the innkeeper's news cost 75 coins even without that much money. In Maracaibo the talk waits until there is enough.
	{ "Work = get_hero_money ()\r\ntown_start(17)\r\nroom_start(2)\r\n\tdial_add ( \"cm_016\", 0, 178, 1, 1 )\r\n", "Work=get_hero_money()\nif(Work>74)\ntown_start(17)room_start(2)dial_add(\"cm_016\",0,178,1,1)end" },
	// Maracaibo: the battle lowers the relation with Spain. Those of Caracas, Port Royal and Havana put it back afterwards, this one did not.
	{ "set_position ( 16384, -294912, 500 )\r\ncap_state_set ( 61, 2 )\r\nship_state_set ( 61, 0 )\r\ncreate_ship_number ( 61, 0 )\r\nprocess_battle(-1)\r\nfinish_battle()\r\nFortBattle[last_city] = date * 24 + time_day\r\nshipslog_add ( 88 )",
		"set_position(16384,-294912,500)\ncap_state_set(61,2)\nship_state_set(61,0)\ncreate_ship_number(61,0)\nprocess_battle(-1)\nfinish_battle()\nset_relation(3,6,SaveRelation)\nFortBattle[last_city]=date*24+time_day\nshipslog_add(88)" },
	// A captured town keeps its governor and the people of the story away until the next town is left. Whoever took the town in a battle that began
	// on leaving it, as in Caracas, never left it: Port Royal and Bridgetown then stood empty, and the story of the room was lost with the visit.
	{ "ToCity = 0\r\n\tWork = 0\r\n\tSaveTime = time_day\r\n\tSaveDate = date", "ToCity=0\nWork=0\nScenarioNo=0\nSaveTime=time_day\nSaveDate=date" },
	// A deserter can be pardoned once the relation with England is good again. The script that offers it went on running after every battle. After the
	// fight with Captain John its second run ended the game with "Duplicate Group"; later runs would have deleted the story's talks. After the other
	// two pardons it offered them again and again, and who accepted was thrown back to an early chapter.
	{ "if ( relation ( 2, 6 ) > 0 )\r\n\tgroup_cleare_elem ( 1 )", "if(relation(2,6)>0)\nBattleProc=0 group_cleare_elem(1)" },
	{ "event_delete ( 1 )\r\ntimer_delete ( 1 )\r\nHeroShipType = get_ship_type ( HeroShip )", "event_delete(1)\ntimer_delete(1)\nBattleProc=0\nHeroShipType=get_ship_type(HeroShip)" },
	{ "event_delete ( 1 )\r\ntimer_delete ( 1 )\r\nHeroShip = ship_hero_get ()\r\nfleet_free ( 2 )\r\nship_hero_set ( HeroShip, 0 )\r\nset_map_point ( mapx, mapy )\r\nset_dest_point( marti_x",
		"event_delete(1)\ntimer_delete(1)\nBattleProc=0\nHeroShip=ship_hero_get()\nfleet_free(2)\nship_hero_set(HeroShip,0)\nset_map_point(mapx,mapy)\nset_dest_point(marti_x" },
	// The story battle at Caracas, German and French: a comma was missing, so it was always fought in a storm. In English the weather is fair.
	{ "start_battle ( 5, 20, 47060 )", "start_battle(5,20,470,900)" },
	// Two places where the main story ends without a word: Miguel is not caught in the last battle, and the governor of Tortuga throws the captain
	// out. Now the boatswain says so at sea, with the event the original has for coming too late to Havana (epsea). His words: OwnWords in scripts.h.
	{ "if ( get_cap_state ( 73 ) == 5  )\r\ntown_start(20)\r\nroom_start(0)\r\n\t\tpers_add ( \"pers702\", \"\", 1, 1 )\r\n\t\tpers_add ( \"pers700\", \"\", 1, 1 )\r\n\t\tpers_add ( \"pers701\", \"\", 1, 1 )\r\n\t\tpers_add ( \"pers703\", \"\", 1, 1 )\r\n\t\tpers_add ( \"pers704\", \"\", 1, 1 )\r\n\t\tpers_add ( \"pers705\", \"\", 1, 1 )\r\n",
		"Work=get_cap_state(73)\nif(Work!=5)StoryEnds=1+(Work==0)event_add(5,111,134)end\nif(Work==5)\ntown_start(20)room_start(0)\npers_add(\"pers702\",\"\",1,1)\npers_add(\"pers700\",\"\",1,1)\npers_add(\"pers701\",\"\",1,1)\npers_add(\"pers703\",\"\",1,1)\npers_add(\"pers704\",\"\",1,1)\npers_add(\"pers705\",\"\",1,1)\n" },
	// Tavern: a ship's captain was looked up by the number of the ship.
	{ "\r\n\r\n\tstrcpy ( \"pir_cap_name\", get_cap_name ( pir0_ship_ind ) )\r\n\r\npirate:\r\n\r\n\t", "\nstrcpy(\"pir_cap_name\",get_cap_name(get_ship_captain(pir0_ship_ind)))\npirate:" },
	{ "if ( jew_ship_cap == -1 )", "if ( jew_cap_ind == -1 )" },
};
constexpr bool scripts_fit() { for (auto &f : SCRIPTS) if (std::string_view(f.now).size() > std::string_view(f.was).size()) return false; return true; }
static_assert(scripts_fit(), "a corrected script is longer than the original");
