// Applies the Watcom register calling convention and known names, then exports all pseudocode.
// Arguments: <script_builtins.csv> <library.csv> <output dir>
//@category SeaLegends
import java.io.*;
import java.nio.file.*;
import java.util.*;
import ghidra.app.decompiler.*;
import ghidra.app.script.GhidraScript;
import ghidra.program.database.SpecExtension;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.SourceType;

public class WatcomSetup extends GhidraScript {
	// Watcom passes EAX, EDX, EBX, ECX, then the stack, and preserves registers it was not given.
	private static final String WATCALL = """
		<prototype name="__watcall" extrapop="unknown" stackshift="4">
		  <input>
		    <pentry minsize="1" maxsize="4"><register name="EAX"/></pentry>
		    <pentry minsize="1" maxsize="4"><register name="EDX"/></pentry>
		    <pentry minsize="1" maxsize="4"><register name="EBX"/></pentry>
		    <pentry minsize="1" maxsize="4"><register name="ECX"/></pentry>
		    <pentry minsize="1" maxsize="500" align="4"><addr offset="4" space="stack"/></pentry>
		  </input>
		  <output>
		    <pentry minsize="4" maxsize="10" metatype="float" extension="float"><register name="ST0"/></pentry>
		    <pentry minsize="1" maxsize="4"><register name="EAX"/></pentry>
		    <pentry minsize="5" maxsize="8"><addr space="join" piece1="EDX" piece2="EAX"/></pentry>
		  </output>
		  <unaffected>
		    <register name="ESP"/><register name="EBP"/><register name="ESI"/><register name="EDI"/>
		    <register name="EBX"/><register name="ECX"/><register name="EDX"/>
		  </unaffected>
		</prototype>
		""";

	@Override
	public void run() throws Exception {
		String[] args = getScriptArgs();
		new SpecExtension(currentProgram).addReplaceCompilerSpecExtension(WATCALL, monitor);

		int named = 0, created = 0;
		Set<Address> seen = new HashSet<>();
		List<String> rows = Files.readAllLines(Path.of(args[0]));
		for (String row : rows.subList(1, rows.size())) {
			String[] f = row.split(",");
			Address a = toAddr(f[0]);
			Function fn = getFunctionAt(a);
			if (fn == null) {
				disassemble(a);
				fn = createFunction(a, null);
				if (fn == null) {
					println("NOFUNC " + row);
					continue;
				}
				created++;
			}
			if (seen.add(a)) {
				fn.setName("script_" + f[1], SourceType.USER_DEFINED);
				named++;
			}
			else {
				fn.setComment("Also registered as " + f[1]);
			}
		}
		rows = Files.readAllLines(Path.of(args[1]));
		for (String row : rows.subList(1, rows.size())) {
			String[] f = row.split(",");
			Address a = toAddr(f[0]);
			Function fn = getFunctionAt(a);
			if (fn == null) {
				disassemble(a);
				fn = createFunction(a, null);
				if (fn == null) {
					println("NOFUNC " + row);
					continue;
				}
				created++;
			}
			fn.setName(f[1], SourceType.USER_DEFINED);
			named++;
		}
		getFunctionAt(toAddr("0x52d20")).setName("register_script_builtin", SourceType.USER_DEFINED);
		analyzeChanges(currentProgram);

		int total = 0;
		for (Function fn : currentProgram.getFunctionManager().getFunctions(true)) {
			if (!fn.isThunk()) {
				fn.setCallingConvention("__watcall");
			}
			total++;
		}
		println("RESULT functions " + total + " named " + named + " created " + created);

		DecompInterface di = new DecompInterface();
		di.toggleCCode(true);
		di.openProgram(currentProgram);
		int ok = 0, bad = 0;
		try (PrintWriter out = new PrintWriter(new File(args[2], "sl.c"), "UTF-8")) {
			for (Function fn : currentProgram.getFunctionManager().getFunctions(true)) {
				DecompileResults r = di.decompileFunction(fn, 60, monitor);
				out.println("// ==== " + fn.getEntryPoint() + " " + fn.getName());
				if (r.decompileCompleted()) {
					out.println(r.getDecompiledFunction().getC());
					ok++;
				}
				else {
					out.println("// failed: " + r.getErrorMessage());
					bad++;
				}
			}
		}
		println("RESULT decompiled " + ok + " failed " + bad);
	}
}
