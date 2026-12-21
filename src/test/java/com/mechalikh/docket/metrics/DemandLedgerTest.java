package com.mechalikh.docket.metrics;

import static org.junit.jupiter.api.Assertions.*;

import java.util.Map;

import org.junit.jupiter.api.Test;

/** Verifies that the ledger keeps one independent series per request. */
class DemandLedgerTest {

    @Test
    void concurrentRequestsKeepSeparateTrajectories() {
        DemandLedger.resetForRun();
        DemandLedger led = DemandLedger.get();
        // Two requests alive in the same slots with different KV and compute.
        for (int slot = 0; slot < 5; slot++) {
            led.recordKv(1, slot + 0.5, 100 * (slot + 1), 1000);
            led.recordKv(2, slot + 0.5, 500 - 80 * slot, 1000);
            led.recordCompute(1, slot + 0.5, 0.1);
            led.recordCompute(2, slot + 0.5, 0.3);
        }
        Map<Long, double[]> s1 = led.seriesOf(1);
        Map<Long, double[]> s2 = led.seriesOf(2);
        assertEquals(5, s1.size());
        assertEquals(5, s2.size());
        for (long slot = 0; slot < 5; slot++) {
            assertNotEquals(s1.get(slot)[1], s2.get(slot)[1], 1e-12,
                    "KV trajectories must differ per request in slot " + slot);
            assertEquals(0.1, s1.get(slot)[0], 1e-12);
            assertEquals(0.3, s2.get(slot)[0], 1e-12);
        }
        assertEquals(2, led.trackedIds().size());
    }

    @Test
    void resetClearsAllSeries() {
        DemandLedger.resetForRun();
        DemandLedger.get().recordKv(7, 1.0, 100, 1000);
        assertNotNull(DemandLedger.get().seriesOf(7));
        DemandLedger.resetForRun();
        assertNull(DemandLedger.get().seriesOf(7));
        assertTrue(DemandLedger.get().trackedIds().isEmpty());
    }
}
