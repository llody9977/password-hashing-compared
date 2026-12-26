# What did the tests show?

**Argon2id took less elapsed time, CPU time and peak process memory than scrypt in the two selected demo profiles on this machine.** The result depends on the settings and the software build. The benchmark measures the cost of a successful check. It cannot tell you which algorithm is more secure.

![Median elapsed time for four verification profiles on two Windows builds](verification-time.svg)

## What changed?

- **Same hardware, different software.** With identical scrypt parameters, the median changed from 1,983.9 ms to 499.5 ms between builds. The equivalent Argon2id medians were 76.5 ms and 74.4 ms. Both Python and OpenSSL changed. The experiment does not isolate the cause.
- **Same algorithm, different settings.** In build B, switching scrypt from `N=131072, p=1` to `N=65536, p=2` lowered peak process memory from 159.42 to 95.41 MiB. Median time changed from 499.47 to 469.05 ms. Halving the main memory area did not halve the work.
- **Same approximate memory budget.** In build B the two 64 MiB profiles both peaked near 95 MiB including Python. The median times were 74.43 ms and 469.05 ms. Matching a memory budget alone does not match computational cost or establish equivalent protection.

## Measured verification costs

### A · Python 3.12.14 with OpenSSL 3.5.8

| Successful check | Median elapsed | P95 elapsed | Mean CPU time | Peak process memory |
| --- | ---: | ---: | ---: | ---: |
| Argon2id · 64 MiB, t=3, p=4 | 76.53 ms | 89.79 ms | 169.79 ms | 96.44 MiB |
| scrypt · N=131072, r=8, p=1 | 1983.85 ms | 2122.88 ms | 1952.08 ms | 160.04 MiB |
| Argon2id · 19 MiB, t=2, p=1 | 33.01 ms | 40.60 ms | 30.73 ms | 51.25 MiB |
| scrypt · N=65536, r=8, p=2 | 2013.06 ms | 2092.41 ms | 1990.63 ms | 96.06 MiB |

[Raw measurements](windows-benchmark.json) · [Test log](windows-tests.txt)

### B · Python 3.12.10 with OpenSSL 3.0.16

| Successful check | Median elapsed | P95 elapsed | Mean CPU time | Peak process memory |
| --- | ---: | ---: | ---: | ---: |
| Argon2id · 64 MiB, t=3, p=4 | 74.43 ms | 86.80 ms | 169.27 ms | 95.46 MiB |
| scrypt · N=131072, r=8, p=1 | 499.47 ms | 531.45 ms | 490.63 ms | 159.42 MiB |
| Argon2id · 19 MiB, t=2, p=1 | 32.66 ms | 42.12 ms | 32.81 ms | 50.33 MiB |
| scrypt · N=65536, r=8, p=2 | 469.05 ms | 513.30 ms | 464.58 ms | 95.41 MiB |

[Raw measurements](windows-psf-benchmark.json) · [Test log](windows-psf-tests.txt)

## What about a normal salt?

A salt is random input. Its only required input here is a byte count. A separate teaching control computes one salted SHA-256 digest with a pre-generated salt. Neither control verifies a stored password. These short operations use **microseconds**. The verification tables above use **milliseconds**.

| Build | Operation | Median | P95 | Mean CPU time | Peak process memory |
| --- | --- | ---: | ---: | ---: | ---: |
| A | Generate 16 random bytes | 0.231 µs | 0.316 µs | 0.234 µs | 32.71 MiB |
| A | One salted SHA-256 digest | 1.412 µs | 1.680 µs | 1.302 µs | 32.84 MiB |
| B | Generate 16 random bytes | 0.127 µs | 0.241 µs | 0.182 µs | 32.36 MiB |
| B | One salted SHA-256 digest | 0.682 µs | 1.158 µs | 0.729 µs | 32.35 MiB |

