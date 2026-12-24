// Ghidra headless pre-script: BSS block, $gp and function entry points (args: file with one hex address per line).
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.lang.Register;
import java.math.BigInteger;
import java.nio.file.*;

public class SolPre extends GhidraScript {
	@Override
	public void run() throws Exception {
		long end = currentProgram.getMaxAddress().getOffset() + 1;
		currentProgram.getMemory().createUninitializedBlock("bss", toAddr(end), 0x80200000L - end, false).setWrite(true);
		currentProgram.getMemory().createUninitializedBlock("scratch", toAddr(0x1F800000L), 0x3000, false).setWrite(true);
		currentProgram.getMemory().getBlock(toAddr(0x80010000L)).setWrite(true);
		Register gp = currentProgram.getRegister("gp");
		currentProgram.getProgramContext().setValue(gp, toAddr(0x80010000L), toAddr(end - 1), BigInteger.valueOf(0x800C67FCL));
		for (String line : Files.readAllLines(Paths.get(getScriptArgs()[0]))) {
			if (line.isBlank()) continue;
			Address a = toAddr(Long.parseLong(line.trim(), 16));
			disassemble(a);
			createFunction(a, null);
		}
	}
}
