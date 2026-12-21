/**
 *     Docket: a discrete-event simulator for generative AI inference serving.
 *
 *     This file is part of Docket.
 *
 *     Docket is free software: you can redistribute it and/or modify
 *     it under the terms of the GNU General Public License as published by
 *     the Free Software Foundation, either version 3 of the License, or
 *     (at your option) any later version.
 */
package com.mechalikh.docket.policy;

import java.util.Arrays;

/**
 * Online mean and covariance of a small resource-demand vector.
 * <p>
 * Implements Welford incremental updates so no history is stored. A sliding-window mode and an
 * exponentially weighted mode are also provided for sensitivity analysis. All updates consume only
 * the sample passed at the time of the call, so a policy using this class never observes a future
 * value. The vector dimension is fixed at construction.
 */
public final class OnlineStatistics {

    /** Update mode. */
    public enum Mode { WELFORD, WINDOW, EWMA }

    private final int dimension;
    private final Mode mode;
    private final int windowSize;
    private final double alpha;
    private final java.util.ArrayDeque<double[]> window;

    private long count;
    private final double[] mean;
    private final double[][] covariance;
    private final double[] delta;
    private final double[] delta2;

    public OnlineStatistics(int dimension, Mode mode, int windowSize, double alpha) {
        if (dimension < 1)
            throw new IllegalArgumentException("dimension must be positive");
        if (mode == null)
            throw new IllegalArgumentException("mode is required");
        if (windowSize < 2 && mode == Mode.WINDOW)
            throw new IllegalArgumentException("window size must be at least 2");
        if (!(alpha > 0 && alpha <= 1) && mode == Mode.EWMA)
            throw new IllegalArgumentException("alpha must be in (0,1]");
        this.dimension = dimension;
        this.mode = mode;
        this.windowSize = windowSize;
        this.alpha = alpha;
        this.window = new java.util.ArrayDeque<>();
        this.mean = new double[dimension];
        this.covariance = new double[dimension][dimension];
        this.delta = new double[dimension];
        this.delta2 = new double[dimension];
        this.count = 0;
    }

    public static OnlineStatistics welford(int dimension) {
        return new OnlineStatistics(dimension, Mode.WELFORD, 0, 0);
    }

    public void reset() {
        count = 0;
        Arrays.fill(mean, 0);
        for (double[] row : covariance)
            Arrays.fill(row, 0);
        window.clear();
    }

    /** Adds one observation. */
    public void update(double[] sample) {
        if (sample == null || sample.length != dimension)
            throw new IllegalArgumentException("sample must have length " + dimension);
        if (mode == Mode.WINDOW) {
            window.addLast(sample.clone());
            if (window.size() > windowSize)
                window.removeFirst();
            recomputeFromWindow();
            return;
        }
        if (mode == Mode.EWMA) {
            for (int i = 0; i < dimension; i++) {
                double d = sample[i] - mean[i];
                mean[i] = mean[i] + alpha * d;
                delta[i] = d;
            }
            for (int i = 0; i < dimension; i++)
                for (int j = 0; j < dimension; j++)
                    covariance[i][j] = (1 - alpha) * covariance[i][j]
                            + alpha * delta[i] * (sample[j] - mean[j]);
            count++;
            return;
        }
        count++;
        for (int i = 0; i < dimension; i++) {
            delta[i] = sample[i] - mean[i];
            mean[i] = mean[i] + delta[i] / count;
            delta2[i] = sample[i] - mean[i];
        }
        double scale = count > 1 ? 1.0 / (count - 1) : 0.0;
        for (int i = 0; i < dimension; i++)
            for (int j = 0; j < dimension; j++)
                covariance[i][j] = covariance[i][j] + scale * delta[i] * delta2[j];
    }

    private void recomputeFromWindow() {
        int n = window.size();
        count = n;
        Arrays.fill(mean, 0);
        for (double[] s : window)
            for (int i = 0; i < dimension; i++)
                mean[i] += s[i] / n;
        for (double[] row : covariance)
            Arrays.fill(row, 0);
        if (n < 2)
            return;
        for (double[] s : window)
            for (int i = 0; i < dimension; i++)
                for (int j = 0; j < dimension; j++)
                    covariance[i][j] += (s[i] - mean[i]) * (s[j] - mean[j]) / (n - 1);
    }

    public long count() { return count; }
    public double[] mean() { return mean.clone(); }
    public double[][] covariance() {
        double[][] out = new double[dimension][dimension];
        for (int i = 0; i < dimension; i++)
            out[i] = covariance[i].clone();
        return out;
    }

    /** w^T Cov w with the supplied weights. */
    public double risk(double[] weights) {
        if (weights == null || weights.length != dimension)
            throw new IllegalArgumentException("weights must have length " + dimension);
        if (count < 2)
            return 0.0;
        double total = 0;
        for (int i = 0; i < dimension; i++)
            for (int j = 0; j < dimension; j++)
                total += weights[i] * covariance[i][j] * weights[j];
        return Math.max(0, total);
    }
}
