/**
 *     Docket: a discrete-event simulator for generative AI inference serving.
 *
 *     This file is part of Docket.
 */
package com.mechalikh.docket.policy;

import java.io.BufferedWriter;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

import com.mechalikh.docket.domain.InferenceRequest;
import com.mechalikh.docket.metrics.DemandLedger;

/**
 * Portfolio-risk-aware placement using Formulation A (request portfolio).
 * <p>
 * The assets are the requests resident at a host. Each request contributes a phase-informed demand
 * vector built only from information available at its arrival. Cross-request covariance is computed
 * from those resident vectors at decision time. Historical Welford statistics are updated ONLY for
 * the host that actually receives the request, exactly once, so no counterfactual observation
 * enters the history. Hard feasibility is delegated to {@link RoutingPolicy#feasibleCandidates}.
 */
public final class PortfolioRiskRouting implements RoutingPolicy {

    private static final String P_LAMBDA = "docket.portfolio.lambda";
    private static final String P_GAMMA = "docket.portfolio.gamma";
    private static final String P_SCALE = "docket.portfolio.riskScale";
    private static final String P_MODE = "docket.portfolio.mode";
    private static final String P_MIN = "docket.portfolio.minSamples";
    private static final String P_SHRINK = "docket.portfolio.shrinkage";
    private static final String P_HORIZON = "docket.portfolio.horizon";
    private static final String P_NET = "docket.portfolio.netNormalizer";
    private static final String P_W = "docket.portfolio.weights";
    private static final String P_LOG = "docket.portfolio.log";

    private final double lambda, gamma, riskScale, horizon, netNorm, shrinkage;
    private final double minRiskDec;
    private final int minResidents;
    private final String feasibility;
    private final double predError;
    private final int minSamples;
    private final String mode;
    /** Prediction source of the incoming profile: oracle (simulator knows it), history or none. */
    private final String prediction;
    private double histCalls, histLatency, histResult;
    private long histCount;
    private final double[] weights;
    /** Resident request demand vectors per host: host -> request id -> vector. */
    private final Map<Integer, Map<Long, double[]>> residents = new HashMap<>();
    /** Historical aggregate-demand statistics, updated only after actual placement. */
    private final Map<Integer, OnlineStatistics> history = new HashMap<>();
    /** Request ids already observed, to guarantee one update per request. */
    private final Set<Long> observed = new HashSet<>();
    private BufferedWriter log;
    private double[] covDecomposition = new double[3];

    public PortfolioRiskRouting() {
        lambda = prop(P_LAMBDA, 1.0);
        gamma = prop(P_GAMMA, 0.5);
        riskScale = prop(P_SCALE, 100.0);
        horizon = prop(P_HORIZON, 30.0);
        netNorm = prop(P_NET, 5.0);
        shrinkage = prop(P_SHRINK, 0.1);
        minRiskDec = prop("docket.portfolio.minRiskDec", 0.05);
        minResidents = (int) prop("docket.portfolio.minResidents", 0);
        feasibility = System.getProperty("docket.portfolio.feasibility", "oracle").toLowerCase(Locale.ROOT);
        predError = prop("docket.portfolio.predError", 0);
        minSamples = (int) prop(P_MIN, 2);
        mode = System.getProperty(P_MODE, "cov").toLowerCase(Locale.ROOT);
        prediction = System.getProperty("docket.portfolio.prediction", "oracle").toLowerCase(Locale.ROOT);
        String w = System.getProperty(P_W, "1,1,1");
        String[] parts = w.split(",");
        weights = new double[3];
        for (int i = 0; i < 3; i++)
            weights[i] = i < parts.length ? Double.parseDouble(parts[i].trim()) : 1.0;
        openLog(System.getProperty(P_LOG, ""));
    }

    private static double prop(String key, double d) {
        String v = System.getProperty(key);
        return v == null ? d : Double.parseDouble(v);
    }

    private void openLog(String path) {
        if (path == null || path.isEmpty()) return;
        try {
            Path p = Path.of(path);
            if (p.getParent() != null) Files.createDirectories(p.getParent());
            boolean exists = Files.exists(p) && Files.size(p) > 0;
            log = Files.newBufferedWriter(p, StandardCharsets.UTF_8,
                    StandardOpenOption.CREATE, StandardOpenOption.APPEND);
            if (!exists)
                log.write("request_id,arrival_time_s,mode,candidates,feasible,resident_count,"
                        + "demand_c,demand_k,demand_b,portfolio_risk,variance_risk,score,"
                        + "chosen,tier,fallback,decision_time_ns,individual_risk,cross_risk\n");
        } catch (IOException e) { log = null; }
    }

