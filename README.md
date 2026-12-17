# Taskline

**A private to-do list that works from one HTML file.** Add a task, edit it in a prefilled dialog, check it off, or remove it and undo the last removal. Taskline works directly from disk and can also be deployed as a static site. It uses no libraries, external fonts, server APIs, accounts, or analytics.

`v1.0.0` · `Offline-ready HTML` · `Responsive layout` · `Zero npm dependencies` · `Static Vercel build`

[Open locally](#open-locally) · [Interaction design](#interaction-design) · [Architecture](#architecture) · [Verification](docs/verification.md) · [GitHub and Vercel](#github-and-vercel)

![Taskline desktop board showing a completed task, a newly added task, edit and remove buttons, and progress.](docs/screenshots/01-desktop-add.png)

[Prefilled edit dialog](docs/screenshots/02-edit-dialog.png) · [Mobile completion and Undo state](docs/screenshots/03-mobile-complete-remove.png)

> **Publication:** The [UoPeople Code of Academic Integrity](https://catalog.uopeople.edu/ug_term1_item/general-code-of-conduct/code-of-academic-integrity) restricts public sharing of work completed at or for the university until two calendar years after the end of the student’s final term of study. Keep the files local or in a private repository while confirming what can be shared. A private GitHub repository does not protect its Vercel deployment. The assignment report and its reference figures are not included in this package.

## Open locally

**No installation:** Extract the ZIP and open `index.html` in a current browser. The HTML, CSS, and JavaScript travel together. If you edit the file in Notepad, keep the encoding **UTF-8** and save with an `.html` extension, not `.html.txt`.

**With production-style response headers:** Install [Node.js 24.x](https://nodejs.org/en/download), open the extracted `Taskline` folder in a terminal, and run:

```sh
node --version
npm run verify
npm start
```

Visit **http://127.0.0.1:4173/**. Use `Ctrl+C` to stop the preview. No `npm install` or environment variables are required. The preview binds only to the local machine by default and shares the production configuration's response headers.

## Interaction design

| Action | What happens |
| --- | --- |
| **Add Task / Enter** | Adds one trimmed task to the end of the list. Blank entries, names over 120 characters, and additions beyond 100 tasks are rejected in place. |
| **Edit** | Opens a native modal with the current name selected. **Save changes** or Enter saves the text; **Cancel** or Escape preserves the original. Editing never changes completion. |
| **Checkbox** | Click the box or its label, or press Space while the box is focused. The completion count, progress bar, and strike-through update together. |
| **Remove / Undo removal** | Removes the row. Undo restores the most recently removed task to its original position with its original completion state. Another removal replaces the undo item; adding a task or refreshing ends the undo opportunity. |
| **All tasks / Active / Completed** | Filters the existing rows without deleting them or changing list progress. If a row leaves the current view after toggling, focus moves to the selected filter. An addition from Completed switches to All tasks. |

Two example tasks appear when there is no saved list. A saved empty list stays empty. The footer and storage pill describe app behavior, not the access policy or request logging of a host.

## Architecture

```text
Add/Edit form submit or delegated task click
    → validate and update the task record
    → insert, update, or remove its row
    → refresh progress, filter visibility, and status
    → browser storage when available (no backend)
```

| Layer | Implementation |
| --- | --- |
| Model | An ordered array of `{ id, text, done }` records. Stable numeric IDs link records to rows. The array is authoritative; labels are never read back as data. |
| Rendering | Each task clones the same HTML `<template>`. Text goes through `textContent`; adding uses `appendChild()` and Undo uses `insertBefore()` when restoring before an existing row. Other task nodes are preserved. |
| Delegation | One `click` listener on the `<ul>` handles Edit, Remove, and checkbox activation. `closest()` resolves the control and row; the row must belong to this list. Native checkbox activation includes its label and Space. Add and Edit forms have their own `submit` handlers. |
| Modal and focus | `showModal()` makes the background inert. The editor selects the current text and restores focus to Edit after close. Remove focuses Undo. Inline errors are attached to their inputs; status updates don’t require moving focus. |
| Data boundary | The app reads only `taskline:v1:tasks`. Stored records are validated before rendering. A blocked read or write leaves the board usable in memory. `file://` storage behavior depends on the browser. |
| Production output | `npm run build` copies the byte-identical HTML to `site/index.html`. The preview server, docs, QA, source report, and repository metadata aren’t deployed. |

The app does not sync across tabs, browsers, devices, or origins. Undo and filter state are not saved. Storage is not encrypted; avoid entering sensitive material on a shared browser. If storage is blocked, **This tab only** means changes disappear on refresh or close.

## Checks and maintenance

| Command | Purpose |
| --- | --- |
| `npm run verify` | Build, then run the built-in Node checks, including the response policy and route isolation. |
| `npm start` | Build and serve on loopback for review. |
| `npm run policy:sync` | Recalculate the Vercel hashes after changing inline CSS or JavaScript. Commit the updated `vercel.json` with the HTML. |

The hosted configuration permits only the two known inline assets using content hashes; it does not require `unsafe-inline`. It denies network connections and server-side form actions. Line endings are normalized for the hashes to match browser parsing. The policy is a defense-in-depth measure, not authentication.

See [verification and reproduction steps](docs/verification.md) for two-engine browser tests, observed results, and the release checklist. GitHub Actions runs the Node suite on `main` pushes and pull requests. Optional browser QA is independent of the app build.

## GitHub and Vercel

### 1. Upload the files to GitHub

Create an empty **private** repository named `taskline`. Extract the ZIP and run these commands **inside `Taskline`**, not from a parent directory containing course documents or other apps:

```sh
git init -b main
git add .
git status --short
git commit -m "Release Taskline v1.0.0"
git remote add origin YOUR_PRIVATE_REPO_HTTPS_URL
git push -u origin main
```

Use the repository’s actual clone URL in place of `YOUR_PRIVATE_REPO_HTTPS_URL`. If it already has commits, clone it and copy the project files into that clone instead of initializing or force-pushing. Commit the files, not the ZIP and not the generated `site/` directory. Verify that `package.json`, `.nvmrc`, and `vercel.json` sit at the repository root.

**If uploading from the GitHub website:** If `.github` was skipped, use **Add file → Create new file**, enter `.github/workflows/checks.yml` as the full filename, and paste the packaged workflow. Entering the slashes creates the folders. Also ensure `.nvmrc` exists at the root and contains `24` on its own line. Review **Actions → Taskline checks** after the commit.

### 2. Import into Vercel when you’re allowed to host it

Private hosting requires protecting the deployment URL, not just the repo. Vercel [Standard Protection](https://vercel.com/docs/deployment-protection) excludes production domains. For permitted private hosting, verify that **All Deployments** protection covers your preview and production URLs before connecting Git. If your plan cannot do that, use the local preview instead.

In Vercel, select **Add New → Project** and import the repo. If a Taskline project already exists, connect it there rather than creating a duplicate. Check the settings below and verify that the protection you intend is in effect **before** deploying.

| Setting | Value |
| --- | --- |
| Framework | **Other** |
| Root directory | Repository root |
| Node.js | `24.x` |
| Install command | Skip (`""` in `vercel.json`) |
| Build command | `npm run build` |
| Output directory | `site` |
| Production branch | `main` |
| Environment variables | None |

After a permitted deployment, check the task actions and reload behavior on HTTPS and make sure `/README.md` is not exposed. If the site is meant to be private, verify preview and production URLs separately in a signed-out browser. A green CI check or a successful build does not establish privacy. Deploying publicly is not required to open or assess the standalone file.

## Technical references

- Jeansoulin, R. (2018). *JavaScript and open data*. Wiley-ISTE. https://doi.org/10.1002/9781119451761
- MDN Web Docs: [Event bubbling](https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Scripting/Event_bubbling), [`textContent`](https://developer.mozilla.org/en-US/docs/Web/API/Node/textContent), [`showModal()`](https://developer.mozilla.org/en-US/docs/Web/API/HTMLDialogElement/showModal), and [`localStorage`](https://developer.mozilla.org/en-US/docs/Web/API/Window/localStorage).
- Shute, Z. (2019). *Advanced JavaScript: Speed up web development with the powerful features and benefits of JavaScript*. Packt Publishing. https://www.packtpub.com/en-us/product/advanced-javascript-9781789800104
- Vercel: [project configuration](https://vercel.com/docs/project-configuration/vercel-json) and [Node.js versions](https://vercel.com/docs/functions/runtimes/node-js/node-js-versions).

This is a first-release source package, not a published deployment. No public license is assigned by the package.
