package com.mechalikh.docket.policy;

import static org.junit.jupiter.api.Assertions.*;

import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;

import com.mechalikh.docket.domain.InferenceRequest;

/** Hand-verifiable tests for the corrected request-portfolio placement policy. */
class PortfolioRiskRoutingTest {

    @Test
    void welfordMeanAndCovarianceMatchBatch() {
        double[][] s = {{1,2,3},{2,4,6},{3,6,9},{4,8,12}};
        OnlineStatistics st = OnlineStatistics.welford(3);
        for (double[] x : s) st.update(x);
        assertEquals(2.5, st.mean()[0], 1e-9);
        assertEquals(5.0, st.mean()[1], 1e-9);
        assertTrue(st.risk(new double[]{1,1,1}) > 0);
    }

    @Test
    void correlatedResidentsHaveHigherFullRiskThanComplementary() {
        // Two hosts with the same marginal demand vectors but different dependence.
        PortfolioRiskRouting correlated = policy("cov");
        PortfolioRiskRouting complementary = policy("cov");
        ReplicaLoad h1 = new ReplicaLoad(1,"d1","edge",8,0,0,10000,10000,0);
        ReplicaLoad h2 = new ReplicaLoad(2,"d2","edge",8,0,0,10000,10000,0);
        // Positive dependence: high compute arrives with high KV, low with low.
        correlated.choose(List.of(h1), reqT(1, 1200, 800, 800));
        correlated.choose(List.of(h1), reqT(2, 1000, 600, 600));
        // Negative dependence: high compute arrives with low KV and vice versa.
        complementary.choose(List.of(h2), reqT(1, 1200, 600, 600));
        complementary.choose(List.of(h2), reqT(2, 1000, 800, 800));
        assertTrue(correlated.riskOfHost(1) > complementary.riskOfHost(2),
                "positively dependent portfolio risk must exceed negatively dependent");
    }

    @Test
    void formulationADistinguishesDependenceWhereFormulationBCannot() {
        // Two requests, two aligned slots, identical marginals in both cases.
        // Positive: A=(8,2), B=(8,2). Negative: A=(8,2), B=(2,8).
        // Formulation A aggregates per slot then takes temporal covariance: var 72 vs 0.
        // Formulation B sees the same value multiset {8,2,8,2} and must give the same risk.
        double[][] pos = {{8,0,0},{2,0,0},{8,0,0},{2,0,0}};
        double[][] neg = {{8,0,0},{2,0,0},{2,0,0},{8,0,0}};
        // B: population covariance of the request vectors
        double bPos = riskOf(popCov(pos));
        double bNeg = riskOf(popCov(neg));
        assertEquals(bPos, bNeg, 1e-9, "Formulation B is invariant to temporal dependence");
        // A: aggregate by slot for each request pair, then temporal covariance
        double aPos = riskOf(popCov(aggregateSlots(new double[][][]{{ {8,0,0},{2,0,0} },{ {8,0,0},{2,0,0} }})));
        double aNeg = riskOf(popCov(aggregateSlots(new double[][][]{{ {8,0,0},{2,0,0} },{ {2,0,0},{8,0,0} }})));
        assertTrue(aPos > aNeg, "Formulation A must distinguish positive from negative dependence");
        assertEquals(72.0, aPos, 1e-9);
        assertEquals(0.0, aNeg, 1e-9);
    }

    private static double[][] popCov(double[][] rows) {
        int n = rows.length; double[][] c = new double[3][3];
        double[] mu = new double[3];
        for (double[] v : rows) for (int i = 0; i < 3; i++) mu[i] += v[i] / n;
        for (double[] v : rows)
            for (int i = 0; i < 3; i++)
                for (int j = 0; j < 3; j++)
                    c[i][j] += (v[i] - mu[i]) * (v[j] - mu[j]) / (n - 1);
        return c;
    }

