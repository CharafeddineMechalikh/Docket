/**
 *     Docket: a discrete-event simulator for generative AI inference serving.
 *
 *     This file is part of Docket.
 *
 *     Docket is free software: you can redistribute it and/or modify
 *     it under the terms of the GNU General Public License as published by
 *     the Free Software Foundation, either version 3 of the License, or
 *     (at your option) any later version.
 *
 *     Docket is distributed in the hope that it will be useful,
 *     but WITHOUT ANY WARRANTY; without even the implied warranty of
 *     MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 *     GNU General Public License for more details.
 *
 *     You should have received a copy of the GNU General Public License
 *     along with Docket. If not, see <http://www.gnu.org/licenses/>.
 **/
package com.mechalikh.docket.unit;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

import com.mechalikh.docket.cost.CostEstimate;
import com.mechalikh.docket.cost.DecodeBatch;
import com.mechalikh.docket.domain.Parallelism;
import com.mechalikh.docket.cost.RooflineAnalyticalCostModel;
import com.mechalikh.docket.domain.GpuProfile;
import com.mechalikh.docket.domain.ModelProfile;
import com.mechalikh.docket.domain.Provenance;

/**
 * The roofline arithmetic and the evidence every estimate must carry.
 * <p>
 * The expected counts below are computed by hand from a one-layer model with integer dimensions,
 * so they pin the formula rather than echo the code.
 *
 * @author Charafeddine Mechalikh
 */
class CostModelTest {

	/** One layer, eight hidden scalars in a single head, a thousand parameters, two bytes each. */
	private static ModelProfile tiny() {
		return new ModelProfile().setId("tiny").setParameterCount(1000).setLayers(1).setHiddenDimension(8)
				.setAttentionHeads(1).setKvHeads(1).setHeadDimension(8).setMaxContextTokens(1024).setPrecision("fp16")
				.setBytesPerParameter(2).setKvBytesPerScalar(2);
	}

	private static GpuProfile device() {
		return new GpuProfile().setId("d").setMemoryBytes(1e9).setMemoryBandwidthBytesPerSecond(1000)
				.addAchievedTeraFlops("fp16", 1000).setIdlePowerWatts(10).setActivePowerWatts(20);
	}

	@Test
	void prefillArithmeticMatchesTheHandCount() {
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		ModelProfile model = tiny();
		// projections = 2 * 1000 * 2 = 4000; attention = 4*1*8*(2*0 + 2*3/2) = 32*3 = 96.
		assertEquals(4096.0, cost.prefillFlops(model, 2, 0), 1e-9);
		// weights 2000 + cache 32*(0+2) + activation 0 = 2064.
		assertEquals(2064.0, cost.prefillBytes(model, 2, 0), 1e-9);
	}

	@Test
	void groupedQueryAttentionUsesQueryWidthForFlopsAndKvWidthForBytes() {
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		// Four query heads of two scalars, one key-value head: query width 8, cache width 2.
		ModelProfile gqa = new ModelProfile().setId("gqa").setParameterCount(1000).setLayers(1)
				.setHiddenDimension(8).setAttentionHeads(4).setKvHeads(1).setHeadDimension(2)
				.setMaxContextTokens(1024).setPrecision("fp16").setBytesPerParameter(2).setKvBytesPerScalar(2);
		assertEquals(8, gqa.queryDimension());
		assertEquals(2, gqa.kvDimension());
		// projections 2*1000*2 = 4000; attention 4*1*8*(2*3/2) = 96.
		assertEquals(4096.0, cost.prefillFlops(gqa, 2, 0), 1e-9);
		DecodeBatch batch = DecodeBatch.uniform(2, 4);
		// projections 4000; attention 4*1*8*8 = 256.
		assertEquals(4256.0, cost.decodeFlops(gqa, batch), 1e-9);
		// weights 2000; KV bytes per token 2*1*1*2*2 = 8, so read 8*8 = 64 and write 8*2 = 16.
		assertEquals(2080.0, cost.decodeBytes(gqa, batch), 1e-9);
	}

