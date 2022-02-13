from pathlib import Path
from typing import Final

MOCKED_DATA_DIRECTORY: Final[Path] = Path(__file__).parent / 'mock_data'

PATH_OF_INVALID_SERVER_LOGS: Final[Path] = MOCKED_DATA_DIRECTORY / 'server_log/sample_invalid.log'
PATH_OF_MIXED_SERVER_LOGS: Final[Path] = MOCKED_DATA_DIRECTORY / 'server_log/sample_mixed.log'
PATH_OF_MIXED_SYNC_LOGS: Final[Path] = MOCKED_DATA_DIRECTORY / 'sync_log/sample_mixed.log'
PATH_OF_SAMPLE_REPLAY_LOGS: Final[Path] = MOCKED_DATA_DIRECTORY / 'replay_benchmark/sample.json'

ZSCORE_LIMIT_DEFAULT: Final[float] = 1
