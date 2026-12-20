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
package com.mechalikh.docket.integration;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import com.mechalikh.docket.config.Scenario;
import com.mechalikh.docket.config.TraceLoader;
import com.mechalikh.docket.domain.InferenceRequest;
import com.mechalikh.docket.domain.OutcomeReason;
import com.mechalikh.docket.domain.RequestState;
import com.mechalikh.docket.domain.TraceRecord;
import com.mechalikh.docket.experiment.Experiment;
import com.mechalikh.docket.experiment.Report;
import com.mechalikh.docket.experiment.RunResult;
import com.mechalikh.docket.experiment.RunResult.ReplicaStats;
import com.mechalikh.docket.policy.AdmissionDecision;
import com.mechalikh.docket.policy.CacheCapacityAdmission;
import com.mechalikh.docket.policy.ContextBudgetAdmission;
import com.mechalikh.docket.policy.DeadlineLadderFidelity;
import com.mechalikh.docket.policy.FidelityLadder;
import com.mechalikh.docket.policy.ReplicaLoad;
import com.mechalikh.docket.policy.StaticOrderRouting;
import com.mechalikh.docket.support.ScenarioTestSupport;

/**
 * The three agentic-lifecycle extensions: per-call tool inputs read from a
 * trace, a controlled KV release during tool waits, and admission from a
 * workload forecast rather than a request's realized future demand.
 *
 * @author Charafeddine Mechalikh
 */
class AgenticLifecycleFeaturesTest {

	/** One agentic request, a long enough wait to observe the pause, and ample cache. */
	private static final String[] AGENTIC = {
			"experiment.durationSeconds=60",
			"experiment.repetitions=1",
			"workload.maxRequests=1",
			"workload.ratePerMinute=60",
			"workload.agentic.probability=1.0",
			"workload.agentic.toolCalls=1",
			"workload.agentic.toolResultTokens=128",
			"workload.agentic.toolLatencySeconds=5.0" };

	private static RunResult runAgentic(String... extra) {
		String[] overrides = new String[AGENTIC.length + extra.length];
		System.arraycopy(AGENTIC, 0, overrides, 0, AGENTIC.length);
		System.arraycopy(extra, 0, overrides, AGENTIC.length, extra.length);
		Scenario scenario = ScenarioTestSupport.load(ScenarioTestSupport.LIGHT, overrides);
		return new Experiment(scenario).runRepetition(1);
	}

	private static long prefills(RunResult run) {
		long total = 0;
		for (ReplicaStats stats : run.getReplicaStats())
			total += stats.prefillSteps;
		return total;
	}

	private static InferenceRequest agenticRow(RunResult run) {
		return run.getRequests().stream().filter(InferenceRequest::isAgentic).findFirst()
				.orElseThrow(() -> new AssertionError("the run released no agentic request"));
	}

	@Test
	void perCallSizesAndWaitsDriveEachToolRound() {
		InferenceRequest request = new InferenceRequest(1, "m", 100);
		request.setOutputTokens(10).setMaxOutputTokens(10);
		request.setAgentic(2, 50, 1.0).setToolResultTokensPerCall(new int[] { 10, 30 })
				.setToolLatencySecondsPerCall(new double[] { 0.5, 2.0 });

		assertEquals(40, request.plannedToolContextTokens(), "the per-call sizes should replace the aggregate");
		assertEquals(0.5, request.nextToolLatencySeconds(), 1e-9);
		request.beginToolCall();
		assertEquals(10, request.getPendingToolResultTokens());
		assertEquals(2.0, request.nextToolLatencySeconds(), 1e-9);
		request.beginToolCall();
		assertEquals(30, request.getPendingToolResultTokens());
	}

	@Test
	void traceLoaderReadsPipeSeparatedPerCallColumns(@TempDir Path directory) throws IOException {
		Path trace = directory.resolve("agentic.csv");
		Files.writeString(trace, "arrival_time_s,model_id,input_tokens,output_tokens,tool_calls,"
				+ "tool_result_tokens,tool_result_tokens_per_call,tool_latency_s_per_call\n"
				+ "0.5,m,100,50,2,64,32|128,0.25|1.5\n");
		TraceRecord row = TraceLoader.read(trace, 1).rows().get(0);

		assertEquals(2, row.toolCalls());
		assertEquals(64, row.toolResultTokens());
		assertEquals(32, row.toolResultTokensPerCall()[0]);
		assertEquals(128, row.toolResultTokensPerCall()[1]);
		assertEquals(0.25, row.toolLatencySecondsPerCall()[0], 1e-9);
		assertEquals(1.5, row.toolLatencySecondsPerCall()[1], 1e-9);
	}

	@Test
	void retainingCacheDuringToolWaitDoesNotRecompute() {
		RunResult run = runAgentic("replica.toolWaitCachePolicy=retain");
		InferenceRequest row = agenticRow(run);
		assertEquals(RequestState.COMPLETED, row.getState());
		assertTrue(row.getToolWaitSeconds() > 0, "the request never waited for its tool");
		assertEquals(0, row.getRecomputedTokens(), "a retained cache should not be recomputed");
	}

