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

import com.mechalikh.docket.domain.GpuProfile;
import com.mechalikh.docket.domain.ModelProfile;
import com.mechalikh.docket.network.LinkProfile;

/**
 * The deployment of one model on one device, with the limits its serving loop respects.
 *
 * @author Charafeddine Mechalikh
 * @since Docket 0.1
 */
public class ReplicaSpec {

	/** Which sequence a full cache suspends first. */
	public enum VictimOrder {
		/** The sequence that started decoding last is suspended first, which protects the requests close to finishing. */
		NEWEST_FIRST("newest-first"),
		/** The lowest priority sequence is suspended first. */
		LOWEST_PRIORITY("lowest-priority"),
		/** The sequence holding the most cache is suspended first, which frees the most memory per victim. */
		LONGEST_CONTEXT("longest-context");

		/** Label written to the artifacts. */
		private final String label;

		VictimOrder(String label) {
			this.label = label;
		}

		/**
		 * Returns the configuration name.
		 *
		 * @return the label
		 */
		public String label() {
			return label;
		}

		/**
		 * Finds an order by its configuration name.
		 *
		 * @param value the configured name, case insensitive
		 * @return the order
		 * @throws IllegalArgumentException when no order matches
		 */
		public static VictimOrder from(String value) {
			for (VictimOrder order : values())
				if (order.label.equalsIgnoreCase(value.trim()))
					return order;
			StringBuilder known = new StringBuilder();
			for (VictimOrder order : values())
				known.append(known.length() == 0 ? "" : ", ").append(order.label);
			throw new IllegalArgumentException("Unknown preemption order \"" + value + "\"; known orders are " + known);
		}

		/**
		 * Returns the configuration name, so the order prints as it is written in a scenario file.
		 *
		 * @return the label
		 */
		@Override
		public String toString() {
			return label;
		}
	}

	/**
	 * The phase of serving a replica is responsible for, which decides how the serving loop treats
	 * it when prefill and decode are split onto separate devices.
	 *
	 * @author Charafeddine Mechalikh
	 * @since Docket 1.1
	 */
	public enum Role {
		/** Both phases on this one device, the way every Docket deployment ran before disaggregation. */
		COLOCATED("colocated"),
		/** This device only prefills prompts and hands their cache to a decode replica. */
		PREFILL("prefill"),
		/** This device only decodes sequences whose cache arrived from a prefill replica. */
		DECODE("decode");

		/** Label written to the artifacts and accepted from a scenario file. */
		private final String label;

		Role(String label) {
			this.label = label;
		}

		/**
		 * Returns the configuration name.
		 *
		 * @return the label
		 */
		public String label() {
			return label;
		}

		/**
		 * Finds a role by its configuration name.
		 *
		 * @param value the configured name, case insensitive
		 * @return the role
		 * @throws IllegalArgumentException when no role matches
		 */
		public static Role from(String value) {
			for (Role role : values())
				if (role.label.equalsIgnoreCase(value.trim()))
					return role;
			StringBuilder known = new StringBuilder();
			for (Role role : values())
				known.append(known.length() == 0 ? "" : ", ").append(role.label);
			throw new IllegalArgumentException("Unknown replica role \"" + value + "\"; known roles are " + known);
		}

		/**
		 * Returns the configuration name, so the role prints as it is written in a scenario file.
		 *
		 * @return the label
		 */
		@Override
		public String toString() {
			return label;
		}
	}

	/**
	 * What a request does with its KV reservation while it waits for a tool result.
	 * <p>
	 * Retaining models a serving stack that keeps request state across the pause.
	 * Releasing is a controlled analytical ablation: memory is freed for other
	 * work, but the resumed request must prefill its context again.
	 */
	public enum ToolWaitCachePolicy {
		/** Keep the KV blocks allocated while the request is parked. */
		RETAIN("retain"),
		/** Free the KV blocks while parked and recompute them after the result. */
		RELEASE("release");

		/** Label written to the artifacts. */
		private final String label;

		ToolWaitCachePolicy(String label) {
			this.label = label;
		}

		/**
		 * Returns the configuration name.
		 *
		 * @return the label
		 */
		public String label() {
			return label;
		}

