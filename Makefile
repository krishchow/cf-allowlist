.DEFAULT_GOAL := help
.PHONY: help install check sync status logs rotate uninstall test
help:
	@echo "make install | check | sync | status | logs | rotate | uninstall | test"
install rotate uninstall:
	@python3 manage.py $@
check:
	@python3 update check
	@if systemctl is-enabled --quiet cf-allowlist.timer 2>/dev/null; then systemctl show cf-allowlist.service -p Result; fi
sync:
	sudo systemctl start cf-allowlist.service
status:
	systemctl list-timers --all cf-allowlist.timer
	systemctl show cf-allowlist.service -p Result -p ExecMainStatus -p ExecMainExitTimestamp
logs:
	sudo journalctl -u cf-allowlist.service -n 30 --no-pager
test:
	python3 -m unittest -v