	@Test
	void releasingCacheDuringToolWaitFreesMemoryButForcesReprefill() {
		RunResult retained = runAgentic("replica.toolWaitCachePolicy=retain");
		RunResult released = runAgentic("replica.toolWaitCachePolicy=release");
		InferenceRequest releasedRow = agenticRow(released);

		assertEquals(RequestState.COMPLETED, releasedRow.getState());
		assertEquals(128, releasedRow.getToolContextTokens(), "the result context should still be committed");
		assertTrue(releasedRow.getRecomputedTokens() > 0,
				"a released cache must be prefilled again after the tool result");
		assertTrue(prefills(released) > prefills(retained),
				"releasing should add prefill work, observed " + prefills(released) + " vs " + prefills(retained));
	}

	@Test
	void agenticAwareFidelityPricesToolWaitsAndResultPrefill() {
		InferenceRequest request = new InferenceRequest(1, "m", 1000);
		request.setOutputTokens(100).setMaxOutputTokens(100).setPredictedOutputTokens(100);
		request.setAgentic(8, 128, 1.5).setEndToEndDeadline(5.0);
		List<ReplicaLoad> loads = List.of(
				new ReplicaLoad(1, "device", "edge", 8, 0, 0, 5000, 10000, 0, 0.5, 0.01, 0));
		FidelityLadder ladder = new FidelityLadder(List.of(1.0, 0.5, 0.25, 0.1), 1);

		DeadlineLadderFidelity queueOnly = new DeadlineLadderFidelity(ladder, 0, false);
		DeadlineLadderFidelity toolAware = new DeadlineLadderFidelity(ladder, 0, true);

		assertEquals(0, queueOnly.chooseBudget(request, loads, 0.0),
				"without tool pricing the full budget fits the five-second slack");
		assertTrue(toolAware.chooseBudget(request, loads, 0.0) < 100,
				"tool waits and result prefill should make the ladder shed");
	}

	@Test
	void aRunThatRejectsEveryRequestStillProducesAReport() {
		Scenario scenario = ScenarioTestSupport.load(ScenarioTestSupport.LIGHT,
				"experiment.durationSeconds=30", "experiment.repetitions=1", "workload.maxRequests=1",
				"policy.admission=cache-capacity", "policy.cacheCapacity.headroomTokens=100000000");
		Experiment experiment = new Experiment(scenario);
		RunResult result = experiment.run().get(0);

		assertEquals(1, result.getArrivedRequests(), "the one request should have arrived");
		assertEquals(0, result.getCompletedRequests(), "the huge headroom should reject it");
		Report report = new Report(experiment);
		assertTrue(report.acrossRepetitions("e2e_s").isEmpty(),
				"a metric with no observation must yield an empty summary, not a NaN value");
	}

	@Test
	void staticOrderPrefersTheFirstFeasibleReplicaInDeclaredOrder() {
		InferenceRequest request = new InferenceRequest(1, "m", 100);
		request.setOutputTokens(10).setMaxOutputTokens(10).setPredictedOutputTokens(10);
		ReplicaLoad edge = new ReplicaLoad(1, "edge", "edge-device", 8, 0, 0, 5000, 10000, 0);
		ReplicaLoad remote = new ReplicaLoad(2, "remote", "cloud-accelerator", 8, 0, 0, 5000, 10000, 0);
		StaticOrderRouting routing = new StaticOrderRouting();

		assertEquals(1, routing.choose(List.of(edge, remote), request));
		ReplicaLoad fullEdge = new ReplicaLoad(1, "edge", "edge-device", 8, 0, 0, 50, 10000, 0);
		assertEquals(2, routing.choose(List.of(fullEdge, remote), request),
				"the static order should spill only when the preferred replica cannot hold the request");
		ReplicaLoad fullRemote = new ReplicaLoad(2, "remote", "cloud-accelerator", 8, 0, 0, 50, 10000, 0);
		assertEquals(-1, routing.choose(List.of(fullEdge, fullRemote), request));
	}

	@Test
	void contextBudgetAdmissionUsesForecastNotRealizedFutureDemand() {
		InferenceRequest request = new InferenceRequest(1, "m", 1000);
		request.setOutputTokens(100).setMaxOutputTokens(100).setPredictedOutputTokens(100);
		request.setAgentic(8, 512, 1.0);
		List<ReplicaLoad> loads = List.of(new ReplicaLoad(1, "device", "edge", 8, 0, 0, 2000, 10000, 0));

		ContextBudgetAdmission forecast = new ContextBudgetAdmission(2, 128, 0, 0);
		int before = forecast.forecastTokens(request);
		assertEquals(1356, before);
		assertTrue(forecast.decide(request, loads, 0).isAdmitted());

		AdmissionDecision oracle = new CacheCapacityAdmission(0).decide(request, loads, 0);
		assertFalse(oracle.isAdmitted(), "the realized tool demand should not fit the same cache");
		assertEquals(OutcomeReason.ADMISSION_NO_CACHE_CAPACITY, oracle.reason());

		request.setAgentic(1, 16, 1.0);
		assertEquals(before, forecast.forecastTokens(request),
				"changing realized future tool demand must not change the forecast");
	}
}