		/**
		 * Finds a policy by its configuration name.
		 *
		 * @param value the configured name, case insensitive
		 * @return the policy
		 * @throws IllegalArgumentException when no policy matches
		 */
		public static ToolWaitCachePolicy from(String value) {
			for (ToolWaitCachePolicy policy : values())
				if (policy.label.equalsIgnoreCase(value.trim()))
					return policy;
			throw new IllegalArgumentException("Unknown tool-wait cache policy \"" + value
					+ "\"; use retain or release");
		}

		@Override
		public String toString() {
			return label;
		}
	}

	/**
	 * Which phase the scheduler starts when both a prefill chunk and a decode iteration are ready.
	 * <p>
	 * The default prioritises prefill, which is the behaviour the published experiments use. The
	 * decode-priority and interleaved modes are experimental comparators for the scheduling study:
	 * they change only the order of the pump, not the cost of a step.
	 */
	public enum ExecutionPolicy {
		/** Start a prefill chunk first, as in every published scenario. */
		PREFILL_FIRST("prefill-first"),
		/** Protect running decodes: start an iteration before any waiting prefill. */
		DECODE_FIRST("decode-first"),
		/** Alternate: after a prefill chunk, run a decode iteration before the next prefill. */
		INTERLEAVED("interleaved");

		private final String label;

		ExecutionPolicy(String label) {
			this.label = label;
		}

		/** @return the configuration name */
		public String label() {
			return label;
		}

		/**
		 * Finds a policy by its configuration name.
		 *
		 * @param value the configured name, case insensitive
		 * @return the policy
		 */
		public static ExecutionPolicy from(String value) {
			for (ExecutionPolicy policy : values())
				if (policy.label.equalsIgnoreCase(value.trim()))
					return policy;
			throw new IllegalArgumentException("Unknown execution policy \"" + value
					+ "\"; use prefill-first, decode-first or interleaved");
		}

		@Override
		public String toString() {
			return label;
		}
	}

	/** Model this replica serves. */
	protected ModelProfile model;
	/** Phase priority of the scheduler, prefill first by default. */
	protected ExecutionPolicy executionPolicy = ExecutionPolicy.PREFILL_FIRST;
	/** Device this replica runs on. */
	protected GpuProfile device;
	/** Largest number of sequences one decode iteration may contain. */
	protected int maxBatchSize = 64;
	/** Tokens one prefill step may read; zero means the whole prompt is read in one step. */
	protected int maxPrefillChunkTokens = 2048;
	/** Whether a full cache may suspend a running sequence. */
	protected boolean allowPreemption = true;
	/** Which sequence is suspended when the cache is full. */
	protected VictimOrder victimOrder = VictimOrder.NEWEST_FIRST;
	/** Whether a request past its end-to-end deadline is aborted instead of finished normally. */
	protected boolean abortOnDeadlineMiss = false;
	/** Tokens one cache block holds. */
	protected int tokensPerBlock = 16;
	/** Bytes the runtime keeps back beyond the unusable fraction of the device. */
	protected double runtimeOverheadBytes = 0;
	/** Number of sequences whose activations are reserved out of the cache budget. */
	protected int reservedActivationSlots = 0;
	/** Identifier of the service this replica belongs to, for the logs. */
	protected String serviceId = "service";
	/**
	 * Bearer the prompts and the responses of this replica cross, {@code null} when the deployment
	 * assumes the clients reach the device instantly. Two replicas that name the same link share
	 * its queue, which is how one access point serving several machines is described.
	 */
	protected LinkProfile link;
	/**
	 * Phase of serving this replica is responsible for, {@link Role#COLOCATED} unless a
	 * disaggregated deployment assigned it a prefill or decode role.
	 */
	protected Role role = Role.COLOCATED;
	/**
	 * Whether a decode iteration verifies several proposed tokens at once instead of emitting one,
	 * the speculative-decoding mechanism. Off by default, which leaves the decode loop emitting one
	 * token per sequence per iteration exactly as it did before the mechanism existed.
	 */
	protected boolean speculativeDecoding = false;
	/** Candidate tokens a draft model proposes per sequence per verification step, at least one. */
	protected int draftTokens = 2;
	/** Probability each proposed token is accepted, in {@code [0, 1)}. */
	protected double acceptanceRate = 0.7;
	/**
	 * Whether a shared prompt prefix is reused instead of recomputed when a later request carries the
	 * same prompt. The mechanism reads token content, so it only activates for requests that are
	 * identical at {@code modelId, promptLength, session}; off by default.
	 */
	protected boolean prefixCache = false;
	/**
	 * Whether a request keeps its KV reservation while waiting for a tool result.
	 * Retain is the serving behavior; release is a controlled ablation.
	 */
	protected ToolWaitCachePolicy toolWaitCachePolicy = ToolWaitCachePolicy.RETAIN;

