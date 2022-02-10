from setuptools import find_packages, setup

setup(
    name='benchmark-results-collector',
    description='Tools for collecting information from benchmarks and uploading them to the database',
    url='https://gitlab.syncad.com/hive/benchmark-results-collector',
    author='mzebrak',
    author_email='mzebrak@syncad.com',
    packages=find_packages(exclude=('tests', 'tests.*')),
    setup_requires=[
        'wheel'
    ],
    install_requires=[
        'pytest~=6.2.5',
        'SQLAlchemy~=1.4.27',
        'aiopg~=1.3.3',
        'psycopg~=3.0.5',
        'pytest-postgresql~=4.0.0',
        'pytest-asyncio~=0.16.0',
        'requests~=2.27.1',
        'rocketchat-api~=1.22.0',
    ],
)