    @Override public String name() { return "portfolio-risk"; }

    @Override public void reset() {
        residents.clear(); history.clear(); observed.clear();
        if (log != null) { try { log.close(); } catch (IOException ignored) {} }
        openLog(System.getProperty(P_LOG, ""));
    }

    @Override public void onFinished(InferenceRequest request) {
        for (Map<Long, double[]> r : residents.values()) r.remove(request.getRequestId());
        // Causal class statistics for the history prediction mode: only finished requests count.
        if (request.isAgentic()) {
            histCalls += request.getTotalToolCalls();
            histLatency += request.getToolLatencySeconds();
            histResult += request.getToolResultTokens();
            histCount++;
        }
    }

    @Override
    public int choose(List<ReplicaLoad> loads, InferenceRequest request) {
        long start = System.nanoTime();
        List<ReplicaLoad> candidates = feasibility.equals("predicted")
                ? predictedCandidates(loads, request) : feasibleCandidates(loads, request);
        StringBuilder ids = new StringBuilder();
        for (ReplicaLoad l : candidates) {
            if (ids.length() > 0) ids.append('|');
            ids.append(l.replicaId());
        }
        if (candidates.isEmpty()) {
            writeLog(request, ids.toString(), 0, 0, new double[3], 0, 0, 0, -1, "", "no-feasible-host",
                    System.nanoTime() - start);
            return -1;
        }
        candidates.sort(Comparator.comparingInt(ReplicaLoad::replicaId));
        int best = -1; double bestScore = Double.POSITIVE_INFINITY;
        double[] bestDemand = new double[3];
        double bestFull = 0, bestVar = 0;
        String bestTier = "", fallback = "";
        int bestResidents = 0;
        double[] incoming = demand(candidates.get(0), request);
        for (ReplicaLoad load : candidates) {
            Map<Long, double[]> res = residents.computeIfAbsent(load.replicaId(), k -> new HashMap<>());
            List<double[]> vectors = new ArrayList<>(res.values());
            vectors.add(incoming);
            double[][] cov = crossRequestCovariance(vectors);
            double fullRisk = risk(cov, false);
            double varRisk = risk(cov, true);
            // Every mode except the ensemble ablations estimates the temporal request portfolio.
            if (!mode.equals("cov") && !mode.equals("var") && !mode.equals("mean") && !mode.equals("riskfree"))
                fullRisk = temporalRequestRisk(res.keySet(), load, request);
            double delay = load.predictedDelaySeconds(Math.max(1, request.getPredictedOutputTokens()));
            double pressure = projectedKv(load, request);
            double usedRisk = riskForMode(fullRisk, varRisk);
            if (res.size() < minResidents) usedRisk = 0;
            double score;
            if (res.size() + 1 < minSamples) {
                score = load.pendingWorkSeconds() + 1e-6 * load.replicaId();
                fallback = "cold_start";
            } else {
                double d = Double.isNaN(delay) ? load.pendingWorkSeconds() : delay;
                // Throughput-style return, the analogue of Silva Filho's utilization return.
                double ret = Math.max(1, request.getPredictedOutputTokens()) / (d + 1.0);
                switch (mode) {
                    case "marginal": {
                        double before = existingRisk(load.replicaId());
                        score = d + gamma * pressure + lambda * riskScale * Math.max(0, usedRisk - before);
                        break;
                    }
                    case "relative": {
                        double before = existingRisk(load.replicaId());
                        score = d + gamma * pressure
                                + lambda * riskScale * Math.max(0, (usedRisk - before) / (before + 1e-6));
                        break;
                    }
                    case "chance":
                        score = d + gamma * pressure + lambda * riskScale * chancePenalty(res.keySet(), load, request);
                        break;
                    case "util":
                        score = -ret + lambda * riskScale * usedRisk;
                        break;
                    case "riskonly":
                        score = lambda * riskScale * usedRisk + gamma * pressure;
                        break;
                    case "gate": case "utilgate": {
                        double riskBefore = existingRisk(load.replicaId());
                        boolean improvesRisk = fullRisk <= riskBefore * (1 - minRiskDec) || riskBefore <= 0;
                        if (!improvesRisk) {
                            score = Double.POSITIVE_INFINITY;
                            fallback = "gate_rejected";
                            break;
                        }
                        score = mode.equals("gate")
                                ? d + gamma * pressure + lambda * riskScale * usedRisk
                                : -ret + lambda * riskScale * usedRisk;
                        break;
                    }
                    default:
                        score = d + gamma * pressure + lambda * riskScale * usedRisk;
                }
                fallback = score == Double.POSITIVE_INFINITY ? "gate_rejected" : "";
            }
            if (score == Double.POSITIVE_INFINITY && bestScore == Double.POSITIVE_INFINITY) {
                // No host passed the gate: fall back to least pending work, recorded explicitly.
                double fb = load.pendingWorkSeconds() + 1e-6 * load.replicaId();
                if (fb < bestScore) { bestScore = fb; best = load.replicaId(); bestDemand = incoming;
                    bestFull = fullRisk; bestVar = varRisk; bestTier = load.tier();
                    bestResidents = res.size() + 1; fallback = "gate_fallback"; }
                continue;
            }
            if (score < bestScore) {
                bestScore = score; best = load.replicaId(); bestDemand = incoming;
                bestFull = fullRisk; bestVar = varRisk;
                bestTier = load.tier(); bestResidents = res.size() + 1;
                covDecomposition = mode.equals("cova")
                        ? decomposition(res.keySet(), load, request) : new double[3];
            }
        }
        // Only the selected host receives an actual observation.
        Map<Long, double[]> chosenResidents = residents.computeIfAbsent(best, k -> new HashMap<>());
        chosenResidents.put(request.getRequestId(), incoming.clone());
        OnlineStatistics hist = history.computeIfAbsent(best, k -> OnlineStatistics.welford(3));
        if (!observed.contains(request.getRequestId())) {
            hist.update(aggregate(chosenResidents.values()));
            observed.add(request.getRequestId());
        }
        writeLog(request, ids.toString(), candidates.size(), bestResidents, bestDemand,
                bestFull, bestVar, bestScore, best, bestTier, fallback, System.nanoTime() - start);
        return best;
    }

