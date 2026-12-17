"""Exercise the submitted HTML in two real browsers, optionally with axe."""
import argparse
import hashlib
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
KEY = 'taskline:v1:tasks'
EXAMPLE = 'Finish the programming assignment'
SHOP = 'Buy vegetables'


def node(page, element_id):
    return page.locator(f'#{element_id}')


def list_rows(page, *, visible=False):
    return page.locator('#task-list > li' + (':visible' if visible else ''))


def row_named(page, name):
    return list_rows(page).filter(has=page.locator('.task-name').get_by_text(name, exact=True))


def names(page, *, visible=False):
    return list_rows(page, visible=visible).locator('.task-name').all_text_contents()


def add(page, value, *, keyboard=False):
    field = node(page, 'new-task')
    field.fill(value)
    if keyboard:
        field.press('Enter')
    else:
        page.get_by_role('button', name='Add Task', exact=True).click()
    expect(node(page, 'task-status')).to_have_text(f'Added: {value.strip()}')
    expect(field).to_have_value('')
    expect(field).to_be_focused()


def edit(page, name):
    page.get_by_role('button', name=f'Edit: {name}', exact=True).click()
    expect(page.get_by_role('dialog', name='Edit task')).to_be_visible()
    field = node(page, 'edit-task')
    expect(field).to_have_value(name)
    expect(field).to_be_focused()
    return field


def remove(page, name):
    page.get_by_role('button', name=f'Remove: {name}', exact=True).click()
    expect(node(page, 'task-status')).to_have_text(f'Removed: {name}')
    expect(node(page, 'undo')).to_be_focused()
    assert name not in names(page)


def pick(page, label):
    button = page.get_by_role('button', name=label, exact=True)
    button.click()
    expect(button).to_have_attribute('aria-pressed', 'true')
    return button


def test_core(browser, url):
    context = browser.new_context(viewport={'width': 1120, 'height': 820}, offline=url.startswith('file:'))
    page = context.new_page()
    requests, errors = [], []
    page.on('request', lambda req: requests.append(req.url)
            if req.url.startswith(('http://', 'https://')) else None)
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.goto(url)
    expect(node(page, 'script-note')).to_be_hidden()
    expect(node(page, 'meter-value')).to_have_text('1 / 2')
    expect(page.get_by_role('checkbox', name=EXAMPLE)).to_be_checked()
    expect(page.get_by_role('checkbox', name=SHOP)).not_to_be_checked()
    assert names(page) == [EXAMPLE, SHOP]
    page.evaluate('window.firstTaskNode = document.querySelector("#task-list > li")')

    field = node(page, 'new-task')
    for invalid, message in [('   ', 'Enter a task name.'), ('A' * 121, 'Use 120 characters or fewer.')]:
        field.fill(invalid)
        page.get_by_role('button', name='Add Task', exact=True).click()
        expect(node(page, 'add-error')).to_have_text(message)
        expect(field).to_have_attribute('aria-invalid', 'true')
        expect(field).to_be_focused()
        assert names(page) == [EXAMPLE, SHOP]
    third = 'Prepare notes for the DOM review'
    add(page, '  ' + third + '  ')
    add(page, 'Practice keyboard controls', keyboard=True)
    expect(node(page, 'meter-value')).to_have_text('1 / 4')
    assert page.url == url
    assert page.evaluate('document.querySelector("#task-list > li") === window.firstTaskNode')
    expect(node(page, 'add-error')).to_be_empty()

    # A newly-created row must work without binding a listener to the row.
    e = edit(page, third)
    assert e.evaluate('(input) => input.selectionEnd - input.selectionStart') == len(third)
    e.fill('Do not save this draft')
    page.keyboard.press('Escape')
    expect(node(page, 'edit-dialog')).to_be_hidden()
    expect(page.get_by_role('button', name=f'Edit: {third}')).to_be_focused()
    assert third in names(page)
    e = edit(page, third)
    e.fill('Discard this as well')
    page.get_by_role('button', name='Cancel', exact=True).click()
    expect(node(page, 'edit-dialog')).to_be_hidden()
    assert third in names(page)
    expect(page.get_by_role('button', name=f'Edit: {third}')).to_be_focused()

    original = row_named(page, third)
    original.locator('.task-name').click()  # Associated label activates the checkbox.
    expect(original.locator('input')).to_be_checked()
    expect(original).to_have_attribute('data-done', 'true')
    assert 'line-through' in original.locator('.task-name').evaluate(
        '(label) => getComputedStyle(label).textDecorationLine')
    expect(node(page, 'meter-value')).to_have_text('2 / 4')

    e = edit(page, third)
    for invalid, message in [('  ', 'Enter a task name.'), ('x' * 121, 'Use 120 characters or fewer.')]:
        e.fill(invalid)
        page.get_by_role('button', name='Save changes').click()
        expect(node(page, 'edit-error')).to_have_text(message)
        expect(e).to_have_attribute('aria-invalid', 'true')
        expect(e).to_be_focused()
        assert third in names(page)
    edited = 'Write notes on delegated events'
    e.fill('  ' + edited + '  ')
    e.press('Enter')
    expect(node(page, 'edit-dialog')).to_be_hidden()
    expect(page.get_by_role('button', name=f'Edit: {edited}')).to_be_focused()
    expect(page.get_by_role('checkbox', name=edited)).to_be_checked()
    expect(node(page, 'task-status')).to_have_text(f'Updated: {edited}')
    assert names(page) == [EXAMPLE, SHOP, edited, 'Practice keyboard controls']

    remove(page, edited)
    expect(node(page, 'meter-value')).to_have_text('1 / 3')
    node(page, 'undo').press('Enter')
    assert names(page) == [EXAMPLE, SHOP, edited, 'Practice keyboard controls']
    expect(page.get_by_role('checkbox', name=edited)).to_be_checked()
    expect(page.get_by_role('checkbox', name=edited)).to_be_focused()
    expect(node(page, 'meter-value')).to_have_text('2 / 4')

    active = pick(page, 'Active')
    assert names(page, visible=True) == [SHOP, 'Practice keyboard controls']
    page.get_by_role('checkbox', name=SHOP).press('Space')
    expect(active).to_be_focused()
    assert names(page, visible=True) == ['Practice keyboard controls']
    completed = pick(page, 'Completed')
    assert names(page, visible=True) == [EXAMPLE, SHOP, edited]
    page.get_by_role('checkbox', name=edited).press('Space')
    expect(completed).to_be_focused()
    assert names(page, visible=True) == [EXAMPLE, SHOP]
    expect(row_named(page, edited)).to_have_attribute('data-done', 'false')
    expect(node(page, 'meter-value')).to_have_text('2 / 4')
    literal = '<b>Bring folder</b>'
    add(page, literal, keyboard=True)
    expect(page.get_by_role('button', name='All tasks', exact=True)).to_have_attribute('aria-pressed', 'true')
    expect(row_named(page, literal).locator('b')).to_have_count(0)
    expect(row_named(page, literal).locator('.task-name')).to_have_text(literal)
    remove(page, literal)
    add(page, 'Test Undo expiration')
    expect(node(page, 'undo')).to_be_hidden()

    persistent = node(page, 'storage-note').inner_text() == 'On this device'
    snapshot = names(page)
    if persistent:
        page.reload()
        assert names(page) == snapshot
        expect(page.get_by_role('checkbox', name=SHOP)).to_be_checked()
        expect(page.get_by_role('checkbox', name=edited)).not_to_be_checked()
        for name in snapshot:
            remove(page, name)
        expect(node(page, 'empty-list')).to_have_text('No tasks yet. Add one above.')
        expect(node(page, 'meter-value')).to_have_text('0 / 0')
        page.reload()
        assert names(page) == []
        expect(node(page, 'undo')).to_be_hidden()
    assert not errors, errors
    assert not [u for u in requests if not u.startswith(url)], requests
    if url.startswith('file:'):
        assert not requests, requests
    context.close()
    return {'fileStorageRetained': persistent, 'scriptErrors': errors, 'externalRequests': 0}


