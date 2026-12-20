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
package com.mechalikh.docket.engine;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.util.List;

import org.junit.jupiter.api.Test;

import com.mechalikh.docket.domain.InferenceRequest;
import com.mechalikh.docket.policy.ReplicaLoad;
import com.mechalikh.docket.policy.RoutingPolicy;
import com.mechalikh.docket.policy.StaticOrderRouting;

/**
 * The placement-feasibility estimate a workload publishes: an oracle, a
 * forecast built from expectations, or a conservative reserve.
 *
 * @author Charafeddine Mechalikh
 */
class WorkloadContextEstimateTest {

	private static InferenceRequest request() {
		InferenceRequest request = new InferenceRequest(1, "m", 1000);
		request.setOutputTokens(100).setMaxOutputTokens(100).setPredictedOutputTokens(100);
		request.setAgentic(8, 512, 1.0);
		return request;
	}

	private static WorkloadPlan plan(String mode) {
		return new WorkloadPlan().setAdmissionContextEstimate(mode);
	}

	@Test
	void forecastIgnoresTheRequestsRealizedToolDemand() {
		InferenceRequest request = request();
		WorkloadPlan plan = plan("forecast").setAdmissionExpectedToolCalls(2)
				.setAdmissionExpectedToolResultTokens(64).setAdmissionExpectedReasoningTokens(50)
				.setAdmissionForecastHeadroomTokens(32);

		WorkloadSource.applyAdmissionContext(request, plan);
		assertEquals(1000 + 100 + 50 + 2 * 64 + 32, request.getAdmissionContextTokens());

		request.setAgentic(1, 1, 1.0);
		WorkloadSource.applyAdmissionContext(request, plan);
		assertEquals(1000 + 100 + 50 + 2 * 64 + 32, request.getAdmissionContextTokens(),
				"changing realized future demand must not change the forecast");
	}

	@Test
	void conservativeReservesOnlyAFixedAmount() {
		InferenceRequest request = request();
		WorkloadPlan plan = plan("conservative").setAdmissionConservativeTokens(4096);
		WorkloadSource.applyAdmissionContext(request, plan);
		assertEquals(1000 + 100 + 4096, request.getAdmissionContextTokens());
	}

	@Test
	void oracleLeavesTheEstimateUnsetForTheHistoricalFilter() {
		InferenceRequest request = request();
		WorkloadSource.applyAdmissionContext(request, plan("oracle"));
		assertEquals(-1, request.getAdmissionContextTokens());
	}

	@Test
	void theRoutingFilterUsesTheSuppliedEstimate() {
		InferenceRequest request = request();
		ReplicaLoad replica = new ReplicaLoad(1, "device", "edge", 8, 0, 0, 2000, 10000, 0);
		RoutingPolicy routing = new StaticOrderRouting();

		request.setAdmissionContextTokens(1200);
		assertEquals(1, routing.choose(List.of(replica), request));

		request.setAdmissionContextTokens(3000);
		assertEquals(-1, routing.choose(List.of(replica), request),
				"the filter must use the supplied estimate, not the 5,196-token planned context");
	}
}
