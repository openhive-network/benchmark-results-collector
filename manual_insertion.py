from pathlib import Path
import subprocess

BENCHMARK_RESULTS_COLLECTOR_PATH = Path('/home/dev/1workspace/benchmark-results-collector')


def main():
    subprocess.run(['pip', 'install', BENCHMARK_RESULTS_COLLECTOR_PATH])
    subprocess.run(['python3', '-m', 'pytest', BENCHMARK_RESULTS_COLLECTOR_PATH / 'tests'])

    files = list((Path(__file__).parent / 'files').glob('*.json'))
    files.sort()

    params = {'-m': '3',
              '-db': 'postgresql://postgres:devdevdev@localhost:5432/parser',
              '--desc': 'Alerts testing',
              '--server-name': 'mzebrak',
              }

    for f in files:
        specific = {'-j': str(f.stem),
                    '-f': str(f),
                    }

        params.update(specific)

        lst = list(sum(params.items(), ()))  # convert list of tuples to flat list
        subprocess.run(['echo', *lst])
        subprocess.run(['python3',
                        BENCHMARK_RESULTS_COLLECTOR_PATH / 'benchmark_results_collector/main.py',
                        *lst
                        ])


if __name__ == '__main__':
    main()
