# Taskline v1.0.0 — verification

[Back to the README](../README.md)

## Release checks

| Check | What passed |
| --- | --- |
| Static build | Node.js 24.24.0; four built-in tests for standalone structure, inline script syntax, matching CSP hashes, identical build bytes, HTTP headers, and private-to-the-repo file paths. |
| Offline HTML | Chromium 159.0.8154.6 and Firefox 159.0 opened the standalone file with network access disabled in the core run. Add/Edit/Remove/Undo, checkbox activation, validation, and filter focus passed. No page exceptions or external requests were observed. |
| Local HTTP preview | Both engines also passed the interactions with `site/index.html` served under the same headers specified for Vercel. This is a local preview test, not a Vercel deployment. |
| Storage | Each engine retained the list, including an emptied list, across a reload. Simulated read and write denial and malformed storage did not prevent task operations. |
| Responsive layout | 320, 390, 700, 1,024, and 1,440 CSS px in both engines. No horizontal page overflow with a 120-character unbroken task. The mobile capture is a browser viewport, not a physical-device test. |
| HTML and hosting config | Nu HTML Checker returned zero messages. `vercel.json` validated against the project's Vercel JSON schema. |
| Accessibility sample | Axe 4.10.3 found zero violations in the board, editor, and invalid-input states sampled in both engines; some board and error-state color-contrast checks were incomplete. The spot checks below use the relevant palette values. This is not WCAG certification. |

Captured output: [desktop after Add](screenshots/01-desktop-add.png), [Edit dialog](screenshots/02-edit-dialog.png), [mobile after Edit, toggle, and Remove](screenshots/03-mobile-complete-remove.png). The browser reports record the SHA-256 of the checked HTML: [offline file](browser-results.json) and [local HTTP build](http-browser-results.json).

## Selected contrast checks

| Colors sampled | Contrast |
| --- | ---: |
| White Add Task label on `#1b6047` | 7.47:1 |
| Default task text on white | 14.75:1 |
| Completed label on `#edf6ef` | 6.09:1 |
| Progress title and caption on the lightest specified meter background | 6.67:1 and 7.22:1 |
| Error message on paper | 7.28:1 |
| Remove label on its light background | 7.05:1 |
| Text-field boundary against paper | 3.58:1 |
| Green focus outline against paper | 5.36:1 |

Ratios are calculated from sRGB relative luminance. They supplement the automated sample rather than covering every possible state.

## Reproduce

Run `npm run verify` on Node 24.x. The browser harness is optional; it does not add any requirements for using Taskline. With Python 3.10+ in an activated virtual environment:

```sh
python -m pip install -r test/requirements-browser.txt
python -m playwright install chromium firefox
python test/browser_check.py
```

On Linux, install the Playwright system dependencies if needed. Use `--html PATH_TO_FILE` to check a copy, `--url http://127.0.0.1:4173/` to check an already-running local preview, `--axe PATH_TO_AXE_MIN_JS` to include an accessibility sample, or `--screenshots test-results/screenshots` to capture evidence. The default report goes to the gitignored `test-results/` directory.

## Manual checks before a release

1. **Add:** Open the HTML directly in a browser. Try the button and Enter. Type spaces only and confirm the existing list stays intact.
2. **Edit:** Edit the new task, confirm the existing name is selected, and try both Save changes and Escape. After the editor closes, verify focus returns to the corresponding Edit button.
3. **Complete:** Click a task's label, then press Space on its focused checkbox. Confirm count, checked state, and strike-through agree. Try the same action in the Active view.
4. **Remove:** Delete a completed task and use Undo; verify it returns in the same position and is still checked.
5. **Persistence and hosting:** Test desktop and narrow layouts, reload with and without storage, and run the local HTTP checks. Recheck repo and site visibility before any authorized hosting.
