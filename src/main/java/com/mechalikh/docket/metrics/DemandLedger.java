/**
 *     Docket: a discrete-event simulator for generative AI inference serving.
 *
 *     This file is part of Docket.
 */
package com.mechalikh.docket.metrics;

import java.util.HashMap;
import java.util.Map;
import java.util.Set;

/**
 * Per-request demand time series over aligned time slots.
 * <p>
 * The ledger records, for each request, the compute seconds it consumed and the KV tokens it held
 * in every slot. A placement policy can then estimate cross-request covariance over aligned
 * intervals, which is the quantity that determines whether co-located requests create synchronized
 * pressure. The state is static per simulation run and is reset at the start of each repetition,
 * following the same pattern as {@code Randomness}. Recording is side-effect free with respect to
 * the simulation.
 */
public final class DemandLedger {

    private static DemandLedger instance = new DemandLedger();

    private final Map<Long, Map<Long, double[]>> series = new HashMap<>();
    private double slotSeconds = 1.0;

    private DemandLedger() {
    }

    /** Returns the ledger of the current repetition. */
    public static DemandLedger get() {
        return instance;
    }

    /** Discards all recorded series. Called once per repetition before the simulation starts. */
    public static void resetForRun() {
        instance = new DemandLedger();
        String s = System.getProperty("docket.demand.slotSeconds");
        if (s != null) {
            try {
                double v = Double.parseDouble(s);
                if (v > 0)
                    instance.slotSeconds = v;
            } catch (NumberFormatException ignored) {
            }
        }
    }

    /** Returns the slot index of an instant. */
    public long slotOf(double time) {
        return (long) Math.floor(time / slotSeconds);
    }

    public double slotSeconds() {
        return slotSeconds;
    }

    /** Adds compute seconds consumed by a request in the slot containing the given instant. */
    public void recordCompute(long requestId, double time, double seconds) {
        if (seconds <= 0)
            return;
        double[] cell = cell(requestId, slotOf(time));
        cell[0] += seconds;
    }

    /** Records the KV occupancy fraction a request held in the slot containing the given instant. */
    public void recordKv(long requestId, double time, int kvTokens, int capacityTokens) {
        double[] cell = cell(requestId, slotOf(time));
        double fraction = capacityTokens > 0 ? (double) kvTokens / capacityTokens : 1.0;
        cell[1] = Math.max(cell[1], fraction);
        cell[2] = 1.0;
    }

    private double[] cell(long requestId, long slot) {
        return series.computeIfAbsent(requestId, k -> new HashMap<>())
                .computeIfAbsent(slot, k -> new double[3]);
    }

    /** Returns slot to [compute, kv, present] for one request, or null when never recorded. */
    public Map<Long, double[]> seriesOf(long requestId) {
        return series.get(requestId);
    }

    /** Request identifiers that have at least one recorded slot. */
    public Set<Long> trackedIds() {
        return series.keySet();
    }

    /** Writes every recorded series to CSV for independent verification. */
    public void dump(java.nio.file.Path path) {
        try {
            if (path.getParent() != null)
                java.nio.file.Files.createDirectories(path.getParent());
            try (java.io.BufferedWriter w = java.nio.file.Files.newBufferedWriter(path,
                    java.nio.charset.StandardCharsets.UTF_8)) {
                w.write("request_id,slot,compute_s,kv_fraction\n");
                for (Map.Entry<Long, Map<Long, double[]>> e : series.entrySet())
                    for (Map.Entry<Long, double[]> s : e.getValue().entrySet())
                        w.write(e.getKey() + "," + s.getKey() + "," + s.getValue()[0] + ","
                                + s.getValue()[1] + "\n");
            }
        } catch (java.io.IOException ignored) {
        }
    }
}
