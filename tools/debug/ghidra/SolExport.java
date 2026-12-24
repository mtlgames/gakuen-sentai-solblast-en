// Ghidra headless post-script: decompile every function to one .c file each (args: output folder).
import ghidra.app.decompiler.*;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;

public class SolExport extends GhidraScript {
	@Override
	public void run() throws Exception {
		Path out = Paths.get(getScriptArgs()[0]);
		Files.createDirectories(out);
		List<Function> fs = new ArrayList<>();
		for (Function f : currentProgram.getFunctionManager().getFunctions(true)) fs.add(f);
		ConcurrentLinkedQueue<Function> queue = new ConcurrentLinkedQueue<>(fs);
		ExecutorService pool = Executors.newFixedThreadPool(6);
		List<Future<Integer>> jobs = new ArrayList<>();
		for (int i = 0; i < 6; i++) jobs.add(pool.submit(() -> {
			DecompInterface d = new DecompInterface();
			DecompileOptions o = new DecompileOptions();
			o.setMaxInstructions(400000);
			o.setMaxPayloadMBytes(200);
			d.setOptions(o);
			d.openProgram(currentProgram);
			int bad = 0;
			for (Function f; (f = queue.poll()) != null;) {
				DecompileResults r = d.decompileFunction(f, 180, monitor);
				String c = r.getDecompiledFunction() == null ? null : r.getDecompiledFunction().getC();
				if (c == null) { bad++; c = "// FAILED " + r.getErrorMessage(); }
				Files.writeString(out.resolve(f.getEntryPoint().toString() + ".c"), c);
			}
			d.dispose();
			return bad;
		}));
		int bad = 0;
		for (Future<Integer> j : jobs) bad += j.get();
		pool.shutdown();
		println("EXPORTED " + fs.size() + " functions, failed " + bad);
	}
}
