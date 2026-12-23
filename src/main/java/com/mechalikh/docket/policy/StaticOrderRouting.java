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

/**
 * Always prefers the first feasible replica in the order the deployment declares.
 * <p>
 * This is a static tier order, not an adaptive rule: a fleet written as
 * {@code replicas=edge,remote} sends work to the edge whenever the edge can hold
 * it, and spills to the remote replica only when the edge cannot. It ignores
 * queue length, predicted work and latency, which makes it the strong static
 * baseline an adaptive routing policy must beat. It never refuses a request that
 * some replica can hold.
 *
 * @author Charafeddine Mechalikh
 * @since Docket 1.2
 */
public class StaticOrderRouting implements RoutingPolicy {

	/**
	 * {@inheritDoc}
	 */
	@Override
	public int choose(List<ReplicaLoad> loads, InferenceRequest request) {
		List<ReplicaLoad> candidates = feasibleCandidates(loads, request);
		return candidates.isEmpty() ? -1 : candidates.get(0).replicaId();
	}

	/**
	 * Returns the policy name written in the artifacts.
	 *
	 * @return {@code static-order}
	 */
	@Override
	public String name() {
		return "static-order";
	}
}