	@Test
	void cacheReadFractionScalesOnlyTheCacheReadTerm() {
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		ModelProfile gqa = new ModelProfile().setId("gqa").setParameterCount(1000).setLayers(1)
				.setHiddenDimension(8).setAttentionHeads(4).setKvHeads(1).setHeadDimension(2)
				.setMaxContextTokens(1024).setPrecision("fp16").setBytesPerParameter(2).setKvBytesPerScalar(2);
		DecodeBatch batch = DecodeBatch.uniform(2, 4);
		// Full read 2080; at one quarter the 64-byte read becomes 16, so 2032.
		cost.setKvReadFraction(0.25);
		assertEquals(2032.0, cost.decodeBytes(gqa, batch), 1e-9);
		// Prefill traffic is unaffected by a decode-time assumption.
		assertEquals(2064.0, cost.prefillBytes(tiny(), 2, 0), 1e-9);
	}

	@Test
	void cacheReadFractionRejectsValuesOutsideTheDeclaredRange() {
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		assertThrows(IllegalArgumentException.class, () -> cost.setKvReadFraction(0.2));
		assertThrows(IllegalArgumentException.class, () -> cost.setKvReadFraction(1.01));
		assertEquals(1.0, cost.getKvReadFraction(), 1e-9);
	}

	@Test
	void tensorParallelismShardsWeightsAndAddsAllReduce() {
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		ModelProfile plain = tiny().setKvHeads(2);
		ModelProfile sharded = tiny().setKvHeads(2).setParallelism(new Parallelism(2, 1));
		// Each of two shards holds half the projections and half the cache. The all-reduce is
		// priced separately at the interconnect rate, so it is not part of the HBM bytes.
		assertEquals(cost.prefillFlops(plain, 4, 0) / 2, cost.prefillFlops(sharded, 4, 0), 1e-9);
		double weightsPlain = plain.weightBytes();
		double shardedBytes = cost.prefillBytes(sharded, 4, 0);
		assertEquals(weightsPlain / 2 + plain.kvBytesPerToken() / 2 * 4, shardedBytes, 1e-9);
		assertTrue(shardedBytes < cost.prefillBytes(plain, 4, 0), "sharding must reduce per-device traffic");
	}

	@Test
	void pipelineParallelismKeepsRequestWorkAndAddsHandoff() {
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		ModelProfile plain = tiny().setLayers(2);
		ModelProfile staged = tiny().setLayers(2).setParallelism(new Parallelism(1, 2));
		DecodeBatch batch = DecodeBatch.uniform(1, 4);
		// Stages execute sequentially for one request: every stage's layers are visited, so the
		// request's arithmetic and HBM bytes are the whole model over T (here T=1). The hand-off
		// of hidden*bytes = 8*2 = 16 bytes per sequence is charged on top, at the interconnect.
		assertEquals(cost.decodeFlops(plain, batch), cost.decodeFlops(staged, batch), 1e-9);
		assertEquals(cost.decodeBytes(plain, batch), cost.decodeBytes(staged, batch), 1e-9);
		assertTrue(cost.decodeIteration(staged, device(), batch).seconds()
				> cost.decodeIteration(plain, device(), batch).seconds(), "the hand-off must be charged");
	}

	@Test
	void communicationIsPricedAtTheInterconnectBandwidth() {
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		ModelProfile model = tiny().setAttentionHeads(2).setKvHeads(2).setHeadDimension(4)
				.setParallelism(new Parallelism(2, 1));
		DecodeBatch batch = DecodeBatch.uniform(1, 4);
		double fast = cost.decodeIteration(model, device(), batch).seconds();
		// The collective is 16 B: one layer, hidden 8, 2 B per scalar, ring over two shards.
		double slow = cost.decodeIteration(model, device().setInterconnectBandwidthBytesPerSecond(100), batch)
				.seconds();
		assertEquals(16.0 / 100 - 16.0 / 1000, slow - fast, 1e-9);
	}