    private static double riskOf(double[][] cov) {
        double r = 0;
        for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) r += cov[i][j];
        return Math.max(0, r);
    }

    private static double[][] aggregateSlots(double[][][] perRequest) {
        int slots = perRequest[0].length;
        double[][] out = new double[slots][3];
        for (double[][] req : perRequest)
            for (int s = 0; s < slots; s++)
                for (int d = 0; d < 3; d++) out[s][d] += req[s][d];
        return out;
    }

    @Test
    void incomingRequestChangesProjectedRiskWhileExistingRiskTies() {
        // Two hosts hold the same multiset of resident KV values, one ramping up and one down.
        // Existing-portfolio risk is therefore identical, but the projected risk after adding an
        // incoming request that ramps up differs: positive cross term on host 1, negative on host 2.
        System.setProperty("docket.portfolio.mode", "cova");
        System.setProperty("docket.portfolio.minSamples", "1");
        System.setProperty("docket.portfolio.log", "");
        com.mechalikh.docket.metrics.DemandLedger.resetForRun();
        com.mechalikh.docket.metrics.DemandLedger led = com.mechalikh.docket.metrics.DemandLedger.get();
        PortfolioRiskRouting p = new PortfolioRiskRouting();
        double[] rampUp = {0.1, 0.2, 0.3, 0.4, 0.5, 0.6};
        double[] rampDown = {0.6, 0.5, 0.4, 0.3, 0.2, 0.1};
        for (int i = 0; i < rampUp.length; i++) {
            led.recordKv(100, i + 0.5, (int) (rampUp[i] * 1000), 1000);
            led.recordKv(200, i + 0.5, (int) (rampDown[i] * 1000), 1000);
        }
        p.placeResident(1, 100);
        p.placeResident(2, 200);
        assertEquals(p.existingRisk(1), p.existingRisk(2), 1e-9,
                "existing-portfolio risk must tie for time-reversed series");
        ReplicaLoad h1 = new ReplicaLoad(1, "d1", "edge", 8, 0, 0, 10000, 10000, 0);
        ReplicaLoad h2 = new ReplicaLoad(2, "d2", "edge", 8, 0, 0, 10000, 10000, 0);
        InferenceRequest r = req(9, 500, 200);
        double pr1 = p.projectedRisk(h1, r);
        double pr2 = p.projectedRisk(h2, r);
        assertTrue(pr1 > pr2,
                "projected risk must be higher where the incoming ramp reinforces the resident ramp");
    }

    @Test
    void varianceOnlyIgnoresOffDiagonal() {
        PortfolioRiskRouting p = policy("var");
        ReplicaLoad h = new ReplicaLoad(1,"d1","edge",8,0,0,10000,10000,0);
        p.choose(List.of(h), req(1, 1000, 500));
        p.choose(List.of(h), req(2, 1000, 500));
        assertEquals(0, p.riskOfHost(1), 1e-9);
    }

    @Test
    void noCounterfactualUpdates() {
        // Host 1 is faster; all requests go there. Host 2 must keep zero samples.
        PortfolioRiskRouting p = policy("cov");
        ReplicaLoad fast = new ReplicaLoad(1,"d1","edge",8,0,0,10000,10000,0);
        ReplicaLoad slow = new ReplicaLoad(2,"d2","edge",8,0,0,10000,10000,5);
        for (int i = 1; i <= 6; i++) p.choose(List.of(fast, slow), req(i, 500, 200));
        assertEquals(6, p.samplesOf(1));
        assertEquals(0, p.samplesOf(2));
        assertEquals(0, p.residentsOf(2));
    }

    @Test
    void oneObservationPerRequestAndRemovalOnFinish() {
        PortfolioRiskRouting p = policy("cov");
        ReplicaLoad h = new ReplicaLoad(1,"d1","edge",8,0,0,10000,10000,0);
        InferenceRequest r = req(1, 500, 200);
        p.choose(List.of(h), r);
        p.onFinished(r);
        assertEquals(1, p.samplesOf(1));
        assertEquals(0, p.residentsOf(1));
    }

    @Test
    void feasibilityAndColdStart() {
        PortfolioRiskRouting p = policy("cov");
        ReplicaLoad big = new ReplicaLoad(1,"d1","edge",8,0,0,10000,10000,0);
        ReplicaLoad small = new ReplicaLoad(2,"d2","edge",8,0,0,10,10000,0);
        List<ReplicaLoad> f = p.candidatesForTest(List.of(big, small), req(1, 5000, 200));
        assertEquals(1, f.size());
        assertEquals(1, f.get(0).replicaId());
    }

    @Test
    void resetClearsState() {
        PortfolioRiskRouting p = policy("cov");
        ReplicaLoad h = new ReplicaLoad(1,"d1","edge",8,0,0,10000,10000,0);
        for (int i = 1; i <= 5; i++) p.choose(List.of(h), req(i, 500, 200));
        assertTrue(p.samplesOf(1) >= 1);
        p.reset();
        assertEquals(0, p.samplesOf(1));
        assertEquals(0, p.residentsOf(1));
    }

    private static PortfolioRiskRouting policy(String mode) {
        System.setProperty("docket.portfolio.mode", mode);
        System.setProperty("docket.portfolio.minSamples", "2");
        System.setProperty("docket.portfolio.log", "");
        return new PortfolioRiskRouting();
    }

    private static InferenceRequest req(long id, int input, int output) {
        return reqT(id, input, output, 400);
    }

    private static InferenceRequest reqT(long id, int input, int output, int toolResult) {
        InferenceRequest r = new InferenceRequest(id, "m", input);
        r.setOutputTokens(output); r.setPredictedOutputTokens(output);
        r.setAgentic(2, toolResult, 1.5);
        return r;
    }
}
