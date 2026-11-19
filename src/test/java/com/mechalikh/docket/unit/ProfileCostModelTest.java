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
 *     MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public License
 *     for more details.
 *
 *     You should have received a copy of the GNU General Public License
 *     along with Docket. If not, see <http://www.gnu.org/licenses/>.
 **/
package com.mechalikh.docket.unit;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.file.Path;

import org.junit.jupiter.api.Test;

import com.mechalikh.docket.cost.CostEstimate;
import com.mechalikh.docket.cost.DecodeBatch;
import com.mechalikh.docket.cost.ProfileCostModel;
import com.mechalikh.docket.domain.GpuProfile;
import com.mechalikh.docket.domain.ModelProfile;
import com.mechalikh.docket.domain.Provenance;

/** Tests for the measured batch/context profile cost model. */
class ProfileCostModelTest {

	private static final Path PROFILE = Path.of("examples/calibration/measurements/t4-cross-model-grid-2026-11-19.csv");

	private static ModelProfile model() {
		return new ModelProfile().setId("qwen3b").setParameterCount(3_086_000_000L).setLayers(36)
				.setHiddenDimension(2048).setAttentionHeads(16).setKvHeads(2).setHeadDimension(128)
				.setMaxContextTokens(4096).setPrecision("fp16").setBytesPerParameter(2).setKvBytesPerScalar(2);
	}

	private static GpuProfile device() {
		return new GpuProfile().setId("t4").setMemoryBytes(14_000_000_000L)
				.setMemoryBandwidthBytesPerSecond(320e9).addAchievedTeraFlops("fp16", 10);
	}

	@Test
	void profileReproducesMeasuredPointAndMarksExtrapolation() throws IOException {
		ProfileCostModel cost = new ProfileCostModel(PROFILE, false);
		CostEstimate decode = cost.decodeIteration(model(), device(), DecodeBatch.uniform(4, 512));
		assertEquals(0.053289785861968995, decode.seconds(), 1e-12);
		assertEquals(Provenance.MEASURED, decode.provenance());
		assertTrue(decode.isCalibrated());
		CostEstimate outside = cost.decodeIteration(model(), device(), DecodeBatch.uniform(4, 4096));
		assertTrue(outside.warnings().stream().anyMatch(w -> w.contains("extrapolated")));
	}

	@Test
	void batchOneOnlyModeLabelsLargerBatchesAsHeldOut() throws IOException {
		ProfileCostModel cost = new ProfileCostModel(PROFILE, true);
		CostEstimate estimate = cost.decodeIteration(model(), device(), DecodeBatch.uniform(8, 512));
		assertTrue(estimate.warnings().stream().anyMatch(w -> w.contains("batch-one profile")));
		assertTrue(estimate.warnings().stream().anyMatch(w -> w.contains("batch greater than one")));
	}
}