	/**
	 * Checks that the deployment can run.
	 *
	 * @throws IllegalArgumentException when a profile is missing or a limit is out of range
	 */
	public void validate() {
		if (model == null)
			throw new IllegalArgumentException("A replica needs the model it serves");
		if (device == null)
			throw new IllegalArgumentException("Replica of model \"" + model.getId() + "\" needs a device");
		model.validate();
		device.validate();
		if (link != null)
			link.validate();
		if (maxBatchSize < 1)
			throw new IllegalArgumentException("Replica of model \"" + model.getId()
					+ "\": maxBatchSize must be at least one sequence");
		if (maxPrefillChunkTokens < 0)
			throw new IllegalArgumentException("Replica of model \"" + model.getId()
					+ "\": maxPrefillChunkTokens cannot be negative, use zero for an unchunked prefill");
		if (tokensPerBlock < 1)
			throw new IllegalArgumentException("Replica of model \"" + model.getId()
					+ "\": a cache block holds at least one token");
		if (runtimeOverheadBytes < 0)
			throw new IllegalArgumentException("Replica of model \"" + model.getId()
					+ "\": the runtime reservation cannot be negative");
		if (reservedActivationSlots < 0)
			throw new IllegalArgumentException("Replica of model \"" + model.getId()
					+ "\": the number of reserved activation slots cannot be negative");
		if (reservedActivationSlots > 0 && reservedActivationSlots < maxBatchSize)
			throw new IllegalArgumentException("Replica of model \"" + model.getId()
					+ "\": " + reservedActivationSlots + " activation slots are reserved but a batch may hold "
					+ maxBatchSize + " sequences; reserve at least as many slots as the batch limit, or zero for none");
		if (speculativeDecoding && draftTokens < 1)
			throw new IllegalArgumentException("Replica of model \"" + model.getId()
					+ "\": speculative decoding needs at least one draft token per step, found " + draftTokens);
		if (speculativeDecoding && (acceptanceRate < 0 || acceptanceRate >= 1))
			throw new IllegalArgumentException("Replica of model \"" + model.getId()
					+ "\": the acceptance rate of speculative decoding must be in [0, 1), found " + acceptanceRate);
	}

	/**
	 * Returns the largest context the deployment may cache on this replica.
	 * <p>
	 * The model caps it with its own context window, and the device caps it with the cache pool;
	 * a request longer than the smaller of the two cannot be served here at all.
	 *
	 * @param cachePoolTokens tokens the pool of the replica holds
	 * @return the usable context length, in tokens
	 */
	public int maxContextTokens(int cachePoolTokens) {
		return Math.min(model.getMaxContextTokens(), cachePoolTokens);
	}

	/**
	 * Returns the number of tokens a prefill step reads for a prompt of the given length.
	 *
	 * @param promptTokens tokens left to prefill, at least one
	 * @return chunk size, the whole prompt when chunking is off
	 */
	public int prefillChunkTokens(int promptTokens) {
		if (promptTokens < 1)
			throw new IllegalArgumentException("A prefill step reads at least one token, found " + promptTokens);
		return maxPrefillChunkTokens <= 0 ? promptTokens : Math.min(promptTokens, maxPrefillChunkTokens);
	}

	/**
	 * Returns the model this replica serves, whose weights and key-value cache are sized against
	 * the memory of the device.
	 *
	 * @return the served model, null until it is set
	 */
	public ModelProfile getModel() {
		return model;
	}

	/**
	 * Sets the model this replica serves.
	 *
	 * @param model the served model, required by {@link #validate()}
	 * @return this spec
	 */
	public ReplicaSpec setModel(ModelProfile model) {
		this.model = model;
		return this;
	}

	/**
	 * Returns the accelerator this replica runs on, which fixes its memory capacity, throughput
	 * and power draw.
	 *
	 * @return the executing device, null until it is set
	 */
	public GpuProfile getDevice() {
		return device;
	}

	/**
	 * Sets the accelerator this replica runs on.
	 *
	 * @param device the executing device, required by {@link #validate()}
	 * @return this spec
	 */
	public ReplicaSpec setDevice(GpuProfile device) {
		this.device = device;
		return this;
	}