    private double riskForMode(double full, double varianceOnly) {
        switch (mode) {
            case "riskfree": case "mean": return 0.0;
            case "var": return varianceOnly;
            case "cova": case "cov": default: return full;
        }
    }

    /**
     * Formulation A risk of the portfolio that would result from placing the request:
     * w^T Cov(D_h + x_hat_r) w. The incoming request is projected onto the same slot grid from its
     * profile known at arrival (prompt, output, tool rounds, tool-result size, tool latency), so no
     * future observation is used. Resident aggregate demand is zero-extended beyond a resident's
     * last recorded slot, which is correct because a finished request consumes nothing. The
     * projected covariance therefore contains the cross terms Cov(D_h, x_hat_r), which are exactly
     * the marginal-risk terms that scoring the existing portfolio alone would omit.
     */
    private double temporalRequestRisk(java.util.Collection<Long> residentIds, ReplicaLoad load,
            InferenceRequest request) {
        double[][] aggregate = projectedAggregate(residentIds, load, request);
        if (aggregate == null || aggregate.length < 2) return 0;
        return risk(populationCovariance(aggregate), false);
    }

    /**
     * Cantelli upper bound on the probability that projected aggregate KV exceeds capacity:
     * P(K >= cap) <= sigma^2 / (sigma^2 + (cap - mu)^2). Uses the projected aggregate series only.
     */
    private double chancePenalty(java.util.Collection<Long> residentIds, ReplicaLoad load,
            InferenceRequest request) {
        double[][] agg = projectedAggregate(residentIds, load, request);
        if (agg == null || agg.length < 2) return 0;
        double mu = 0;
        for (double[] row : agg) mu += row[1] / agg.length;
        if (mu >= 1.0) return 1.0;
        double var = 0;
        for (double[] row : agg) var += Math.pow(row[1] - mu, 2) / (agg.length - 1);
        if (var <= 0) return 0;
        return var / (var + Math.pow(1.0 - mu, 2));
    }

