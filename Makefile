.DEFAULT_GOAL := help
.PHONY: help check install status uninstall test

help:
	@echo 'make check      Preview public IPv4 and IPv6 /64'
	@echo 'make install    Configure this checkout, sync and schedule every five minutes'
	@echo 'make status     Show scheduled job and last run'
	@echo 'make uninstall  Remove this checkout’s schedule only'
	@echo 'make test       Run offline tests'

check:
	@./update check

install status uninstall:
	@python3 manage.py $@

test:
	@python3 -m unittest -v
