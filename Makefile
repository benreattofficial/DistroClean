# Makefile for DistroClean

PREFIX ?= /usr/local
BINDIR ?= $(PREFIX)/bin
MANDIR ?= $(PREFIX)/share/man/man1
BASHCOMPDIR ?= /etc/bash_completion.d

.PHONY: all test install uninstall

all:
	@echo "DistroClean requires no build step."
	@echo "Run 'sudo make install' to install or 'make test' to run tests."

test:
	python3 distroclean.py --scan
	python3 distroclean.py --json

install:
	install -d $(DESTDIR)$(BINDIR)
	install -m 755 distroclean.py $(DESTDIR)$(BINDIR)/distroclean
	install -d $(DESTDIR)$(MANDIR)
	install -m 644 man/distroclean.1 $(DESTDIR)$(MANDIR)/distroclean.1
	@if [ -d $(DESTDIR)$(BASHCOMPDIR) ]; then \
		install -m 644 completions/distroclean.bash $(DESTDIR)$(BASHCOMPDIR)/distroclean; \
	fi
	@echo "DistroClean successfully installed to $(BINDIR)/distroclean"

uninstall:
	rm -f $(DESTDIR)$(BINDIR)/distroclean
	rm -f $(DESTDIR)$(MANDIR)/distroclean.1
	rm -f $(DESTDIR)$(BASHCOMPDIR)/distroclean
	@echo "DistroClean uninstalled."