def test_layout(browser, url):
    context = browser.new_context()
    page = context.new_page()
    page.goto(url)
    add(page, 'W' * 120)
    sizes = [320, 390, 700, 1024, 1440]
    for width in sizes:
        page.set_viewport_size({'width': width, 'height': 850})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
        for el in (node(page, 'new-task'), page.get_by_role('button', name='Add Task', exact=True),
                   page.get_by_role('button', name=f'Remove: {SHOP}')):
            box = el.bounding_box()
            assert box and box['height'] >= 39 and box['width'] >= 39, (width, box)
        edit(page, SHOP)
        assert page.get_by_role('dialog').evaluate('(el) => el.scrollWidth <= el.clientWidth + 1')
        page.keyboard.press('Escape')
        expect(node(page, 'edit-dialog')).to_be_hidden()
    context.close()
    return sizes


def test_storage_fallback(browser, url):
    context = browser.new_context()
    context.add_init_script('''Object.defineProperty(window, 'localStorage', {
        get() { throw new DOMException('Blocked', 'SecurityError'); }
    });''')
    page = context.new_page()
    page.goto(url)
    expect(node(page, 'storage-note')).to_have_text('This tab only')
    add(page, 'Working without storage')
    e = edit(page, 'Working without storage')
    e.fill('In-memory update')
    e.press('Enter')
    expect(node(page, 'edit-dialog')).to_be_hidden()
    remove(page, 'In-memory update')
    node(page, 'undo').click()
    assert 'In-memory update' in names(page)
    page.reload()
    assert names(page) == [EXAMPLE, SHOP]
    context.close()

    context = browser.new_context()
    context.add_init_script('''Storage.prototype.setItem = () => {
      throw new DOMException('Blocked write', 'QuotaExceededError');
    };''')
    page = context.new_page()
    page.goto(url)
    add(page, 'Working without writes')
    expect(node(page, 'storage-note')).to_have_text('This tab only')
    context.close()


