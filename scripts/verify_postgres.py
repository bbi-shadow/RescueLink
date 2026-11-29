"""Run API/DTN tests on the running development Compose PostgreSQL stack.

Each database test gets a fresh retained schema; never deletes database data.
The database URL stays inside the API container and is never printed.
"""
import argparse
import re
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--project', default='rescuelink-dev', help='Existing DEVELOPMENT Compose project')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    command = ['docker', 'compose', '-p', args.project]

    def run(arguments, **kwargs):
        return subprocess.run(command + arguments, cwd=root, check=True, **kwargs)

    temp = run(['exec', '-T', 'api', 'mktemp', '-d', '/tmp/rescuelink-check.XXXXXX'], capture_output=True, text=True).stdout.strip()
    if not re.fullmatch(r'/tmp/rescuelink-check\.[A-Za-z0-9]+', temp):
        raise RuntimeError('Unexpected test directory; no files copied')
    for component in ('backend', 'ai', 'simulation', 'scripts'):
        run(['cp', component, f'api:{temp}/{component}'])
    # Fixed shell code only; database credentials are expanded inside the container.
    test_command = 'RESCUELINK_TEST_DATABASE_URL="$DATABASE_URL" PYTHONPATH="$1/backend" pytest "$1/backend/tests" "$1/simulation/test_dtn.py" "$1/scripts/test_mobile_config.py" "$1/scripts/test_seed_demo.py" -q -o cache_dir=/tmp/rescuelink-pytest-cache'
    run(['exec', '-T', 'api', 'sh', '-c', test_command, 'verify-postgres', temp])


if __name__ == '__main__':
    main()