A fast digest has no adjustable memory and time settings for password storage. See [OWASP's guidance](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html#password-hashing-algorithms) and the [salt example](../contrast.py).

## How to reproduce the measurements

[Set up the environment](../docs/run.md) and run `python benchmark.py --json`. The checked-in runs used the defaults, equivalent to `--samples 10 --rounds 3`. The programs use no user credentials.

| Detail | Recorded setup |
| --- | --- |
| Date | 26 December 2026 UTC |
| Hardware | One Windows x64 computer, Intel Core Ultra 9 185H, 22 logical CPUs |
| Build A | Bundled CPython 3.12.14, OpenSSL 3.5.8 |
| Build B | [Python Software Foundation Windows embeddable CPython 3.12.10](https://www.python.org/downloads/release/python-31210/), OpenSSL 3.0.16, used only for a second measurement |
| Shared dependencies | argon2-cffi 25.1.0 and argon2-cffi-bindings 26.2.0 from the same verified Windows wheels |
| Inputs | Identical 32-byte synthetic input, fresh 16-byte salt per stored record, 32-byte result |
| Sampling | Three fresh worker processes per profile, two warm-ups per worker, ten timed samples per worker, rotated order, one check at a time |
| Controls | Each timed sample averages 20,000 calls to reduce timer noise. The control percentiles describe averages of batches. |

Each worker prepares its own record outside the timed section. Argon2id uses the library's `verify` on the complete encoded record. The scrypt verification includes loading a known profile, deriving the output and comparing the bytes. The only input being checked is the known-correct synthetic value. Record creation, network calls, disk access and database work are outside the timed checks.

- **Median elapsed** is the middle wall-clock duration from [`perf_counter_ns`](https://docs.python.org/3.12/library/time.html#time.perf_counter_ns). **P95** is the nearest-rank 95th percentile, the 29th of 30 sorted samples here. Thirty observations give a small descriptive sample.
- **Mean CPU time** divides the accumulated [process CPU time](https://docs.python.org/3.12/library/time.html#time.process_time_ns) by the operation count. The CPU clock adds work across threads, so four lanes can consume more CPU time than the wall clock shows. The timer resolution limits precision for short operations.
- **Peak process memory** is the highest [Windows working set](https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-process_memory_counters) among the workers for a case, including Python, loaded libraries, setup and warm-ups. The 32 MiB visible for the controls is largely process overhead. Algorithm working memory is described [separately](../docs/implementation.md).
- **Scope** covers one computer and two sequential runs. Other programs, power management, processor scheduling, library builds and configuration can change the outcome. Run the benchmark under the intended deployment conditions before selecting a profile. Concurrent requests, throughput, energy and production capacity were not measured.

Run `python results/chart.py` from the repository root to recompute all twelve summaries from the raw samples, check the configuration matches, and regenerate the SVG with the Python standard library.

## Functional results and Docker build

| Environment | Result | Evidence |
| --- | --- | --- |
| Windows A | 11 of 11 passed | [Tests](windows-tests.txt) · [Demo](windows-demo.txt) |
| Windows B | 11 of 11 passed | [Tests](windows-psf-tests.txt) |
| Docker Engine 29.10.2 · Linux amd64 · Python 3.12.16 | Image built, 11 of 11 passed | [Build log and source checksums](docker-build.txt) · [Tests](docker-tests.txt) · [Demo](docker-demo.txt) |

The Docker run used the repository's [Dockerfile](../Dockerfile) and [offline build option](../docs/run.md#offline-build-option) in a disposable, software-emulated Linux guest. The static Docker engine used its legacy build backend because the guest had no Buildx plug-in. On a normal Docker installation use the default builder. The verified amd64 base and wheel files were preloaded. The build log includes a pip warning during the image build. The resulting image runs as UID 65532.

The demo and tests ran from the built image with networking off, a read-only root filesystem, all capabilities dropped and no host source mounts. The logs omit image download progress and terminal color codes. Emulated test durations are excluded from the performance comparison.

[Return to the project](../README.md) · [Benchmark code](../benchmark.py) · [Standards](../docs/standards.md)