	/**
	 * Returns the ceiling on the number of sequences one decode iteration may contain. The
	 * scheduler forms a batch up to this size, so the value trades per-token latency against
	 * throughput: a larger batch shares the launch overhead and the weight reads over more
	 * sequences, but each individual step takes longer.
	 *
	 * @return the batch ceiling, in sequences
	 */
	public int getMaxBatchSize() {
		return maxBatchSize;
	}

	/**
	 * Sets the ceiling on the number of sequences one decode iteration may contain.
	 *
	 * @param maxBatchSize the ceiling in sequences, at least one
	 * @return this spec
	 */
	public ReplicaSpec setMaxBatchSize(int maxBatchSize) {
		this.maxBatchSize = maxBatchSize;
		return this;
	}

	/**
	 * Returns the number of prompt tokens one prefill step may read. A long prompt is split into
	 * chunks of this size, which lets the scheduler interleave its prefill with the decode steps
	 * of other requests instead of holding the device for the whole prompt.
	 *
	 * @return tokens per prefill step, or zero when the whole prompt is read in one step
	 */
	public int getMaxPrefillChunkTokens() {
		return maxPrefillChunkTokens;
	}

	/**
	 * Sets the number of prompt tokens one prefill step may read.
	 *
	 * @param maxPrefillChunkTokens tokens per step, zero for an unchunked prefill
	 * @return this spec
	 */
	public ReplicaSpec setMaxPrefillChunkTokens(int maxPrefillChunkTokens) {
		this.maxPrefillChunkTokens = maxPrefillChunkTokens;
		return this;
	}

	/**
	 * Tells whether a full cache may suspend a running sequence to admit a waiting one. With
	 * preemption off, a request that cannot fit waits for cache to be freed by completions
	 * instead, which avoids recomputing suspended context but can starve long requests.
	 *
	 * @return {@code true} when a full cache may suspend a running sequence
	 */
	public boolean isAllowPreemption() {
		return allowPreemption;
	}

	/**
	 * Sets whether a full cache may suspend a running sequence.
	 *
	 * @param allowPreemption {@code true} to let a full cache suspend a running sequence
	 * @return this spec
	 */
	public ReplicaSpec setAllowPreemption(boolean allowPreemption) {
		this.allowPreemption = allowPreemption;
		return this;
	}

	/**
	 * Returns the rule that chooses which sequence a full cache suspends first, which decides
	 * whether the memory pressure falls on the newest request, the least important one or the
	 * one holding the most context.
	 *
	 * @return the victim rule, ignored when preemption is off
	 */
	public VictimOrder getVictimOrder() {
		return victimOrder;
	}

	/**
	 * Sets the rule that chooses which sequence a full cache suspends first.
	 *
	 * @param victimOrder the victim rule, applied only when preemption is allowed
	 * @return this spec
	 */
	public ReplicaSpec setVictimOrder(VictimOrder victimOrder) {
		this.victimOrder = victimOrder;
		return this;
	}

	/**
	 * Tells whether a request that passes its end-to-end deadline is aborted rather than finished
	 * normally. Aborting keeps late work out of the reported latency and frees its cache earlier,
	 * at the cost of a lower goodput.
	 *
	 * @return {@code true} when requests past their deadline are aborted
	 */
	public boolean isAbortOnDeadlineMiss() {
		return abortOnDeadlineMiss;
	}

	/**
	 * Sets whether a request that passes its end-to-end deadline is aborted.
	 *
	 * @param abortOnDeadlineMiss {@code true} to abort requests past their deadline
	 * @return this spec
	 */
	public ReplicaSpec setAbortOnDeadlineMiss(boolean abortOnDeadlineMiss) {
		this.abortOnDeadlineMiss = abortOnDeadlineMiss;
		return this;
	}

	/**
	 * Returns the number of tokens one cache block holds. The key-value cache is handed out and
	 * shared between requests in whole blocks, so a smaller block wastes less memory on a
	 * partially filled sequence, while a larger block keeps the bookkeeping shorter.
	 *
	 * @return tokens per cache block
	 */
	public int getTokensPerBlock() {
		return tokensPerBlock;
	}

	/**
	 * Sets the number of tokens one cache block holds.
	 *
	 * @param tokensPerBlock tokens per block, at least one
	 * @return this spec
	 */
	public ReplicaSpec setTokensPerBlock(int tokensPerBlock) {
		this.tokensPerBlock = tokensPerBlock;
		return this;
	}

