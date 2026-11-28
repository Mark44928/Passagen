.PHONY: check test run tui

check: test
	python3 -c "import py_compile,glob; [py_compile.compile(f,doraise=True) for f in glob.glob('passagen/*.py')]; print('compile: OK')"
	python3 -m passagen --version

test:
	python3 -m unittest discover -s tests -q

run:
	python3 -m passagen

tui:
	python3 -m passagen tui