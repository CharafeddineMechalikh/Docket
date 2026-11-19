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
package com.mechalikh.docket.cost;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

import com.mechalikh.docket.domain.GpuProfile;
import com.mechalikh.docket.domain.ModelProfile;
import com.mechalikh.docket.domain.Provenance;

/**
 * A batch- and context-dependent cost model built from a measured profile CSV.
 * <p>
 * The profile stores measured step durations for named model, phase, batch size and either prompt
 * length (prefill) or cached context (decode). Durations are interpolated inside the measured domain
 * and the estimate is marked as extrapolated outside it. The arithmetic terms still come from
 * {@link RooflineAnalyticalCostModel}, so the artifacts keep comparable flop and byte counts.
 * <p>
 * When {@code batchOneOnly} is set, only batch-one observations are used. This makes larger-batch
 * points genuine held-out observations and is the mode used to test whether a batch-one fit
 * extrapolates.
 *
 * @author Charafeddine Mechalikh
 * @since Docket 1.1
 */
public final class ProfileCostModel implements ExecutionCostModel {

	/** Identifier written to the artifacts. */
	public static final String NAME = "profile-calibrated";

	private static final class Entry {
		final String model;
		final String kind;
		final int batch;
		final int size;
		final double seconds;

		Entry(String model, String kind, int batch, int size, double seconds) {
			this.model = model;
			this.kind = kind;
			this.batch = batch;
			this.size = size;
			this.seconds = seconds;
		}
	}

	private final Path source;
	private final boolean batchOneOnly;
	private final List<Entry> entries;
	private final RooflineAnalyticalCostModel analytic = new RooflineAnalyticalCostModel();

	/**
	 * Loads a profile from a CSV file.
	 *
	 * @param source       path to the profile CSV
	 * @param batchOneOnly when true, ignore profile rows with batch greater than one
	 * @throws IOException when the file cannot be read
	 */
	public ProfileCostModel(Path source, boolean batchOneOnly) throws IOException {
		if (source == null)
			throw new IllegalArgumentException("A profile cost model needs a source CSV");
		this.source = source;
		this.batchOneOnly = batchOneOnly;
		this.entries = new ArrayList<>();
		List<String> lines = Files.readAllLines(source);
		if (lines.isEmpty())
			throw new IllegalArgumentException("The profile CSV is empty: " + source);
		for (String line : lines.subList(1, lines.size())) {
			if (line.trim().isEmpty())
				continue;
			String[] f = line.split(",");
			String model = f[0].trim();
			String kind = f[1].trim();
			int batch = Integer.parseInt(f[2].trim());
			int size = Integer.parseInt((kind.equals("prefill") ? f[3] : f[4]).trim());
			double seconds = Double.parseDouble(f[5].trim());
			if (batchOneOnly && batch != 1)
				continue;
			entries.add(new Entry(model, kind, batch, size, seconds));
		}
	}

	@Override
	public String name() {
		return NAME;
	}

	@Override
	public CostEstimate prefillStep(ModelProfile model, GpuProfile device, int promptTokens,
			int cachedPrefixTokens) {
		double seconds = profileSeconds(model, "prefill", 1, promptTokens) * promptTokens
				/ nearestSize(model, "prefill", 1, promptTokens).size;
		CostEstimate base = analytic.prefillStep(model, device, promptTokens, cachedPrefixTokens);
		return new CostEstimate(seconds, base.flops(), base.bytes(), CostEstimate.LimitingTerm.COMPUTE,
				Provenance.MEASURED, true, warnings(model, "prefill", 1, promptTokens));
	}

	@Override
	public CostEstimate decodeIteration(ModelProfile model, GpuProfile device, DecodeBatch batch) {
		double seconds = profileSeconds(model, "decode", batch.sequences(), maxContext(batch));
		CostEstimate base = analytic.decodeIteration(model, device, batch);
		return new CostEstimate(seconds, base.flops(), base.bytes(), CostEstimate.LimitingTerm.MEMORY,
				Provenance.MEASURED, true, warnings(model, "decode", batch.sequences(), maxContext(batch)));
	}

	private static int maxContext(DecodeBatch batch) {
		return Math.max(1, batch.maxContextTokens());
	}

	private Entry nearestSize(ModelProfile model, String kind, int batch, int size) {
		List<Entry> rows = rows(model, kind, batch);
		Entry best = rows.get(0);
		for (Entry e : rows)
			if (Math.abs(e.size - size) < Math.abs(best.size - size))
				best = e;
		return best;
	}

	private double profileSeconds(ModelProfile model, String kind, int batch, int size) {
		List<Entry> rows = rows(model, kind, batch);
		Entry lower = null;
		Entry upper = null;
		for (Entry e : rows) {
			if (e.size <= size)
				lower = e;
			if (e.size >= size) {
				upper = e;
				break;
			}
		}
		if (lower == null)
			lower = rows.get(0);
		if (upper == null)
			upper = rows.get(rows.size() - 1);
		if (lower == upper)
			return lower.seconds;
		double weight = (size - lower.size) / (double) (upper.size - lower.size);
		return lower.seconds + weight * (upper.seconds - lower.seconds);
	}

	private List<Entry> rows(ModelProfile model, String kind, int batch) {
		String id = model.getId();
		int selectedBatch = batchOneOnly ? 1 : batch;
		List<Entry> rows = new ArrayList<>();
		for (Entry e : entries)
			if (e.model.equals(id) && e.kind.equals(kind) && e.batch == selectedBatch)
				rows.add(e);
		if (rows.isEmpty())
			throw new IllegalArgumentException("The profile has no " + kind + " rows for model \"" + id
					+ "\" at batch " + selectedBatch + " in " + source);
		rows.sort((a, b) -> Integer.compare(a.size, b.size));
		return rows;
	}

	private Set<String> warnings(ModelProfile model, String kind, int batch, int size) {
		Set<String> set = new LinkedHashSet<>();
		set.add("step duration comes from a measured profile, not from the analytic roofline");
		set.add("calibration source: " + source + (batchOneOnly ? " (batch-one fit only)" : ""));
		if (batchOneOnly && batch > 1)
			set.add("batch greater than one is a held-out regime for this batch-one profile");
		List<Entry> rows = rows(model, kind, batch);
		if (size < rows.get(0).size || size > rows.get(rows.size() - 1).size)
			set.add("extrapolated outside the measured " + kind + " domain");
		return set;
	}

	@Override
	public Provenance provenance() {
		return Provenance.MEASURED;
	}

	@Override
	public boolean isCalibrated() {
		return true;
	}

	@Override
	public String calibrationSource() {
		return source + (batchOneOnly ? " (batch-one fit only)" : "");
	}

	@Override
	public Set<String> warnings() {
		Set<String> set = new LinkedHashSet<>();
		set.add("profile interpolation is valid only inside the measured model, batch and context domain");
		return set;
	}

	@Override
	public String extrapolationWarning(ModelProfile model, GpuProfile device, DecodeBatch decodeBatch,
			int stepTokens) {
		if (decodeBatch != null && decodeBatch.sequences() > 1 && batchOneOnly)
			return "batch greater than one is a held-out regime for this batch-one profile";
		return null;
	}

	@Override
	public String toString() {
		return NAME + " (" + source + ")";
	}
}
