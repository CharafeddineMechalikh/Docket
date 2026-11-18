import com.mechalikh.docket.cost.DecodeBatch;
import com.mechalikh.docket.cost.RooflineAnalyticalCostModel;
import com.mechalikh.docket.domain.GpuProfile;
import com.mechalikh.docket.domain.ModelProfile;
import com.mechalikh.docket.domain.Parallelism;
import java.util.Locale;

/**
 * Prints the per-device and aggregate cost of one decode step over the parallelism axes.
 * Run with: java -cp "target/classes;target/lib/*" scripts/ParallelismProbe.java
 */
public class ParallelismProbe {

	static {
		Locale.setDefault(Locale.ROOT);
	}

	private static ModelProfile model(Parallelism p) {
		return new ModelProfile().setId("probe-124m").setParameterCount(124_000_000).setLayers(24)
				.setHiddenDimension(768).setAttentionHeads(12).setKvHeads(12).setHeadDimension(64)
				.setMaxContextTokens(2048).setPrecision("fp16").setBytesPerParameter(2).setKvBytesPerScalar(2)
				.setParallelism(p);
	}

	private static GpuProfile device() {
		return new GpuProfile().setId("probe-gpu").setMemoryBytes(8L * 1024 * 1024 * 1024)
				.setMemoryBandwidthBytesPerSecond(300e9).addAchievedTeraFlops("fp16", 40)
				.setKernelLaunchOverheadSeconds(0.0005).setIdlePowerWatts(10).setActivePowerWatts(120);
	}

	public static void main(String[] args) {
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		GpuProfile device = device();
		DecodeBatch batch = DecodeBatch.uniform(4, 512);
		System.out.println("tp,pp,devices,device_flops,aggregate_flops,device_bytes,aggregate_bytes,"
				+ "comm_bytes_per_device,step_ms");
		for (int tp : new int[] { 1, 2, 4 })
			for (int pp : new int[] { 1, 2 }) {
				Parallelism p = new Parallelism(tp, pp);
				ModelProfile model = model(p);
				int devices = p.deviceCount();
				double deviceFlops = cost.decodeFlops(model, batch);
				double deviceBytes = cost.decodeBytes(model, batch);
				long elements = (long) model.getHiddenDimension() * batch.sequences();
				double comm = p.allReduceBytes(elements, model.getBytesPerParameter())
						+ p.pipelineHandoffBytes(batch.sequences(), model);
				double stepMs = cost.decodeIteration(model, device, batch).seconds() * 1000.0;
				System.out.printf(Locale.ROOT, "%d,%d,%d,%.6e,%.6e,%.6e,%.6e,%.6e,%.6f%n", tp, pp, devices,
						deviceFlops, deviceFlops * devices, deviceBytes, deviceBytes * devices, comm, stepMs);
			}
	}
}
