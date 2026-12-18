#!/usr/bin/env python3
"""Restore the two closing vuln-code-snippet markers lost in the overlay.

Only comments are inserted; application logic is not changed. These markers
are required by Juice Shop's coding-challenge loader, otherwise it fails at
startup with a boundary error.
"""
import sys
from pathlib import Path

app = Path(sys.argv[1] if len(sys.argv) > 1 else 'app')

insecurity = app / 'lib/insecurity.ts'
text = insecurity.read_text()
needle = 'export const isRedirectAllowed = (url: string) => redirectDestination(url) !== undefined\n'
marker = '// vuln-code-snippet end redirectCryptoCurrencyChallenge redirectChallenge'
if marker not in text:
    if needle not in text:
        raise SystemExit('missing isRedirectAllowed line')
    text = text.replace(needle, needle + marker + '\n', 1)
    insecurity.write_text(text)

search = app / 'frontend/src/app/search-result/search-result.component.ts'
text = search.read_text()
marker = '  // vuln-code-snippet end restfulXssChallenge'
if marker not in text:
    needle = '\n  ngOnDestroy () {'
    if needle not in text:
        raise SystemExit('missing ngOnDestroy line')
    text = text.replace(needle, '\n' + marker + '\n\n  ngOnDestroy () {', 1)
    search.write_text(text)

print('Restored snippet markers in two files')
