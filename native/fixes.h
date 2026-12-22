// Changes to the original code: its bugs, and rules that get in the way. Each can be turned off. Addresses are the documented ones; see docs/findings.md.
#pragma once
#include <vector>
#include <cstdint>

struct Fix { uint32_t at; std::vector<uint8_t> was, now; };

// "Recruits": a town offers min(its men, leadership - men on all your ships). Once the fleet has more men than leadership, which
// overdue pay and hunger lower, no town offers anyone. Here the call that counts the fleet gives 0, so leadership limits each
// visit and not the whole fleet.
inline const Fix RECRUITS{ 0x3b63e, { 0xe8, 0x7d, 0xef, 0xff, 0xff }, { 0x31, 0xc0, 0x90, 0x90, 0x90 } }; // call 0x3a5c0 -> xor eax, eax

// Division by zero in a script stopped the original. No script is known to do it. Here the number stays as it is. Always on.
// mov eax, [esp]; mov edx, eax; mov edi, [esp+4]; sar edx, 31; idiv edi -> mov edi, [esp+4]; mov eax, [esp]; cdq; test edi, edi; jz over; idiv edi
inline const Fix DIVISION{ 0x53209, { 0x8b, 0x04, 0x24, 0x89, 0xc2, 0x8b, 0x7c, 0x24, 0x04, 0xc1, 0xfa, 0x1f, 0xf7, 0xff }, { 0x8b, 0x7c, 0x24, 0x04, 0x8b, 0x04, 0x24, 0x99, 0x85, 0xff, 0x74, 0x02, 0xf7, 0xff } };