	@Test
	void activationReservationIsNotCountedAsTrafficUnlessDeclared() {
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		ModelProfile reserved = tiny().setActivationBytesPerSequence(500);
		ModelProfile withTraffic = tiny().setActivationBytesPerSequence(500)
				.setActivationTrafficBytesPerSequence(5);
		DecodeBatch batch = DecodeBatch.uniform(2, 4);
		assertEquals(cost.decodeBytes(tiny(), batch), cost.decodeBytes(reserved, batch), 1e-9);
		assertEquals(cost.decodeBytes(tiny(), batch) + 10, cost.decodeBytes(withTraffic, batch), 1e-9);
		assertEquals(500, reserved.getActivationBytesPerSequence(), 1e-9);
	}

	@Test
	void unshardedParallelismReducesExactlyToThePlainEquations() {
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		ModelProfile plain = tiny().setLayers(4).setKvHeads(2).setParallelism(Parallelism.NONE);
		ModelProfile identity = tiny().setLayers(4).setKvHeads(2).setParallelism(new Parallelism(1, 1));
		DecodeBatch batch = DecodeBatch.uniform(2, 8);
		assertEquals(cost.prefillFlops(plain, 4, 2), cost.prefillFlops(identity, 4, 2), 1e-9);
		assertEquals(cost.prefillBytes(plain, 4, 2), cost.prefillBytes(identity, 4, 2), 1e-9);
		assertEquals(cost.decodeFlops(plain, batch), cost.decodeFlops(identity, batch), 1e-9);
		assertEquals(cost.decodeBytes(plain, batch), cost.decodeBytes(identity, batch), 1e-9);

		ModelProfile tp2 = tiny().setLayers(4).setKvHeads(2).setParallelism(new Parallelism(2, 1));
		// Aggregate arithmetic and HBM traffic are invariant; the collective is priced separately.
		assertEquals(cost.decodeFlops(plain, batch), 2 * cost.decodeFlops(tp2, batch), 1e-9);
		assertEquals(cost.decodeBytes(plain, batch), 2 * cost.decodeBytes(tp2, batch), 1e-9);
	}

	@Test
	void parallelismRejectsUnevenSplits() {
		assertThrows(IllegalArgumentException.class,
				() -> tiny().setParallelism(new Parallelism(3, 1)), "hidden 8 is not divisible by three shards");
		ModelProfile oneLayer = tiny();
		assertEquals(1, oneLayer.getLayers());
		assertThrows(IllegalArgumentException.class,
				() -> oneLayer.setParallelism(new Parallelism(1, 2)), "one layer cannot split into two stages");
		ModelProfile twoLayers = tiny().setLayers(2);
		assertEquals(2, twoLayers.setParallelism(new Parallelism(1, 2)).parallelism().pipelineStages());
	}

	@Test
	void decodeArithmeticMatchesTheHandCount() {
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		ModelProfile model = tiny();
		DecodeBatch batch = DecodeBatch.uniform(2, 4);
		// projections = 2*1000*2 = 4000; attention = 4*1*8*8 = 256.
		assertEquals(4256.0, cost.decodeFlops(model, batch), 1e-9);
		// weights 2000 + read 32*8 + write 32*2 = 2000 + 256 + 64 = 2320.
		assertEquals(2320.0, cost.decodeBytes(model, batch), 1e-9);
	}

	@Test
	void chunkedPrefillsReReadTheWeightsSoTheyCostMore() {
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		ModelProfile model = tiny();
		double oneChunk = cost.prefillBytes(model, 4, 0);
		double twoChunks = cost.prefillBytes(model, 2, 0) + cost.prefillBytes(model, 2, 2);
		assertTrue(twoChunks > oneChunk, "two chunks move the weights twice and must cost more bytes");
	}