    /** Returns [total, individual, cross] risk for logging. */
    private double[] decomposition(java.util.Collection<Long> residentIds, ReplicaLoad load,
            InferenceRequest request) {
        double[][] aggregate = projectedAggregate(residentIds, load, request);
        if (aggregate == null || aggregate.length < 2) return new double[]{0, 0, 0};
        double total = risk(populationCovariance(aggregate), false);
        double individual = 0;
        for (Long id : residentIds) {
            Map<Long, double[]> s = DemandLedger.get().seriesOf(id);
            if (s == null || s.size() < 2) continue;
            double[][] rows = new double[s.size()][3];
            int i = 0;
            for (double[] v : s.values()) {
                rows[i][0] = v[0] / horizon; rows[i][1] = v[1]; rows[i][2] = v[2];
                i++;
            }
            individual += risk(populationCovariance(rows), false);
        }
        // The incoming request's own projected variance belongs to the individual part,
        // otherwise it is misattributed to the cross term.
        Map<Long, double[]> projected = projectIncoming(load, request);
        if (projected != null && projected.size() >= 2) {
            double[][] rows = new double[projected.size()][3];
            int i = 0;
            for (double[] v : projected.values()) {
                rows[i][0] = v[0]; rows[i][1] = v[1]; i++;
            }
            individual += risk(populationCovariance(rows), false);
        }
        return new double[]{total, individual, total - individual};
    }

    /**
     * Builds the slot-aligned aggregate of resident demand plus the projected incoming request.
     * Returns null when no resident series exists.
     */
    private double[][] projectedAggregate(java.util.Collection<Long> residentIds, ReplicaLoad load,
            InferenceRequest request) {
        Map<Long, Map<Long, double[]>> series = new HashMap<>();
        java.util.TreeSet<Long> slots = new java.util.TreeSet<>();
        for (Long id : residentIds) {
            Map<Long, double[]> s = DemandLedger.get().seriesOf(id);
            if (s == null || s.isEmpty()) continue;
            series.put(id, s);
            slots.addAll(s.keySet());
        }
        Map<Long, double[]> projected = projectIncoming(load, request);
        if (projected != null) slots.addAll(projected.keySet());
        if (slots.isEmpty()) return null;
        double[][] aggregate = new double[slots.size()][3];
        int i = 0;
        for (Long slot : slots) {
            for (Map<Long, double[]> s : series.values()) {
                double[] v = s.get(slot);
                if (v == null) continue;
                aggregate[i][0] += v[0] / horizon;
                aggregate[i][1] += v[1];
                aggregate[i][2] += v[2];
            }
            if (projected != null) {
                double[] v = projected.get(slot);
                if (v != null) {
                    aggregate[i][0] += v[0];
                    aggregate[i][1] += v[1];
                }
            }
            i++;
        }
        return aggregate;
    }

    /** Feasibility filter that uses the same predicted profile as the policy score. */
    private List<ReplicaLoad> predictedCandidates(List<ReplicaLoad> loads, InferenceRequest request) {
        int needed = predictedFinalContext(loads.get(0), request);
        List<ReplicaLoad> out = new ArrayList<>();
        for (ReplicaLoad l : loads)
            if (l.canHoldContext(needed)) out.add(l);
        out.sort(Comparator.comparingInt(ReplicaLoad::replicaId));
        return out;
    }

    /** Final context under the configured prediction mode (not the simulator-known profile). */
    private int predictedFinalContext(ReplicaLoad load, InferenceRequest request) {
        Map<Long, double[]> projected = projectIncoming(load, request);
        if (projected == null || projected.isEmpty())
            return request.getInputTokens() + request.getPredictedOutputTokens();
        double kvFraction = 0;
        for (double[] v : projected.values()) kvFraction = Math.max(kvFraction, v[1]);
        int capacity = Math.max(1, load.totalCacheTokens());
        return (int) Math.min(capacity, Math.round(kvFraction * capacity));
    }

