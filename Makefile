# Ticket CHROME1: `make chrome-check` runs every test that touches the header or footer.
.PHONY: chrome-check
chrome-check:
	scripts/chrome_check.sh