def test_corrupt_storage(browser, url):
    context = browser.new_context()
    context.add_init_script(f'''try {{ localStorage.setItem({KEY!r}, '[broken'); }} catch {{}}''')
    page = context.new_page()
    page.goto(url)
    if node(page, 'storage-note').inner_text() == 'This tab only':
        context.close()
        return 'not available for this file context'
    expect(node(page, 'task-status')).to_contain_text('Saved tasks could not be read')
    expect(node(page, 'empty-list')).to_have_text('No tasks yet. Add one above.')
    add(page, 'Recovered list')
    recovered = page.evaluate('(key) => JSON.parse(localStorage.getItem(key))', KEY)
    assert recovered == [{'id': 1, 'text': 'Recovered list', 'done': False}]
    context.close()
    return 'pass'


def test_no_script(browser, url):
    context = browser.new_context(java_script_enabled=False)
    page = context.new_page()
    page.goto(url)
    expect(node(page, 'script-note')).to_be_visible()
    expect(node(page, 'new-task')).to_be_disabled()
    expect(page.get_by_role('heading', name='To-Do List')).to_be_visible()
    context.close()


def sample_axe(browser, url, script):
    context = browser.new_context(bypass_csp=True)
    page = context.new_page()
    result = {}
    for name, width in [('board', 1024), ('edit-dialog', 390), ('invalid-input', 320)]:
        page.set_viewport_size({'width': width, 'height': 900})
        page.goto(url)
        if name == 'edit-dialog':
            edit(page, SHOP)
        elif name == 'invalid-input':
            node(page, 'new-task').press('Enter')
            expect(node(page, 'add-error')).to_have_text('Enter a task name.')
        page.add_script_tag(path=script)
        result[name] = page.evaluate('''async () => {
          const audit = await axe.run({ runOnly: { type: 'tag', values:
            ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] } });
          return { version: audit.testEngine.version,
            violations: audit.violations.map(x => ({id: x.id, nodes: x.nodes.map(n => n.target)})),
            incomplete: audit.incomplete.map(x => x.id) };
        }''')
        assert not result[name]['violations'], result
    context.close()
    return result


def captures(browser, url, out):
    out.mkdir(parents=True, exist_ok=True)
    context = browser.new_context(viewport={'width': 1180, 'height': 825}, device_scale_factor=1)
    page = context.new_page()
    page.goto(url)
    add(page, 'Review delegated events')
    page.locator('h1').click()
    page.mouse.move(1, 1)
    page.screenshot(path=out / '01-desktop-add.png', full_page=True)
    edit(page, SHOP)
    page.mouse.move(1, 1)
    page.screenshot(path=out / '02-edit-dialog.png', full_page=True)
    context.close()

    context = browser.new_context(viewport={'width': 390, 'height': 920},
                                  device_scale_factor=1, has_touch=True)
    page = context.new_page()
    page.goto(url)
    e = edit(page, SHOP)
    e.fill('Buy vegetables and fruit')
    page.get_by_role('button', name='Save changes').click()
    expect(node(page, 'edit-dialog')).to_be_hidden()
    page.get_by_role('checkbox', name=EXAMPLE).uncheck()
    page.get_by_role('checkbox', name='Buy vegetables and fruit').check()
    add(page, 'Pack lunch')
    remove(page, 'Pack lunch')
    expect(node(page, 'meter-value')).to_have_text('1 / 2')
    assert names(page) == [EXAMPLE, 'Buy vegetables and fruit']
    page.evaluate('window.scrollTo(0, 0)')
    page.mouse.move(1, 1)
    page.screenshot(path=out / '03-mobile-complete-remove.png', full_page=True)
    context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--html', type=Path, default=ROOT / 'index.html')
    parser.add_argument('--url', help='Optional existing local HTTP preview URL')
    parser.add_argument('--axe', type=Path)
    parser.add_argument('--screenshots', type=Path)
    parser.add_argument('--out', type=Path, default=ROOT / 'test-results' / 'browser-results.json')
    args = parser.parse_args()
    url = args.url or args.html.resolve().as_uri()
    report = {'sourceSha256': hashlib.sha256(args.html.read_bytes()).hexdigest(),
              'surface': 'local HTTP' if args.url else 'file://', 'browsers': {}}
    with sync_playwright() as play:
        for engine in (play.chromium, play.firefox):
            with engine.launch() as browser:
                print(f'{engine.name}: {browser.version}', flush=True)
                r = test_core(browser, url)
                r.update(version=browser.version, layoutWidths=test_layout(browser, url),
                         addEditToggleRemoveUndo='pass', filterAndFocus='pass',
                         rejectedInputs='pass')
                test_storage_fallback(browser, url)
                r['blockedStorage'] = 'pass'
                r['corruptStorage'] = test_corrupt_storage(browser, url)
                test_no_script(browser, url)
                r['noJavaScript'] = 'pass'
                if args.axe:
                    r['axe'] = sample_axe(browser, url, args.axe)
                if args.screenshots and engine.name == 'chromium':
                    captures(browser, url, args.screenshots)
                report['browsers'][engine.name] = r
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('Browser checks passed:', args.out)


if __name__ == '__main__':
    main()
