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
package com.mechalikh.docket.regression;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.util.LinkedHashMap;
import java.util.Map;

import org.junit.jupiter.api.Test;

import com.mechalikh.docket.config.Scenario;
import com.mechalikh.docket.config.Settings;
import com.mechalikh.docket.domain.InferenceRequest;
import com.mechalikh.docket.domain.RequestState;
import com.mechalikh.docket.experiment.Experiment;
import com.mechalikh.docket.experiment.RunResult;

/**
 * A completion event scheduled before a cancellation or a preemption stays in the future queue.
 * Its handler must be a no-op once the request has moved on, or the request would emit a token after
 * it ended, be recorded twice, or release its cache twice. This test drives the real engine with a
 * cancellation delay that expires mid-decode and checks the recorded rows.
 *
 * @author Charafeddine Mechalikh
 */
class StaleEventRegressionTest {

	private static RunResult runWithCancellation() {
		Map<String, String> keys = new LinkedHashMap<>();
		keys.put("experiment.name", "stale-event-regression");
		keys.put("experiment.durationSeconds", "60");
		keys.put("experiment.repetitions", "1");
		keys.put("experiment.seed", "11");
		keys.put("model.id", "tiny-124m");
		keys.put("model.parameterCount", "124M");
		keys.put("model.layers", "12");
		keys.put("model.hiddenDimension", "768");
		keys.put("model.attentionHeads", "12");
		keys.put("model.kvHeads", "12");
		keys.put("model.headDimension", "64");
		keys.put("model.maxContextTokens", "4096");
		keys.put("model.precision", "fp16");
		keys.put("device.id", "gpu");
		keys.put("device.memoryGiB", "80");
		keys.put("device.memoryBandwidthGBs", "2000");
		keys.put("device.achievedTFLOPS.fp16", "100");
		keys.put("device.idlePowerWatts", "10");
		keys.put("device.activePowerWatts", "100");
		keys.put("replicas.count", "1");
		keys.put("replica.maxBatchSize", "16");
		keys.put("replica.maxPrefillChunkTokens", "512");
		keys.put("replica.tokensPerBlock", "16");
		keys.put("workload.pattern", "poisson");
		keys.put("workload.ratePerMinute", "240");
		keys.put("workload.inputDistribution.name", "constant");
		keys.put("workload.inputDistribution.value", "512");
		keys.put("workload.outputDistribution.name", "constant");
		keys.put("workload.outputDistribution.value", "1024");
		keys.put("workload.maxOutputTokens", "1024");
		keys.put("workload.prediction", "oracle");
		keys.put("workload.cancellationDelaySeconds", "0.01");
		keys.put("cost.model", "roofline-analytical");
		keys.put("policy.admission", "unlimited");
		keys.put("policy.routing", "least-queued");
		keys.put("policy.scheduling", "fcfs");
		try {
			Scenario scenario = Scenario.load(Settings.of(keys), null);
			return new Experiment(scenario).runRepetition(1);
		} catch (IOException e) {
			throw new UncheckedIOException("in-memory settings cannot fail to read", e);
		}
	}

	@Test
	void aScheduledCompletionCannotEmitATokenAfterCancellation() {
		RunResult run = runWithCancellation();
		long cancelled = run.getRequests().stream().filter(r -> r.getState() == RequestState.CANCELLED).count();
		assertTrue(cancelled > 0, "the scenario never exercised the cancellation path");
		for (InferenceRequest request : run.getRequests()) {
			if (request.getState() != RequestState.CANCELLED)
				continue;
			assertTrue(request.getLastTokenTime() <= request.getCancellationTime() + 1e-9,
					request.label() + " emitted a token after it was cancelled");
			assertTrue(request.getTerminalTime() >= request.getCancellationTime() - 1e-9,
					request.label() + " terminated before its cancellation");
		}
	}

	@Test
	void everyTerminalRequestIsRecordedExactlyOnce() {
		RunResult run = runWithCancellation();
		long distinct = run.getRequests().stream().map(InferenceRequest::getRequestId).distinct().count();
		assertEquals(run.getRequests().size(), distinct, "a request identifier was recorded twice");
		assertTrue(run.getRequests().stream().allMatch(r -> r.getState().isTerminal()),
				"a non-terminal request reached the artifact");
	}
}