	@Test
	void theDurationIsTheRooflineMaximumPlusOverhead() {
		GpuProfile d = device();
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		ModelProfile model = tiny();
		CostEstimate estimate = cost.prefillStep(model, d, 2, 0);
		double compute = estimate.flops() / d.flopsPerSecond("fp16");
		double memory = estimate.bytes() / d.getMemoryBandwidthBytesPerSecond();
		double expected = Math.max(compute, memory) + d.getKernelLaunchOverheadSeconds();
		assertEquals(expected, estimate.seconds(), 1e-12);
	}

	@Test
	void aNarrowBandwidthMakesTheStepMemoryBound() {
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		GpuProfile slow = device().setMemoryBandwidthBytesPerSecond(1);
		CostEstimate estimate = cost.prefillStep(tiny(), slow, 2, 0);
		assertEquals(CostEstimate.LimitingTerm.MEMORY, estimate.limitingTerm());
		assertTrue(estimate.arithmeticIntensity() > 0);
	}

	@Test
	void launchOverheadIsFlaggedWhenItDominatesTheWork() {
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		GpuProfile d = device().setKernelLaunchOverheadSeconds(10_000);
		CostEstimate estimate = cost.decodeIteration(tiny(), d, DecodeBatch.uniform(1, 1));
		assertEquals(CostEstimate.LimitingTerm.OVERHEAD, estimate.limitingTerm());
		assertTrue(estimate.warnings().stream().anyMatch(w -> w.contains("launch overhead")));
	}

	@Test
	void aBatchAboveTheCheckedRangeIsReportedAsExtrapolated() {
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		cost.setSupportedMaxBatchSize(4);
		CostEstimate estimate = cost.decodeIteration(tiny(), device(), DecodeBatch.uniform(5, 1));
		assertTrue(estimate.warnings().stream().anyMatch(w -> w.contains("exceeds the 4")));
	}

	@Test
	void aCacheQuantizedMoreThanWeightsWarnsAboutTheBackend() {
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		ModelProfile model = tiny().setKvBytesPerScalar(1);
		assertTrue(cost.extrapolationWarning(model, device(), null, 2).contains("quantized more aggressively"));
	}

	@Test
	void anUnknownPrecisionIsRefusedNotGuessed() {
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		ModelProfile model = tiny().setPrecision("int4");
		assertThrows(IllegalArgumentException.class, () -> cost.prefillStep(model, device(), 2, 0));
	}

	@Test
	void everyEstimateDeclaresItselfSyntheticAndProvisional() {
		RooflineAnalyticalCostModel cost = new RooflineAnalyticalCostModel();
		assertFalse(cost.isCalibrated());
		assertEquals(Provenance.SYNTHETIC, cost.provenance());
		CostEstimate estimate = cost.prefillStep(tiny(), device(), 2, 0);
		assertFalse(estimate.isCalibrated());
		assertTrue(estimate.isProvisional());
		assertTrue(estimate.warnings().contains(RooflineAnalyticalCostModel.NAME
				+ " is analytical and uncalibrated: no measured timing of this model, device or "
				+ "backend was used, so durations are estimates of the hardware limits, not of a serving engine"));
	}

	@Test
	void aDecodeBatchRefusesInconsistentContexts() {
		assertThrows(IllegalArgumentException.class, () -> new DecodeBatch(0, 0, 1));
		assertThrows(IllegalArgumentException.class, () -> new DecodeBatch(3, 2, 2));
		assertThrows(IllegalArgumentException.class, () -> new DecodeBatch(2, 8, 9));
	}

	@Test
	void anEstimateRefusesANonPositiveDuration() {
		assertThrows(IllegalArgumentException.class, () -> new CostEstimate(0, 1, 1, CostEstimate.LimitingTerm.COMPUTE,
				Provenance.SYNTHETIC, false, null));
	}
}
