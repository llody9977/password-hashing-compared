# Run the comparison locally

Start from the repository root. The programs create synthetic inputs. They do not read accounts, accept passwords from the command line or contact a service. No source code changes or environment secrets are required.

```sh
git clone https://github.com/llody9977/password-hashing-compared.git
cd password-hashing-compared
```

## Docker

Use a Linux container engine. Allow at least 512 MiB for the running container and additional resources for the build. The default build downloads a pinned Python image and Python wheels. Once built, the example and its tests can run offline.

```sh
docker build --tag password-hashing-compared:1.0.0 .
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges password-hashing-compared:1.0.0
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges password-hashing-compared:1.0.0 python -m unittest -v
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges password-hashing-compared:1.0.0 python benchmark.py
```

To keep the raw measurements in a file on the host, run the following in a POSIX shell or recent PowerShell. A read-only container can still emit JSON through standard output.

```sh
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges password-hashing-compared:1.0.0 python benchmark.py --json > local-benchmark.json
```

The [Dockerfile](../Dockerfile) uses a pinned Python 3.12.16 slim Bookworm image, verifies the [wheel hashes](../requirements.txt), runs `pip check` and sets the runtime user to UID 65532. The image tag is local to the build. No registry login is required to run the built image.

## Windows PowerShell

Install 64-bit CPython 3.12 with OpenSSL scrypt support. If `python` is the correct interpreter, use the commands below. With the Python launcher, `py -3.12` can be used on the first line.

```powershell
python -m venv .venv
$python = Join-Path $PWD '.venv\Scripts\python.exe'
& $python -m pip install --require-hashes --only-binary=:all: -r requirements.txt
& $python -m pip check
& $python -B demo.py
& $python -B -m unittest -v
& $python -B benchmark.py
```

To keep raw samples in UTF-8, use `& $python -B benchmark.py --json | Set-Content -Encoding utf8 local-benchmark.json`.

## Linux and macOS

Use 64-bit CPython 3.12 from a supported distribution. The lock file includes glibc Linux x86-64 and arm64 wheels, macOS arm64 wheels and Windows x64 wheels. On other platforms, the Linux container is the simplest route.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --require-hashes --only-binary=:all: -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python -B demo.py
.venv/bin/python -B -m unittest -v
.venv/bin/python -B benchmark.py
.venv/bin/python -B benchmark.py --json > local-benchmark.json
```

## What to expect

- The demo prints a redacted record layout. Fresh salts change the underlying records on every run.
- Both verifiers should accept the original input and reject the same bytes with one extra character. The test suite should end with `OK`.
- The benchmark prints six rows. Two are controls. Four are successful verification profiles. It can take several minutes. For a quick smoke test use `python benchmark.py --samples 3 --rounds 1`. Compare full results using the same sample and round counts.
- An OpenSSL memory-limit error means the selected settings need more memory than the environment allows. The example supplies a 256 MiB ceiling. Check available memory and platform support before changing any settings.
- If `hashlib.scrypt` is missing, use the provided container or a Python build with OpenSSL scrypt support. Never silently fall back to the teaching digest.

## Offline build option

Use a connected Linux machine or container matching the target architecture with CPython 3.12. Prepare the pinned base image and the platform-specific wheel files on that machine. Verify the image digest before exporting it.

```sh
docker pull python:3.12.16-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
docker tag python:3.12.16-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2 python:3.12.16-slim-bookworm
docker save -o local-python.tar python:3.12.16-slim-bookworm
python3.12 -m pip download --require-hashes --only-binary=:all: -r requirements.txt -d wheelhouse
```

Transfer the source tree, wheelhouse and base archive using a trusted method. Use a builder with access to the local Docker image store. The explicit image override points to the verified local tag and `PIP_NO_INDEX` disables package-index lookups.

```sh
docker load -i local-python.tar
docker build --network=none --build-arg PYTHON_IMAGE=python:3.12.16-slim-bookworm --build-arg PIP_NO_INDEX=1 -t password-hashing-compared:1.0.0 .
```

The [recorded build](../results/docker-build.txt) used this offline path on Linux amd64. The source tree excludes the downloaded wheels and base image from Git.

[Results and methodology](../results/README.md) · [Docker build reference](https://docs.docker.com/reference/cli/docker/buildx/build/) · [Docker run reference](https://docs.docker.com/reference/cli/docker/container/run/)
