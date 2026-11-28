.PHONY: check test

check: test
	python3 -c "import py_compile,glob,os; [py_compile.compile(f,doraise=True) for f in glob.glob('passagen/*.py')]; assert os.path.isfile('docs/screenshot.png'), 'missing screenshot'; print('compile: OK')"
	python3 -c "
import asyncio
from passagen.tui import PassagenApp
async def t():
    async with PassagenApp('nord').run_test() as p:
        await p.pause()
asyncio.run(t())
print('tui: OK')
"
	python3 -m passagen --version

test:
	python3 -m unittest discover -s tests -q