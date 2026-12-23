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
package com.mechalikh.docket.domain;

/**
 * How one dense transformer is spread over several devices.
 * <p>
 * Two independent axes are modelled. <em>Tensor parallelism</em> shards every layer across
 * {@code tensorSize} devices: each device holds a slice of the weight and key-value tensors and
 * computes a slice of each step's arithmetic, then participates in an all-reduce whose volume is
 * charged to the step. <em>Pipeline parallelism</em> cuts the layer stack into {@code pipelineStages}
 * consecutive stages: each stage holds its own layers and hands its activations to the next stage,
 * which is charged as a point-to-point transfer. The two axes multiply, so a group of
 * {@code tensorSize * pipelineStages} devices holds one logical model.
 * <p>
 * The default of one device on each axis is the neutral case used by every scenario that does not
 * declare parallelism; it leaves all arithmetic and byte counts as they were.
 *
 * @author Charafeddine Mechalikh
 * @since Docket 1.1
 */
public final class Parallelism {

	/** One device on each axis: the plain serving loop. */
	public static final Parallelism NONE = new Parallelism(1, 1);

	/** Number of devices sharing each layer. */
	private final int tensorSize;
	/** Number of consecutive layer stages. */
	private final int pipelineStages;

	/**
	 * Creates a parallelism specification.
	 *
	 * @param tensorSize      devices per tensor-parallel group, at least one
	 * @param pipelineStages  consecutive layer stages, at least one
	 * @throws IllegalArgumentException when either axis is not positive
	 */
	public Parallelism(int tensorSize, int pipelineStages) {
		if (tensorSize < 1)
			throw new IllegalArgumentException("tensorSize must be at least one, found " + tensorSize);
		if (pipelineStages < 1)
			throw new IllegalArgumentException("pipelineStages must be at least one, found " + pipelineStages);
		this.tensorSize = tensorSize;
		this.pipelineStages = pipelineStages;
	}

	/**
	 * Parses a parallelism specification, the neutral one when both arguments are absent.
	 *
	 * @param tensorSize     devices per group, one when blank
	 * @param pipelineStages consecutive stages, one when blank
	 * @return the specification
	 */
	public static Parallelism parse(String tensorSize, String pipelineStages) {
		int t = tensorSize == null || tensorSize.trim().isEmpty() ? 1 : Integer.parseInt(tensorSize.trim());
		int s = pipelineStages == null || pipelineStages.trim().isEmpty() ? 1
				: Integer.parseInt(pipelineStages.trim());
		return new Parallelism(t, s);
	}

	/**
	 * Validates that the model geometry divides across the requested axes.
	 *
	 * @param model the model to shard
	 * @throws IllegalArgumentException when a dimension does not divide evenly
	 */
	public void validate(ModelProfile model) {
		if (model == null)
			throw new IllegalArgumentException("parallelism needs the model it shards");
		if (model.getHiddenDimension() % tensorSize != 0)
			throw new IllegalArgumentException("hiddenDimension (" + model.getHiddenDimension()
					+ ") is not divisible by tensorSize (" + tensorSize + ")");
		if (model.getLayers() % pipelineStages != 0)
			throw new IllegalArgumentException("layers (" + model.getLayers()
					+ ") is not divisible by pipelineStages (" + pipelineStages + ")");
		int kvHeads = Math.max(1, model.getKvHeads());
		if (kvHeads % tensorSize != 0)
			throw new IllegalArgumentException("kvHeads (" + kvHeads
					+ ") is not divisible by tensorSize (" + tensorSize
					+ "); replicated KV heads are outside the sharded cache model");
	}

	/** @return devices per tensor-parallel group */
	public int tensorSize() {
		return tensorSize;
	}

	/** @return consecutive layer stages */
	public int pipelineStages() {
		return pipelineStages;
	}

	/** @return devices that hold one logical model */
	public int deviceCount() {
		return tensorSize * pipelineStages;
	}

	/** @return {@code true} when no sharding is configured */
	public boolean isNone() {
		return tensorSize == 1 && pipelineStages == 1;
	}

	/**
	 * Returns the parameters resident on one device. Weights are sharded by both axes.
	 *
	 * @param model the logical model
	 * @return parameters per device
	 */
	public double parametersPerDevice(ModelProfile model) {
		return model.activeParameters() / deviceCount();
	}

	/**
	 * Returns the layers resident on one stage.
	 *
	 * @param model the logical model
	 * @return layers per stage
	 */
	public int layersPerStage(ModelProfile model) {
		return model.getLayers() / pipelineStages;
	}

	/**
	 * Returns the layers one request traverses on one device.
	 * <p>
	 * Tensor shards share every layer, so each device computes a slice of each of them. Pipeline
	 * stages are consecutive and execute one after another for a single request, so the request
	 * visits every stage's layers and the total is the whole stack. This method therefore returns
	 * all layers; it differs from {@link #layersPerStage(ModelProfile)}, which is the share held by
	 * one device and governs memory, not the latency of one request.
	 *
	 * @param model the logical model
	 * @return layers traversed by one request
	 */
	public int layersPerRequest(ModelProfile model) {
		return model.getLayers();
	}

	/**
	 * Returns the parameters one request's forward pass touches on one device.
	 * <p>
	 * Tensor parallelism splits every layer across {@code tensorSize} devices, so each touches
	 * 1/T of the parameters. Pipeline stages execute sequentially for one request, so every
	 * stage's share is visited and the total is the whole model over T. Compare
	 * {@link #parametersPerDevice(ModelProfile)}, which is the resident share and governs memory.
	 *
	 * @param model the logical model
	 * @return parameters touched by one request on one device
	 */
	public double parametersPerRequest(ModelProfile model) {
		return model.activeParameters() / tensorSize;
	}

	/**
	 * Returns the query-head width resident on one tensor shard.
	 *
	 * @param model the logical model
	 * @return query scalars per shard
	 */
	public int queryDimensionPerShard(ModelProfile model) {
		return model.queryDimension() / tensorSize;
	}

	/**
	 * Returns the key/value width resident on one tensor shard.
	 *
	 * @param model the logical model
	 * @return key/value scalars per shard
	 */
	public int kvDimensionPerShard(ModelProfile model) {
		return model.kvDimension() / tensorSize;
	}

	/**
	 * All-reduce traffic one device sends per collective for a tensor of the given element count.
	 * A ring all-reduce moves {@code 2 (n-1)/n} times the tensor per device.
	 *
	 * @param elements  scalars in the tensor
	 * @param bytesEach bytes per scalar
	 * @return bytes sent by one device
	 */
	public double allReduceBytes(long elements, double bytesEach) {
		if (tensorSize == 1)
			return 0;
		return 2.0 * (tensorSize - 1) / tensorSize * elements * bytesEach;
	}

	/**
	 * Point-to-point activation bytes handed from one pipeline stage to the next, per sequence.
	 *
	 * @param sequences sequences in flight
	 * @param model     the logical model
	 * @return bytes handed to the next stage, zero for a single stage
	 */
	public double pipelineHandoffBytes(int sequences, ModelProfile model) {
		if (pipelineStages == 1)
			return 0;
		return (double) sequences * model.getHiddenDimension() * model.getBytesPerParameter();
	}

	@Override
	public String toString() {
		return "tp" + tensorSize + "-pp" + pipelineStages;
	}
}
