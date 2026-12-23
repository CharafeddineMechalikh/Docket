import com.mechalikh.docket.cost.DecodeBatch;
import com.mechalikh.docket.cost.RooflineAnalyticalCostModel;
import com.mechalikh.docket.domain.GpuProfile;
import com.mechalikh.docket.domain.ModelProfile;
import com.mechalikh.docket.domain.Parallelism;
import com.mechalikh.docket.memory.GpuMemoryManager;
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
		System.out.println("tp,pp,devices,step_ms,request_flops,request_bytes,comm_bytes_per_device,"
				+ "weights_bytes_per_device,kv_bytes_per_token_per_device,"
				+ "pool_bytes_per_device,blocks_per_device,capacity_tokens_per_device,aggregate_capacity_tokens");
		for (int tp : new int[] { 1, 2, 4 })
			for (int pp : new int[] { 1, 2 }) {
				Parallelism p = new Parallelism(tp, pp);
				ModelProfile model = model(p);
				p.validate(model);
				int devices = p.deviceCount();
				// Stages execute sequentially for one request, so these are the request's
				// cumulative figures along one device's throughput path, not one stage's share.
				double requestFlops = cost.decodeFlops(model, batch);
				double requestBytes = cost.decodeBytes(model, batch);
				long elements = (long) model.getHiddenDimension() * batch.sequences();
				double comm = p.allReduceBytes(elements, model.getBytesPerParameter())
						+ p.pipelineHandoffBytes(batch.sequences(), model);
				double stepMs = cost.decodeIteration(model, device, batch).seconds() * 1000.0;
				GpuMemoryManager memory = GpuMemoryManager.of(device, model);
				int tokensPerBlock = 16;
				long blocks = (long) Math.floor(memory.kvPoolBytes()
						/ (GpuMemoryManager.kvBytesPerToken(model) * tokensPerBlock));
				System.out.printf(Locale.ROOT,
						"%d,%d,%d,%.6f,%.6e,%.6e,%.6e,%.0f,%.0f,%.0f,%d,%d,%d%n",
						tp, pp, devices, stepMs, requestFlops, requestBytes, comm,
						memory.getWeightsBytes(), GpuMemoryManager.kvBytesPerToken(model),
						memory.kvPoolBytes(), blocks, blocks * tokensPerBlock,
						blocks * tokensPerBlock * devices);
			}
	}
}