    /**
     * Projects the incoming request's demand over its expected lifetime slots. Compute is the
     * predicted prefill plus output decode, spread over the horizon fraction; KV ramps from zero to
     * the projected final context fraction, with the tool-result share added at expected tool
     * returns. Only request metadata and the load snapshot are read.
     */
    private Map<Long, double[]> projectIncoming(ReplicaLoad load, InferenceRequest request) {
        double slot = DemandLedger.get().slotSeconds();
        double decode = load.decodeSecondsPerToken();
        if (Double.isNaN(decode) || decode <= 0) decode = 0.02;
        double prefill = load.requestPrefillSeconds();
        if (Double.isNaN(prefill) || prefill < 0) prefill = 0.05;
        int output = Math.max(1, request.getPredictedOutputTokens());
        // Oracle: the simulator set the profile at arrival. History: running mean of completed
        // requests, causal. None: assume no tool work beyond the prompt and output.
        int tools;
        double toolLatency;
        if (prediction.equals("oracle")) {
            tools = Math.max(0, request.getTotalToolCalls());
            toolLatency = Math.max(0, request.getToolLatencySeconds());
        } else if (prediction.equals("history") && histCount > 0) {
            tools = (int) Math.round(histCalls / histCount);
            toolLatency = histLatency / histCount;
        } else {
            tools = 0;
            toolLatency = 0;
        }
        if (predError > 0) {
            // Deterministic per-request perturbation: identical for every policy, independent
            // of the random stream. The sign and magnitude depend only on the request id.
            long h = request.getRequestId() * 2654435761L;
            double u = ((h >>> 33) & 1L) == 0 ? -1 : 1;
            tools = (int) Math.max(0, Math.round(tools * (1 + predError * u)));
        }
        double service = prefill + output * decode + tools * toolLatency;
        int slots = Math.max(2, (int) Math.ceil(service / slot) + 1);
        double projectedContext;
        if (prediction.equals("oracle")) {
            projectedContext = request.finalContextTokens(true);
        } else {
            projectedContext = request.getInputTokens() + output;
            if (prediction.equals("history") && histCount > 0)
                projectedContext += tools * (histResult / histCount);
        }
        double finalKv = load.totalCacheTokens() > 0
                ? Math.min(1.0, projectedContext / load.totalCacheTokens()) : 1.0;
        double totalCompute = (prefill * (1 + tools)
                + output * decode) / horizon;
        Map<Long, double[]> out = new HashMap<>();
        long start = DemandLedger.get().slotOf(request.getArrivalTime());
        for (int i = 0; i < slots; i++) {
            double kv = finalKv * Math.min(1.0, (double) (i + 1) / slots);
            out.put(start + i, new double[]{totalCompute / slots, kv});
        }
        return out;
    }

    private static double[][] populationCovariance(double[][] rows) {
        int n = rows.length;
        double[][] c = new double[3][3];
        if (n < 2) return c;
        double[] mu = new double[3];
        for (double[] v : rows) for (int i = 0; i < 3; i++) mu[i] += v[i] / n;
        for (double[] v : rows)
            for (int i = 0; i < 3; i++)
                for (int j = 0; j < 3; j++)
                    c[i][j] += (v[i] - mu[i]) * (v[j] - mu[j]) / (n - 1);
        return c;
    }

    /** Phase-informed demand vector: prefill bursts scale with tool calls, tool wait adds no compute. */
    private double[] demand(ReplicaLoad load, InferenceRequest request) {
        int tools = Math.max(0, request.getTotalToolCalls());
        double prefill = load.requestPrefillSeconds();
        if (Double.isNaN(prefill)) prefill = request.getInputTokens() / 1000.0;
        double decode = load.decodeSecondsPerToken();
        if (Double.isNaN(decode)) decode = 0.02;
        double compute = (prefill * (1 + tools) + request.getPredictedOutputTokens() * decode) / horizon;
        double kv = projectedKv(load, request);
        double net = load.accessSeconds() / netNorm;
        return new double[]{Math.max(0, compute), Math.max(0, Math.min(1, kv)), Math.max(0, net)};
    }

    private double projectedKv(ReplicaLoad load, InferenceRequest request) {
        if (load.totalCacheTokens() <= 0) return 1.0;
        int used = load.totalCacheTokens() - load.freeCacheTokens();
        return Math.min(1.0, (double) (used + request.finalContextTokens(true)) / load.totalCacheTokens());
    }

    /** Cross-request covariance of resident demand vectors with shrinkage regularization. */
    private double[][] crossRequestCovariance(List<double[]> vectors) {
        int n = vectors.size();
        double[][] c = new double[3][3];
        if (n < 2) return c;
        double[] mu = new double[3];
        for (double[] v : vectors) for (int i = 0; i < 3; i++) mu[i] += v[i] / n;
        for (double[] v : vectors)
            for (int i = 0; i < 3; i++)
                for (int j = 0; j < 3; j++)
                    c[i][j] += (v[i] - mu[i]) * (v[j] - mu[j]) / (n - 1);
        // Shrinkage towards the diagonal keeps small-sample covariance well conditioned.
        for (int i = 0; i < 3; i++)
            for (int j = 0; j < 3; j++)
                c[i][j] = (i == j) ? c[i][j] : (1 - shrinkage) * c[i][j];
        return c;
    }