	/**
	 * Returns the memory this replica keeps back on top of the unusable fraction of the device,
	 * in bytes, for buffers the runtime allocates outside the weights and the key-value cache.
	 * <p>
	 * The configuration expresses this figure in GiB; the reservation is taken from the usable
	 * memory before the cache pool is sized.
	 *
	 * @return bytes reserved for the runtime, zero when none are held back
	 */
	public double getRuntimeOverheadBytes() {
		return runtimeOverheadBytes;
	}

	/**
	 * Sets the memory this replica keeps back on top of the unusable fraction of the device.
	 *
	 * @param runtimeOverheadBytes bytes reserved for the runtime, zero or more (GiB times
	 *                             {@code 2^30})
	 * @return this spec
	 */
	public ReplicaSpec setRuntimeOverheadBytes(double runtimeOverheadBytes) {
		this.runtimeOverheadBytes = runtimeOverheadBytes;
		return this;
	}

	/**
	 * Returns the number of sequence slots whose activations are kept out of the key-value cache
	 * budget, so a full batch always finds the working memory it needs without competing with
	 * cached tokens.
	 *
	 * @return the reserved slots, or zero when activations are not reserved
	 */
	public int getReservedActivationSlots() {
		return reservedActivationSlots;
	}

	/**
	 * Sets the number of sequence slots whose activations are kept out of the cache budget.
	 *
	 * @param reservedActivationSlots the reserved slots, zero for none or at least the batch
	 *                                ceiling so a full batch always fits
	 * @return this spec
	 */
	public ReplicaSpec setReservedActivationSlots(int reservedActivationSlots) {
		this.reservedActivationSlots = reservedActivationSlots;
		return this;
	}

	/**
	 * Returns the identifier of the service this replica belongs to, used to group replicas in
	 * the logs and the run summary.
	 *
	 * @return the service identifier, {@code service} when none was set
	 */
	public String getServiceId() {
		return serviceId;
	}

	/**
	 * Sets the service identifier this replica is reported under, falling back to {@code service}
	 * when the value is null or empty.
	 *
	 * @param serviceId the service identifier
	 * @return this spec
	 */
	public ReplicaSpec setServiceId(String serviceId) {
		this.serviceId = serviceId == null || serviceId.isEmpty() ? "service" : serviceId;
		return this;
	}

	/**
	 * Returns the bearer the traffic of this replica crosses.
	 *
	 * @return the link profile, {@code null} when the deployment models no access link
	 */
	public LinkProfile getLink() {
		return link;
	}

	/**
	 * Sets the bearer the traffic of this replica crosses.
	 *
	 * @param link the link profile, {@code null} to serve the replica without charging a link
	 * @return this spec
	 */
	public ReplicaSpec setLink(LinkProfile link) {
		this.link = link;
		return this;
	}

	/**
	 * Returns the phase of serving this replica is responsible for.
	 *
	 * @return the role, {@link Role#COLOCATED} unless a disaggregated deployment set another one
	 */
	public Role getRole() {
		return role;
	}

	/**
	 * Sets the phase of serving this replica is responsible for.
	 *
	 * @param role the role, {@code null} falls back to {@link Role#COLOCATED}
	 * @return this spec
	 */
	public ReplicaSpec setRole(Role role) {
		this.role = role == null ? Role.COLOCATED : role;
		return this;
	}

	/**
	 * Returns the phase priority of the scheduler.
	 *
	 * @return the execution policy, prefill-first by default
	 */
	public ExecutionPolicy getExecutionPolicy() {
		return executionPolicy;
	}

	/**
	 * Sets the phase priority of the scheduler.
	 *
	 * @param executionPolicy the policy, not null
	 * @return this spec
	 */
	public ReplicaSpec setExecutionPolicy(ExecutionPolicy executionPolicy) {
		if (executionPolicy == null)
			throw new IllegalArgumentException("executionPolicy cannot be null");
		this.executionPolicy = executionPolicy;
		return this;
	}

	/**
	 * Returns whether the decode loop verifies several proposed tokens per iteration.
	 *
	 * @return {@code true} when speculative decoding is on
	 */
	public boolean isSpeculativeDecoding() {
		return speculativeDecoding;
	}

	/**
	 * Turns speculative decoding on or off.
	 *
	 * @param speculativeDecoding {@code true} to verify proposed tokens in parallel
	 * @return this spec
	 */
	public ReplicaSpec setSpeculativeDecoding(boolean speculativeDecoding) {
		this.speculativeDecoding = speculativeDecoding;
		return this;
	}

