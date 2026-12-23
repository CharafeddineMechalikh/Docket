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
package com.mechalikh.docket.policy;

import java.util.List;

import com.mechalikh.docket.domain.InferenceRequest;
import com.mechalikh.docket.domain.OutcomeReason;

/**
 * Refuses a request unless a replica can hold a workload-level context forecast.
 * <p>
 * The forecast is built from configured expectations, not from the arriving
 * request's realized future tool-call count or result sizes. This is the
 * deployable counterpart of {@link CacheCapacityAdmission}, which reads the
 * request's planned tool context. An operator supplies the expected number of
 * calls, the expected result size, the expected reasoning budget and a safety
 * headroom; the policy combines them with the prompt and the predicted answer.
 * <p>
 * The policy is a conservative feasibility guard, not a predictor, a scheduler
 * or a service-level guarantee. A poor expectation can over- or under-admit,
 * which is why the estimate is explicit and configurable rather than hidden.
 *
 * @author Charafeddine Mechalikh
 * @since Docket 1.2
 */
public class ContextBudgetAdmission implements AdmissionPolicy {

	/** Expected tool calls per agentic request. */
	protected final int expectedToolCalls;
	/** Expected result tokens per call. */
	protected final int expectedToolResultTokens;
	/** Expected reasoning tokens granted to the request. */
	protected final int expectedReasoningTokens;
	/** Extra tokens kept free beyond the forecast. */
	protected final int reserveHeadroomTokens;

	/**
	 * Creates the policy.
	 *
	 * @param expectedToolCalls       expected calls, zero or more
	 * @param expectedToolResultTokens expected result tokens per call, zero or more
	 * @param expectedReasoningTokens expected reasoning tokens, zero or more
	 * @param reserveHeadroomTokens   extra headroom tokens, zero or more
	 */
	public ContextBudgetAdmission(int expectedToolCalls, int expectedToolResultTokens,
			int expectedReasoningTokens, int reserveHeadroomTokens) {
		if (expectedToolCalls < 0 || expectedToolResultTokens < 0 || expectedReasoningTokens < 0
				|| reserveHeadroomTokens < 0)
			throw new IllegalArgumentException("A context-budget forecast cannot hold a negative term");
		this.expectedToolCalls = expectedToolCalls;
		this.expectedToolResultTokens = expectedToolResultTokens;
		this.expectedReasoningTokens = expectedReasoningTokens;
		this.reserveHeadroomTokens = reserveHeadroomTokens;
	}

	/**
	 * Returns the context the policy forecasts for this request.
	 * <p>
	 * It deliberately reads only the prompt, the predicted answer length and the
	 * configured expectations. The request's realized tool fields are future
	 * information at admission and are not consulted.
	 *
	 * @param request the arriving request
	 * @return forecast tokens, including headroom
	 */
	public int forecastTokens(InferenceRequest request) {
		int answer = Math.max(1, request.getPredictedOutputTokens());
		return request.getInputTokens() + answer + expectedReasoningTokens
				+ expectedToolCalls * expectedToolResultTokens + reserveHeadroomTokens;
	}

	/**
	 * {@inheritDoc}
	 */
	@Override
	public AdmissionDecision decide(InferenceRequest request, List<ReplicaLoad> loads, double clock) {
		int needed = forecastTokens(request);
		boolean fits = loads.stream().anyMatch(load -> load.canHoldContext(needed));
		return fits ? AdmissionDecision.admit() : AdmissionDecision.reject(OutcomeReason.ADMISSION_NO_CACHE_CAPACITY);
	}

	/**
	 * {@inheritDoc}
	 */
	@Override
	public String name() {
		return "context-budget";
	}

	/**
	 * {@inheritDoc}
	 */
	@Override
	public String describe() {
		return name() + "(expected calls " + expectedToolCalls + ", result tokens " + expectedToolResultTokens
				+ ", reasoning " + expectedReasoningTokens + ", headroom " + reserveHeadroomTokens + ")";
	}

	/**
	 * Returns the expected call count.
	 *
	 * @return calls
	 */
	public int getExpectedToolCalls() {
		return expectedToolCalls;
	}

	/**
	 * Returns the expected result size per call.
	 *
	 * @return tokens
	 */
	public int getExpectedToolResultTokens() {
		return expectedToolResultTokens;
	}

	/**
	 * Returns the expected reasoning budget.
	 *
	 * @return tokens
	 */
	public int getExpectedReasoningTokens() {
		return expectedReasoningTokens;
	}

	/**
	 * Returns the safety headroom.
	 *
	 * @return tokens
	 */
	public int getReserveHeadroomTokens() {
		return reserveHeadroomTokens;
	}
}
