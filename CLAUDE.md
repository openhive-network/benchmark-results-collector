# CLAUDE.md - Benchmark Results Collector

## Project Overview

Python benchmark data collection and analysis system for the Hive ecosystem. Collects performance metrics from benchmark logs across different projects and stores them in PostgreSQL for Grafana visualization.

**Three Benchmark Modes:**
- **Mode 1**: Hivemind server request processing times (JSON RPC calls)
- **Mode 2**: Hivemind sync log analysis (block synchronization metrics)
- **Mode 3**: Hived/HAF replay benchmark metrics (JSON with memory/CPU)

## Tech Stack

- **Language**: Python 3.8+
- **Database**: PostgreSQL with async driver (aiopg)
- **ORM**: SQLAlchemy 1.4.27 (async)
- **Testing**: pytest + pytest-postgresql for database fixtures
- **Linting**: pylint 2.12.2, black 22.3.0
- **Container**: Docker (Ubuntu 20.04 base)

## Directory Structure

```
benchmark_results_collector/       # Main package
├── collect_benchmark_results.py   # Entry point CLI script
├── insert_benchmarks_from_folder.py  # Bulk insert utility
├── post_grafana_annotations.py    # Grafana integration
├── send_alerts.py                 # Alert generation (email/RocketChat)
└── private/                       # Internal modules
    ├── common.py                  # DbData dataclass, utilities
    ├── db_adapter.py              # Async PostgreSQL wrapper
    ├── logger.py                  # Logging configuration
    ├── server_log_mode.py         # Mode 1 parser
    ├── sync_log_mode.py           # Mode 2 parser
    ├── replay_benchmark_mode.py   # Mode 3 parser
    └── smtp_adapter.py            # Email configuration

db/                                # Database artifacts
├── db-schema.sql                  # PostgreSQL schema
└── *.sql                          # Utility queries

scripts/ci/collect.sh              # CI dispatcher script
tests/                             # pytest test suite
```

## Development Commands

```bash
# Install in development mode
pip install -e .

# Run tests (requires PostgreSQL)
pytest tests/ --bearer-token=$GRAFANA_BEARER_TOKEN --junitxml=report.xml

# Lint
find . -type f -name "*.py" | xargs pylint

# Format check
black . --check

# Format code
black . --line-length=120 --skip-string-normalization
```

**Manual execution example:**
```bash
python3 benchmark_results_collector/collect_benchmark_results.py \
  -m 1 -j 1234 -f request_process_times.log \
  -db postgresql://user:pass@localhost:5432/results \
  --desc "Test run" --exec-env-desc "branch=master" \
  --server-name localhost --app-version 1.0 \
  --testsuite-version commit_sha=abc123
```

## Key Files

| File | Purpose |
|------|---------|
| `benchmark_results_collector/collect_benchmark_results.py` | Main CLI entry point |
| `benchmark_results_collector/private/db_adapter.py` | Async PostgreSQL wrapper |
| `benchmark_results_collector/private/common.py` | DbData class and utilities |
| `db/db-schema.sql` | PostgreSQL schema definition |
| `scripts/ci/collect.sh` | CI dispatcher (respects SOURCE env var) |
| `pyproject.toml` | Black config, pytest config |
| `setup.cfg` | Package metadata, dependencies |

## Coding Conventions

- **Black formatting**: 120 char line length, skip string normalization
- **Type hints**: Extensive use of `from __future__ import annotations`
- **Dataclasses**: Used for structured data (DbData, SyncInfo, Measurement)
- **Async patterns**: All DB operations async via aiopg, uses `asyncio.run()`
- **Logging**: Centralized in `logger.py`, use `logging.getLogger('benchmark_results_collector')`
- **Hash-based deduplication**: SHA256 of (caller, method, params) identifies test cases

**Test patterns:**
- pytest fixtures with session/module/function scope
- pytest-postgresql for isolated DB per test
- `@pytest.mark.asyncio` for async tests

## CI/CD Notes

**GitLab Pipeline Stages:**
1. **test_and_code_analysis**: pytest + PostgreSQL, pylint, black (lint/format allow_failure)
2. **fetch**: Downloads artifacts from GitLab API or provided URL
3. **collect**: Runs `scripts/ci/collect.sh` based on SOURCE variable
4. **alert**: (commented out) Z-score checks and email/RocketChat alerts

**Key Environment Variables:**
- `BENCHMARK_STATSDB_*` (HOST, PORT, USER, PASS, NAME) - Database credentials
- `SOURCE` - "hivemind", "hived", or "haf"
- `JOB_ID` - Benchmark identifier
- `DESC`, `EXEC_ENV_DESC`, `SERVER_NAME`, `APP_VERSION`, `TESTSUITE_VERSION`

**Runner tag**: `benchmark-h6`

**Trigger conditions**: `CI_PIPELINE_SOURCE == "pipeline"` OR `URL` variable provided

## Database Schema

Three main tables:
- **benchmark_description**: Metadata (job_id, description, timestamp, server_name, etc.)
- **testcase**: Unique tests by SHA256 hash (caller, method, params, zscore_limit)
- **benchmark_values**: Measurements (benchmark_id, testcase_hash, value, unit)

View `benchmark_results_collector_merged` joins all tables for querying.