	/**
	 * Returns the number of candidate tokens a draft model proposes per sequence per step.
	 *
	 * @return draft tokens, at least one when the mechanism is on
	 */
	public int getDraftTokens() {
		return draftTokens;
	}

	/**
	 * Sets the number of candidate tokens proposed per sequence per verification step.
	 *
	 * @param draftTokens candidates beyond the guaranteed token, at least one
	 * @return this spec
	 */
	public ReplicaSpec setDraftTokens(int draftTokens) {
		this.draftTokens = draftTokens;
		return this;
	}

	/**
	 * Returns the per-token acceptance probability of the draft proposals.
	 *
	 * @return a rate in {@code [0, 1)}
	 */
	public double getAcceptanceRate() {
		return acceptanceRate;
	}

	/**
	 * Sets the per-token acceptance probability the verification step assumes.
	 *
	 * @param acceptanceRate a rate in {@code [0, 1)}
	 * @return this spec
	 */
	public ReplicaSpec setAcceptanceRate(double acceptanceRate) {
		this.acceptanceRate = acceptanceRate;
		return this;
	}

	/**
	 * Returns whether a shared prompt prefix is reused rather than recomputed.
	 *
	 * @return {@code true} when prefix reuse is on
	 */
	public boolean isPrefixCache() {
		return prefixCache;
	}

	/**
	 * Turns prompt-prefix reuse on or off.
	 *
	 * @param prefixCache {@code true} to reuse a shared prefix across identical requests
	 * @return this spec
	 */
	public ReplicaSpec setPrefixCache(boolean prefixCache) {
		this.prefixCache = prefixCache;
		return this;
	}

	/**
	 * Returns what happens to a request's KV reservation while it waits for a tool.
	 *
	 * @return the configured tool-wait cache policy
	 */
	public ToolWaitCachePolicy getToolWaitCachePolicy() {
		return toolWaitCachePolicy;
	}

	/**
	 * Chooses whether a tool-waiting request keeps or releases its KV reservation.
	 * <p>
	 * Retaining is the default because the context is needed again after the
	 * result. Releasing is a controlled ablation: it frees memory during the wait
	 * but forces the resumed request to prefill its context again.
	 *
	 * @param toolWaitCachePolicy the policy
	 * @return this spec
	 */
	public ReplicaSpec setToolWaitCachePolicy(ToolWaitCachePolicy toolWaitCachePolicy) {
		if (toolWaitCachePolicy == null)
			throw new IllegalArgumentException("A tool-wait cache policy is required");
		this.toolWaitCachePolicy = toolWaitCachePolicy;
		return this;
	}

	/**
	 * Returns how many tokens one verification step emits per sequence on average, or one when
	 * speculative decoding is off.
	 * <p>
	 * With {@code k} draft tokens accepted independently at probability {@code a}, a step keeps the
	 * first rejected token and the bonus token, so the expected count is the truncated geometric sum
	 * {@code (1 - a^(k+1)) / (1 - a)}. It is bounded by the {@code k + 1} candidates the step verifies,
	 * and it is rounded to whole tokens because a step emits a whole number of them.
	 *
	 * @return expected tokens emitted per sequence per decode step, at least one
	 */
	public int acceptedTokensPerStep() {
		if (!speculativeDecoding)
			return 1;
		int candidates = draftTokens + 1;
		double expected = acceptanceRate >= 1 ? candidates : (1.0 - Math.pow(acceptanceRate, candidates))
				/ (1.0 - acceptanceRate);
		return Math.max(1, Math.min(candidates, (int) Math.round(expected)));
	}

	/**
	 * Returns a one-line summary with the service, the model and device identifiers, and the
	 * batch, chunk and preemption limits.
	 *
	 * @return the summary line
	 */
	@Override
	public String toString() {
		return "ReplicaSpec[" + serviceId + ", model=" + model.getId() + ", device=" + device.getId() + ", batch "
				+ maxBatchSize + ", chunk " + maxPrefillChunkTokens + ", preemption " + victimOrder + ", role " + role
				+ (speculativeDecoding ? ", speculative x" + acceptedTokensPerStep() : "")
				+ (prefixCache ? ", prefix cache" : "")
				+ (link == null ? "" : ", link " + link.getId()) + "]";
	}
}
