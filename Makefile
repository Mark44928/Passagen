.PHONY: check test

check: test
	python3 -c "import py_compile,glob,os; [py_compile.compile(f,doraise=True) for f in glob.glob('passagen/*.py')]; assert os.path.isfile('docs/screenshot.png'), 'missing screenshot'; print('compile: OK')"
	python3 tests/tui_smoke.py
	python3 -m passagen --version
	node tests/test_html_js.mjs

test:
	python3 -m unittest discover -s tests -q