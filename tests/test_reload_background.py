"""A reload runs its ':source!' commands in the background.

':reload' used to run them inside the reload, after the host list had been
emptied and on the thread that draws the screen, so a slow generator froze the
screen and said nothing.  Now they run first, the old hosts keep pinging under
a RELOAD banner (elapsed time, the command's latest 'progress: ' line, Ctrl-C
abandons it), and the reload is applied from their saved output.
"""

import os
import time
from unittest.mock import patch

import pytest
from tmux_helper import TmuxSession


def _make_app(pb, tmp_path, entries=None, **kw):
    cfg = tmp_path / 'ping-bulk' / 'config'
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text('')
    with patch.object(pb, '_config_path', return_value=str(cfg)):
        app = pb.Application(entries if entries is not None
                             else [('host', '127.0.0.1')], **kw)
    app._monitoring_started = True
    return app


@pytest.fixture
def app(pb, tmp_path):
    app = _make_app(pb, tmp_path)
    yield app
    job = app._reload_job
    if job is not None:
        job.cancel.set()
        job.join(5)
    for m in app.monitors:
        m.stop()


def _texts(app):
    return [e.text for e in app.events]


def _hosts(app):
    return [m.host for m in app.monitors]


def _script(tmp_path, name, body):
    p = tmp_path / name
    p.write_text('#!/bin/sh\n' + body)
    p.chmod(0o755)
    return str(p)


