import math


class USLModel:
    """Universal Scalability Law (USL) regression and forecasting.
    Formula: X(N) = (lambda * N) / (1 + sigma * (N - 1) + kappa * N * (N - 1))
    Where:
      sigma = contention coefficient (queueing on locks / shared serial resources)
      kappa = coherency coefficient (cross-talk / cache invalidation / distributed coordination)
    """

    def __init__(self, sigma: float = 0.02, kappa: float = 0.0005, lambda_scale: float = 2.5):
        self.sigma = max(0.0, sigma)
        self.kappa = max(0.0, kappa)
        self.lambda_scale = lambda_scale

    @classmethod
    def fit(cls, data_points: list[tuple[int, float]]) -> "USLModel":
        """Fit USL parameters sigma and kappa from (users, throughput_rps) measurements.
        Uses linearized ordinary least squares (no numpy needed)."""
        if len(data_points) < 3:
            return cls()

        # Sort by users
        points = sorted(data_points, key=lambda p: p[0])
        n1, x1 = points[0]
        if x1 <= 0:
            x1 = 1.0

        # Linearized regression:
        # Let y_i = (N_i / C_i) - 1, where C_i = X(N_i) / X(1)
        # regress y on x1_i = (N_i - 1) and x2_i = N_i * (N_i - 1)
        # y = sigma * x1 + kappa * x2
        xs1 = []
        xs2 = []
        ys = []

        for n, x in points[1:]:
            c = x / x1
            if c <= 0:
                continue
            y = (n / c) - 1.0
            x1_val = n - 1.0
            x2_val = n * (n - 1.0)
            xs1.append(x1_val)
            xs2.append(x2_val)
            ys.append(y)

        if not ys:
            return cls()

        # Standard 2-variable OLS without intercept (through origin):
        # [s11 s12] [sigma] = [sy1]
        # [s12 s22] [kappa]   [sy2]
        s11 = sum(a * a for a in xs1)
        s12 = sum(a * b for a, b in zip(xs1, xs2))
        s22 = sum(b * b for b in xs2)
        sy1 = sum(a * y for a, y in zip(xs1, ys))
        sy2 = sum(b * y for b, y in zip(xs2, ys))

        det = (s11 * s22) - (s12 * s12)
        if abs(det) > 1e-12:
            sigma = ((s22 * sy1) - (s12 * sy2)) / det
            kappa = ((-s12 * sy1) + (s11 * sy2)) / det
        else:
            sigma = 0.02
            kappa = 0.0005

        sigma = max(0.0001, min(0.3, sigma))
        kappa = max(0.00001, min(0.01, kappa))
        lambda_scale = x1 / n1 if n1 > 0 else 2.5

        return cls(sigma=sigma, kappa=kappa, lambda_scale=lambda_scale)

    def predict_throughput(self, users: int) -> float:
        """Predict throughput in req/s at given user concurrency."""
        if users <= 0:
            return 0.0
        n = float(users)
        denom = 1.0 + (self.sigma * (n - 1.0)) + (self.kappa * n * (n - 1.0))
        if denom <= 0:
            return 0.0
        return (self.lambda_scale * n) / denom

    def peak_users(self) -> int:
        """Calculate concurrency N* where throughput reaches absolute maximum."""
        if self.kappa <= 0:
            return 5000
        val = (1.0 - self.sigma) / self.kappa
        if val <= 0:
            return 100
        return int(math.sqrt(val))

    def predict_latency_ms(self, users: int, base_latency_ms: float = 200.0) -> float:
        """Little's law latency estimation in ms: R = N / X(N)."""
        throughput = self.predict_throughput(users)
        if throughput <= 0:
            return 9999.0
        calc_latency = (users / throughput) * 1000.0
        return max(base_latency_ms, calc_latency)