    private double risk(double[][] cov, boolean diagonalOnly) {
        double r = 0;
        for (int i = 0; i < 3; i++)
            for (int j = 0; j < 3; j++)
                if (!diagonalOnly || i == j) r += weights[i] * cov[i][j] * weights[j];
        return Math.max(0, r);
    }

    private static double[] aggregate(Iterable<double[]> vectors) {
        double[] out = new double[3];
        for (double[] v : vectors) for (int i = 0; i < 3; i++) out[i] += v[i];
        return out;
    }

    private void writeLog(InferenceRequest r, String cand, int feasible, int res, double[] d,
                          double full, double var, double score, int chosen, String tier,
                          String fallback, long ns) {
        if (log == null) return;
        try {
            log.write(r.getRequestId() + "," + fmt(r.getArrivalTime()) + "," + mode + "," + cand + ","
                    + feasible + "," + res + "," + fmt(d[0]) + "," + fmt(d[1]) + "," + fmt(d[2]) + ","
                    + fmt(full) + "," + fmt(var) + "," + fmt(score) + "," + chosen + ","
                    + tier + "," + fallback + "," + ns + ","
                    + fmt(covDecomposition[1]) + "," + fmt(covDecomposition[2]) + "\n");
            log.flush();
        } catch (IOException ignored) {}
    }

    private static String fmt(double v) {
        return Double.isNaN(v) ? "" : String.format(Locale.ROOT, "%.6f", v);
    }

    /** Registers a resident without routing, for tests that build a portfolio directly. */
    void placeResident(int replicaId, long requestId) {
        residents.computeIfAbsent(replicaId, k -> new HashMap<>()).put(requestId, new double[3]);
    }

    /** Existing-portfolio risk over resident series only, for tests. */
    double existingRisk(int replicaId) {
        Map<Long, double[]> res = residents.getOrDefault(replicaId, new HashMap<>());
        if (res.size() < 1) return 0;
        java.util.TreeSet<Long> slots = new java.util.TreeSet<>();
        Map<Long, Map<Long, double[]>> series = new HashMap<>();
        for (Map.Entry<Long, double[]> e : res.entrySet()) {
            Map<Long, double[]> s = DemandLedger.get().seriesOf(e.getKey());
            if (s == null || s.isEmpty()) continue;
            series.put(e.getKey(), s); slots.addAll(s.keySet());
        }
        if (series.isEmpty() || slots.size() < 2) return 0;
        double[][] agg = new double[slots.size()][3];
        int i = 0;
        for (Long slot : slots) {
            for (Map<Long, double[]> s : series.values()) {
                double[] v = s.get(slot);
                if (v == null) continue;
                agg[i][0] += v[0] / horizon; agg[i][1] += v[1]; agg[i][2] += v[2];
            }
            i++;
        }
        return risk(populationCovariance(agg), false);
    }

    /** Projected risk if the request were placed on the load, for tests. */
    double projectedRisk(ReplicaLoad load, InferenceRequest request) {
        Map<Long, double[]> res = residents.getOrDefault(load.replicaId(), new HashMap<>());
        return temporalRequestRisk(res.keySet(), load, request);
    }

    /** Diagnostics for tests. */
    public long samplesOf(int replicaId) {
        OnlineStatistics s = history.get(replicaId);
        return s == null ? 0 : s.count();
    }
    public int residentsOf(int replicaId) {
        Map<Long, double[]> r = residents.get(replicaId);
        return r == null ? 0 : r.size();
    }
    public double riskOfHost(int replicaId) {
        Map<Long, double[]> r = residents.get(replicaId);
        if (r == null || r.size() < 2) return 0;
        return risk(crossRequestCovariance(new ArrayList<>(r.values())), false);
    }
    public List<ReplicaLoad> candidatesForTest(List<ReplicaLoad> loads, InferenceRequest request) {
        return feasibleCandidates(loads, request);
    }
}