def _until(predicate, timeout=10.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if predicate():
            return True
        time.sleep(0.05)
    return predicate()


def _hosts_file(tmp_path, gen):
    hosts = tmp_path / 'hosts'
    hosts.write_text(f'127.0.0.1\n:source! {gen}\n')
    return str(hosts)


class TestProgressLines:

    def test_the_command_is_told_it_may_report_progress(self, app, tmp_path):
        gen = _script(tmp_path, 'gen',
                      '[ "$PING_BULK_PROGRESS" = 1 ] && echo 127.0.0.6\n')
        app._cmd_source_bang(gen)
        assert '127.0.0.6' in _hosts(app)

    def test_progress_lines_are_not_warnings(self, app, tmp_path):
        gen = _script(tmp_path, 'gen',
                      'echo "progress: sweeping the bench" >&2\n'
                      'echo oops >&2\necho 127.0.0.2\n')
        app._cmd_source_bang(gen)
        assert '127.0.0.2' in _hosts(app)
        assert any('oops' in t for t in _texts(app))
        assert not any('sweeping' in t for t in _texts(app))

    def test_progress_reaches_the_caller_while_the_command_runs(self, app,
                                                                tmp_path):
        stamp = tmp_path / 'stamp'
        gen = _script(tmp_path, 'gen',
                      'echo "progress: one" >&2\n'
                      f'while [ ! -e {stamp} ]; do sleep 0.05; done\n'
                      'echo "progress: two" >&2\necho 127.0.0.2\n')
        got = []

        def said(text):
            got.append(text)
            stamp.write_text('')    # only once "one" arrived does it go on

        text, stderr, problem = app._run_source_command([gen], 10,
                                                        on_progress=said)
        assert problem is None
        assert got == ['one', 'two']
        assert '127.0.0.2' in text
        assert stderr == []

    def test_cancel_kills_the_command(self, pb, app, tmp_path):
        import threading
        pidfile = tmp_path / 'pid'
        gen = _script(tmp_path, 'gen', f'echo $$ > {pidfile}\nexec sleep 30\n')
        cancel = threading.Event()
        threading.Timer(0.3, cancel.set).start()
        t0 = time.monotonic()
        text, _, problem = app._run_source_command([gen], 20, cancel=cancel)
        assert problem == 'abandoned'
        assert text == ''
        assert time.monotonic() - t0 < 5
        with pytest.raises(ProcessLookupError):
            os.kill(int(pidfile.read_text()), 0)

    def test_cancel_reaches_a_command_that_closed_its_pipes(self, app,
                                                            tmp_path):
        import threading
        pidfile = tmp_path / 'pid'
        gen = _script(tmp_path, 'gen', f'echo $$ > {pidfile}\n'
                                       'exec >&- 2>&-\nexec sleep 30\n')
        cancel = threading.Event()
        threading.Timer(0.5, cancel.set).start()
        t0 = time.monotonic()
        _, _, problem = app._run_source_command([gen], 20, cancel=cancel)
        assert problem == 'abandoned'
        assert time.monotonic() - t0 < 5
        with pytest.raises(ProcessLookupError):
            os.kill(int(pidfile.read_text()), 0)

    def test_stderr_keeps_its_last_lines_and_a_last_line_without_newline(
            self, pb, app, tmp_path):
        gen = _script(tmp_path, 'gen',
                      'i=0; while [ $i -lt 50 ]; do i=$((i+1)); '
                      'echo "line$i" >&2; done\nprintf tail >&2\n')
        _, stderr, problem = app._run_source_command([gen], 10)
        assert problem is None
        assert len(stderr) == pb._SOURCE_CMD_STDERR_LINES
        assert stderr[-2:] == ['line50', 'tail']

    def test_progress_text_is_made_printable(self, pb):
        job = pb._SourcePrefetch('hosts', [('g', ['g'], 1)], None)
        job._said('sweeping\teth1\x1b[31m red\r' + 'x' * 500)
        assert job.progress.isprintable()
        assert job.progress.startswith('sweeping eth1')
        assert len(job.progress) == 200

    def test_too_much_output_is_cut_off(self, app, tmp_path):
        gen = _script(tmp_path, 'gen', 'yes 127.0.0.9 | head -c 5000000\n')
        text, _, problem = app._run_source_command([gen], 20)
        assert text == ''
        assert 'MiB' in problem


class TestReloadInTheBackground:

    def test_the_screen_keeps_the_old_hosts_while_the_command_runs(
            self, pb, app, tmp_path):
        counter = tmp_path / 'runs'
        gen = _script(tmp_path, 'gen',
                      f'echo run >> {counter}\n'
                      'echo "progress: sweeping the bench" >&2\n'
                      'sleep 1\necho 127.0.0.3\n')
        app.hosts_file = _hosts_file(tmp_path, gen)
        t0 = time.monotonic()
        app._cmd_reload()
        assert time.monotonic() - t0 < 0.5       # nothing waited for here
        job = app._reload_job
        assert job is not None
        assert '127.0.0.3' not in _hosts(app)
        assert '127.0.0.1' in _hosts(app)
        assert _until(lambda: job.progress == 'sweeping the bench')
        banners = [label for label, _ in app._mode_banners()]
        assert any('RELOAD' in b and 'sweeping the bench' in b
                   and 'Ctrl-C' in b for b in banners)
        assert _until(lambda: job.done)
        app._reload_tick()
        assert app._reload_job is None
        assert '127.0.0.3' in _hosts(app)
        assert counter.read_text().count('run') == 1     # not run twice
        assert not any('sweeping' in t for t in _texts(app))
        assert not any('RELOAD' in label for label, _ in app._mode_banners())

    def test_a_file_without_source_bang_reloads_at_once(self, app, tmp_path):
        hosts = tmp_path / 'hosts'
        hosts.write_text('127.0.0.1\n127.0.0.4\n')
        app.hosts_file = str(hosts)
        app._cmd_reload()
        assert app._reload_job is None
        assert '127.0.0.4' in _hosts(app)

    def test_a_second_reload_is_refused(self, app, tmp_path):
        gen = _script(tmp_path, 'gen', 'sleep 30\necho 127.0.0.3\n')
        app.hosts_file = _hosts_file(tmp_path, gen)
        app._cmd_reload()
        job = app._reload_job
        app._cmd_reload()
        assert app._reload_job is job
        assert any('already running' in t for t in _texts(app))

    def test_abandon_keeps_the_hosts_and_kills_the_command(self, app,
                                                           tmp_path):
        pidfile = tmp_path / 'pid'
        gen = _script(tmp_path, 'gen',
                      f'echo $$ > {pidfile}\nexec sleep 30\n')
        app.hosts_file = _hosts_file(tmp_path, gen)
        app._cmd_reload()
        job = app._reload_job
        assert _until(pidfile.exists)
        before = _hosts(app)
        assert app._reload_abandon() is True
        assert app._reload_job is None
        assert any('abandoned' in t for t in _texts(app))
        job.join(5)
        assert job.done
        app._reload_tick()
        assert _hosts(app) == before
        with pytest.raises(ProcessLookupError):
            os.kill(int(pidfile.read_text()), 0)
        assert app._reload_abandon() is False        # nothing left to stop

    def test_a_failed_command_keeps_its_last_hosts(self, app, tmp_path):
        flag = tmp_path / 'down'
        gen = _script(tmp_path, 'gen',
                      f'[ -e {flag} ] && exit 1\necho 127.0.0.5\n')
        app.hosts_file = _hosts_file(tmp_path, gen)
        app._cmd_reload()
        assert _until(lambda: app._reload_job is None or app._reload_job.done)
        app._reload_tick()
        assert '127.0.0.5' in _hosts(app)
        flag.write_text('')
        app._cmd_reload()
        assert _until(lambda: app._reload_job is None or app._reload_job.done)
        app._reload_tick()
        assert '127.0.0.5' in _hosts(app)
        assert any('keeping the hosts' in t for t in _texts(app))

    def test_a_finished_reload_waits_for_an_open_overlay(self, app, tmp_path):
        gen = _script(tmp_path, 'gen', 'echo 127.0.0.3\n')
        app.hosts_file = _hosts_file(tmp_path, gen)
        app._cmd_reload()
        job = app._reload_job
        assert _until(lambda: job.done)
        app.details_open = True
        app._reload_tick()
        assert app._reload_job is job                # held, not applied
        assert '127.0.0.3' not in _hosts(app)
        assert any('done' in label for label, _ in app._mode_banners())
        app.details_open = False
        app._reload_tick()
        assert app._reload_job is None
        assert '127.0.0.3' in _hosts(app)

    def test_a_failed_background_run_is_said_and_run_inline(self, app,
                                                            tmp_path):
        gen = _script(tmp_path, 'gen', 'echo 127.0.0.3\n')
        app.hosts_file = _hosts_file(tmp_path, gen)
        real = app._run_source_command

        def run(argv, timeout, on_progress=None, cancel=None):
            if cancel is not None:                   # the background's call
                raise RuntimeError('boom')
            return real(argv, timeout)
        app._run_source_command = run
        app._cmd_reload()
        assert _until(lambda: app._reload_job.done)
        app._reload_tick()
        assert any('failed (boom)' in t for t in _texts(app))
        assert '127.0.0.3' in _hosts(app)

    def test_only_the_files_own_line_takes_the_saved_output(self, app,
                                                            tmp_path):
        gen = _script(tmp_path, 'gen', 'echo 127.0.0.8\n')
        app._source_prefetched = {gen: ('127.0.0.9\n', [], None)}
        app._source_depth = 1                        # printed by a command
        app._cmd_source_bang(gen)
        assert '127.0.0.8' in _hosts(app) and '127.0.0.9' not in _hosts(app)
        app._source_depth = 0                        # the file's own line
        app._cmd_source_bang(gen)
        assert '127.0.0.9' in _hosts(app)

    def test_kiosk_never_runs_a_command_its_check_refuses(self, pb, tmp_path):
        app = _make_app(pb, tmp_path, kiosk_mode=True)
        try:
            counter = tmp_path / 'runs'
            gen = _script(tmp_path, 'gen', f'echo run >> {counter}\n')
            hosts = _hosts_file(tmp_path, gen)
            # tmp_path lies under a world-writable /tmp: the check refuses it,
            # and asking quietly says nothing
            n = len(app.events)
            assert app._source_bang_jobs(hosts) == []
            assert len(app.events) == n
            app.hosts_file = hosts
            app._cmd_reload()
            assert app._reload_job is None
            assert not counter.exists()
        finally:
            for m in app.monitors:
                m.stop()


class TestReloadOnScreen:

    def _start(self, tmp_path, request):
        flag = tmp_path / 'slow'
        gen = _script(tmp_path, 'gen',
                      f'if [ -e {flag} ]; then\n'
                      '  echo "progress: sweeping the bench" >&2\n'
                      '  sleep 4\n  echo 127.0.0.3\n'
                      'else\n  echo 127.0.0.2\nfi\n')
        hosts = _hosts_file(tmp_path, gen)
        session = TmuxSession(request.node.name)
        session.start_app(['-f', hosts])
        session.wait_for('127.0.0.2')
        flag.write_text('')
        return session

    def test_the_banner_shows_while_the_hosts_stay(self, app_path, tmp_path,
                                                   request,
                                                   check_integration_deps):
        session = self._start(tmp_path, request)
        try:
            session.send_literal(':reload')
            session.send_keys('Enter')
            session.wait_for('RELOAD', timeout=3)
            session.wait_for('sweeping the bench', timeout=3)
            screen = session.capture_pane()
            assert '127.0.0.1' in screen and '127.0.0.2' in screen
            session.wait_for('127.0.0.3', timeout=15)
            session.wait_for_absence('RELOAD', timeout=5)
        finally:
            session.kill()

    def test_ctrl_c_abandons_the_reload_not_the_program(
            self, app_path, tmp_path, request, check_integration_deps):
        session = self._start(tmp_path, request)
        try:
            session.send_literal(':reload')
            session.send_keys('Enter')
            session.wait_for('RELOAD', timeout=3)
            session.send_keys('C-c')
            session.wait_for('abandoned', timeout=3)
            session.wait_for_absence('RELOAD', timeout=3)
            screen = session.capture_pane()
            assert '127.0.0.2' in screen
            assert 'again to quit' not in screen
        finally:
            session.kill()
