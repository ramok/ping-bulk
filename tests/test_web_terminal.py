"""':set web-terminal on' — a 'terminal' button per host in the browser.

It opens what the 'c' key runs for that host in an X terminal window on this
machine's display.  Three things are load-bearing:

**Nothing from the request but the uid.**  The command is the 'c' binding
expanded against the named host — ssh, through its relay, with its
':prog-options' — so a browser cannot choose what runs.

**The X terminal, never the multiplexer.**  ':term' inside tmux splits a pane;
a monitor started by another tool usually runs inside tmux, where that pane is
in a session nobody at the browser can see.

**Refused with the reason, to the browser that asked.**  The other verbs are
queued and answer 202; a window either opens or does not, so the request is
checked and answered on its own thread.

No test here opens a window: the launch is mocked, and so is the display.
"""

import json
import os
import subprocess
import threading
import time
import urllib.request

import pytest
from unittest.mock import patch

from test_web_write import Client, _events, _make_app, _password_file


HOSTS = """### group
10.0.0.1
10.0.0.2
:remote-ping relay1 behind-the-relay
"""

TERMINAL = '/usr/bin/x-terminal-emulator'


_REAL_POPEN = subprocess.Popen


class Launches:
    """Stands in for subprocess.Popen and records the terminals it opens.

    Anything else goes to the real Popen: starting the listener runs helpers
    of its own (ctypes asks ldconfig), and those are not this test's business.
    """

    TERMINALS = ('x-terminal-emulator', 'xterm')

    def __init__(self, fail=None, code=0):
        self.calls = []
        self.procs = []
        self.fail = fail
        self.code = code

    def __call__(self, argv, **kw):
        if os.path.basename(str(argv[0])) not in self.TERMINALS:
            return _REAL_POPEN(argv, **kw)
        if self.fail is not None:
            raise self.fail
        self.calls.append((list(argv), kw))
        proc = FakeProc(self.code)
        self.procs.append(proc)
        return proc


class FakeProc:
    """A terminal that has exited with *code* — or, for None, is still open."""

    def __init__(self, code):
        self.code = code
        self.waited = threading.Event()

    def poll(self):
        return self.code

    def wait(self, timeout=None):
        self.waited.set()
        return self.code


@pytest.fixture
def display():
    """A display, and no multiplexer: the test must not depend on where the
    suite itself runs (TMUX, STY)."""
    env = {k: v for k, v in os.environ.items() if k not in ('TMUX', 'STY')}
    env['DISPLAY'] = ':0'
    with patch.dict(os.environ, env, clear=True):
        yield


@pytest.fixture
def launches(pb, display):
    fake = Launches()
    with patch.object(pb.XTermBackend, '_find_binary',
                      staticmethod(lambda name: TERMINAL)), \
         patch.object(pb.subprocess, 'Popen', fake):
        yield fake


def _serve(pb, tmp_path, *setup, kiosk=False):
    app = _make_app(pb, tmp_path, HOSTS, kiosk=kiosk)
    for line in setup:
        app._dispatch_cmd(line)
    app._dispatch_cmd(':set web-listen 127.0.0.1:0')
    app._dispatch_cmd(':web start')
    assert app._web_server is not None, _events(app)
    return app


@pytest.fixture
def served(pb, tmp_path):
    """A listener with the button on, and a signed-in browser."""
    app = _serve(pb, tmp_path, ':set web-terminal on')
    try:
        yield app, Client(app).sign_in()
    finally:
        app._web_stop(quiet=True)


@pytest.fixture
def served_off(pb, tmp_path):
    app = _serve(pb, tmp_path)
    try:
        yield app, Client(app).sign_in()
    finally:
        app._web_stop(quiet=True)


def _uid(pb, app, host):
    return next(e.uid for e in app.entries
                if isinstance(e, pb.Monitor) and host in e.host)


def _error(body):
    return json.loads(body)['error']


# ===========================================================================
# What it opens
# ===========================================================================

class TestWhatItOpens:

    def test_it_runs_what_c_runs_in_the_x_terminal(self, pb, served, launches):
        app, c = served
        status, body = c.action(_uid(pb, app, '10.0.0.1'), 'terminal')
        assert status == 200, body
        assert json.loads(body) == {'opened': '10.0.0.1',
                                    'terminal': 'x-terminal-emulator'}
        [(argv, kw)] = launches.calls
        assert argv[:4] == [TERMINAL, '-e', 'sh', '-c']
        assert 'ssh 10.0.0.1' in argv[4]
        assert app._connect_preview(
            next(m for m in app.monitors if m.host == '10.0.0.1')) in argv[4]

    def test_a_relayed_host_goes_through_its_relay(self, pb, served, launches):
        app, c = served
        status, body = c.action(_uid(pb, app, 'behind-the-relay'), 'terminal')
        assert status == 200, body
        [(argv, _kw)] = launches.calls
        assert '-J relay1' in argv[4]
        assert 'behind-the-relay' in argv[4]

    def test_it_owns_no_terminal_of_ours(self, pb, served, launches):
        """§9a: every spawn gets its own session and none of our stdio."""
        app, c = served
        c.action(_uid(pb, app, '10.0.0.1'), 'terminal')
        [(_argv, kw)] = launches.calls
        assert kw['start_new_session'] is True
        for stream in ('stdin', 'stdout', 'stderr'):
            assert kw[stream] is subprocess.DEVNULL, stream

    def test_nothing_from_the_request_reaches_the_command(self, pb, served,
                                                           launches):
        app, c = served
        uid = _uid(pb, app, '10.0.0.1')
        req = urllib.request.Request(
            c.base + f'/api/host/{uid}/terminal?cmd=id', method='POST',
            data=json.dumps({'cmd': 'touch /tmp/pwned'}).encode())
        req.add_header('X-PB-Token', c.csrf)
        req.add_header('Content-Type', 'application/json')
        status, _body = c._go(req)
        assert status == 200
        [(argv, _kw)] = launches.calls
        assert 'pwned' not in ' '.join(argv)
        assert 'id' not in argv[4].split()

    def test_the_x_terminal_even_inside_tmux(self, pb, served, launches):
        """Under tmux the multiplexer would win and split a hidden pane."""
        app, c = served
        with patch.dict(os.environ, {'TMUX': '/tmp/tmux-0/default,1,0'}):
            status, _body = c.action(_uid(pb, app, '10.0.0.1'), 'terminal')
        assert status == 200
        [(argv, _kw)] = launches.calls
        assert argv[0] == TERMINAL

    def test_the_chosen_terminal_is_used(self, pb, served, display):
        app, c = served
        app._dispatch_cmd(':set terminal xterm')
        fake = Launches()
        with patch.object(pb.XTermBackend, '_find_binary',
                          staticmethod(lambda name: f'/usr/bin/{name}')), \
             patch.object(pb.subprocess, 'Popen', fake):
            assert c.action(_uid(pb, app, '10.0.0.1'), 'terminal')[0] == 200
        assert fake.calls[0][0][:2] == ['/usr/bin/xterm', '-e']

    def test_it_is_audited_and_logged_without_the_command(self, pb, served,
                                                          launches):
        app, c = served
        seen = []
        with patch.object(pb.Application, '_kiosk_audit',
                          lambda self, a, d='', principal=None:
                          seen.append((a, d))):
            c.action(_uid(pb, app, 'behind-the-relay'), 'terminal')
        host = next(m.host for m in app.monitors
                    if 'behind-the-relay' in m.host)
        assert ('web-cmd', f'terminal {host}') in seen, seen
        line = [e for e in app.events if 'opened' in e.text][-1]
        assert line.level <= pb.LEVEL_NORMAL
        assert 'x-terminal-emulator' in line.text and host in line.text
        # The event tail is what an anonymous reader sees; the command says
        # how to reach the host, and stays out of it.
        assert 'ssh' not in line.text and '-J' not in line.text

    def test_a_relay_prefix_binding_runs_on_the_relay(self, pb, served,
                                                      launches):
        """A 'c' naming %h, not %d/%J, runs on the host's relay."""
        app, c = served
        app._dispatch_cmd(':bind-key --%d c :mux ssh %h')
        status, body = c.action(_uid(pb, app, 'behind-the-relay'), 'terminal')
        assert status == 200, body
        [(argv, _kw)] = launches.calls
        assert 'ssh -t relay1 ssh' in argv[4], argv[4]

    def test_prog_options_reach_the_command(self, pb, served, launches):
        app, c = served
        app._dispatch_cmd(':prog-options ssh 10.0.0.1 -p 2222')
        assert c.action(_uid(pb, app, '10.0.0.1'), 'terminal')[0] == 200
        [(argv, _kw)] = launches.calls
        assert 'ssh -p 2222 10.0.0.1' in argv[4], argv[4]

    def test_a_host_with_shell_characters_comes_out_quoted(self, pb, served,
                                                           launches):
        app, c = served
        m = next(m for m in app.monitors if m.host == '10.0.0.2')
        m.host = 'x$(id)y'
        uid = m.uid                     # the uid is the name's
        assert c.action(uid, 'terminal')[0] == 200
        [(argv, _kw)] = launches.calls
        assert "'x$(id)y'" in argv[4], argv[4]

    def test_it_changes_nothing_in_the_queue(self, pb, served, launches):
        app, c = served
        c.action(_uid(pb, app, '10.0.0.1'), 'terminal')
        assert len(app._web_queue) == 0


# ===========================================================================
# Refusals, each with its reason
# ===========================================================================

class TestRefusals:

    def test_off_by_default(self, pb, served_off, launches):
        app, c = served_off
        assert app.web_terminal == 'off'
        status, body = c.action(_uid(pb, app, '10.0.0.1'), 'terminal')
        assert status == 403
        assert ':set web-terminal on' in _error(body)
        assert launches.calls == []

    def test_no_session_is_refused_first(self, pb, served, launches):
        app, c = served
        c.cookie = ''
        assert c.action(_uid(pb, app, '10.0.0.1'), 'terminal')[0] == 401
        assert launches.calls == []

    def test_no_csrf_header_is_refused(self, pb, served, launches):
        app, c = served
        assert c.action(_uid(pb, app, '10.0.0.1'), 'terminal',
                        token=None)[0] == 403
        assert launches.calls == []

    def test_no_display(self, pb, served, launches):
        app, c = served
        env = {k: v for k, v in os.environ.items()
               if k not in ('DISPLAY', 'WAYLAND_DISPLAY')}
        with patch.dict(os.environ, env, clear=True):
            status, body = c.action(_uid(pb, app, '10.0.0.1'), 'terminal')
        assert status == 503
        assert 'display' in _error(body)
        assert launches.calls == []

    def test_no_terminal_emulator(self, pb, served, display):
        app, c = served
        fake = Launches()
        with patch.object(pb.XTermBackend, '_find_binary',
                          staticmethod(lambda name: None)), \
             patch.object(pb.subprocess, 'Popen', fake):
            status, body = c.action(_uid(pb, app, '10.0.0.1'), 'terminal')
        assert status == 503
        assert 'x-terminal-emulator or xterm' in _error(body)
        assert fake.calls == []

    def test_a_terminal_that_exits_at_once_with_an_error(self, pb, served,
                                                          display):
        """Started is not opened: a bad display or option exits at once."""
        app, c = served
        fake = Launches(code=1)
        with patch.object(pb.XTermBackend, '_find_binary',
                          staticmethod(lambda name: TERMINAL)), \
             patch.object(pb.subprocess, 'Popen', fake):
            status, body = c.action(_uid(pb, app, '10.0.0.1'), 'terminal')
        assert status == 503
        assert _error(body) == 'the terminal exited at once: code 1'

    def test_a_launcher_that_exits_0_has_opened(self, pb, served, display):
        """gnome-terminal-style launchers hand the window off and exit 0."""
        app, c = served
        fake = Launches(code=0)
        with patch.object(pb.XTermBackend, '_find_binary',
                          staticmethod(lambda name: TERMINAL)), \
             patch.object(pb.subprocess, 'Popen', fake):
            assert c.action(_uid(pb, app, '10.0.0.1'), 'terminal')[0] == 200

    def test_a_terminal_still_open_is_reaped(self, pb, served, display):
        """Nothing is left to Popen.__del__."""
        app, c = served
        fake = Launches(code=None)
        with patch.object(pb.XTermBackend, '_find_binary',
                          staticmethod(lambda name: TERMINAL)), \
             patch.object(pb.subprocess, 'Popen', fake):
            assert c.action(_uid(pb, app, '10.0.0.1'), 'terminal')[0] == 200
        assert fake.procs[0].waited.wait(5)

    def test_a_launch_that_fails_says_why(self, pb, served, display):
        app, c = served
        fake = Launches(fail=FileNotFoundError(2, 'No such file or directory'))
        with patch.object(pb.XTermBackend, '_find_binary',
                          staticmethod(lambda name: TERMINAL)), \
             patch.object(pb.subprocess, 'Popen', fake):
            status, body = c.action(_uid(pb, app, '10.0.0.1'), 'terminal')
        assert status == 503
        assert 'No such file' in _error(body)

    def test_an_unknown_host(self, pb, served, launches):
        _app, c = served
        status, body = c.action('0123456789', 'terminal')
        assert status == 404
        assert 'no such host' in _error(body)
        assert launches.calls == []

    def test_a_host_prog_options_disables(self, pb, served, launches):
        app, c = served
        app._dispatch_cmd(':prog-options ssh 10.0.0.1 --disable')
        status, body = c.action(_uid(pb, app, '10.0.0.1'), 'terminal')
        assert status == 409
        assert "':prog-options' disables 'c'" in _error(body)
        assert launches.calls == []

    def test_an_edit_mode_c_only_pre_fills(self, pb, served, launches):
        app, c = served
        app._dispatch_cmd(':bind-key c :mux ssh %r ...')
        status, body = c.action(_uid(pb, app, '10.0.0.1'), 'terminal')
        assert status == 409
        assert 'only pre-fills' in _error(body)
        assert launches.calls == []

    def test_a_value_that_would_be_an_option_is_refused(self, pb, served,
                                                        launches):
        """The launcher's argument is split before anything quotes it."""
        app, c = served
        m = next(m for m in app.monitors if m.host == '10.0.0.2')
        m.host = '-oProxyCommand=id'
        uid = m.uid                     # the uid is the name's
        status, body = c.action(uid, 'terminal')
        assert status == 409
        assert "'-oProxyCommand=id'" in _error(body)
        assert 'option' in _error(body)
        assert launches.calls == []

    def test_a_value_that_splits_is_refused(self, pb, served, launches):
        """Checked word by word: 'host -x' hid its option inside one value."""
        app, c = served
        m = next(m for m in app.monitors if m.host == '10.0.0.2')
        m.host = 'a -x'
        uid = m.uid
        status, body = c.action(uid, 'terminal')
        assert status == 409
        assert "'a -x'" in _error(body)
        assert launches.calls == []

    def test_a_refused_value_stays_out_of_the_event_tail(self, pb, served,
                                                         launches):
        """The tail is served to anonymous readers, and a value the 'c'
        binding expands beyond the host's own name — its relay, its jump
        chain — says how to reach the estate.  The browser that asked still
        gets it, and the tail still says which host was refused."""
        app, c = served
        app._dispatch_cmd(':bind-key c :mux ssh %d')
        m = next(m for m in app.monitors if 'behind-the-relay' in m.host)
        for planted in ('relay-mark3r -x', '-oMark3r=1'):
            m._ssh_dest = planted
            status, body = c.action(m.uid, 'terminal')
            assert status == 409
            assert planted in _error(body)
            refused = [e.text for e in app.events
                       if 'refused' in e.text and m.host in e.text]
            assert refused, [e.text for e in app.events]
            leaked = [e.text for e in app.events if 'mark3r' in e.text.lower()]
            assert not leaked, leaked
        assert launches.calls == []

    def test_a_host_list_changing_under_the_read_is_answered(self, pb, served,
                                                              launches):
        """An ':edit' racing the request must not drop the connection."""
        app, c = served
        def racing(_entry):
            raise IndexError('list index out of range')
        with patch.object(pb.Application, '_web_terminal_plan',
                          lambda self, entry: racing(entry)):
            status, body = c.action(_uid(pb, app, '10.0.0.1'), 'terminal')
        assert status == 503
        assert 'try again' in _error(body)
        assert launches.calls == []

    def test_a_proxied_request_is_refused(self, pb, served, launches):
        """A reverse proxy says so; the window would open here, not there."""
        app, c = served
        uid = _uid(pb, app, '10.0.0.1')
        for header in ('Forwarded', 'X-Forwarded-For', 'Via'):
            req = urllib.request.Request(
                c.base + f'/api/host/{uid}/terminal', method='POST')
            req.add_header('X-PB-Token', c.csrf)
            req.add_header(header, 'for=192.0.2.9')
            status, body = c._go(req)
            assert status == 403, header
            assert 'proxied' in _error(body), header
        assert launches.calls == []

    def test_not_on_a_routable_listener(self, pb, served, launches):
        """The window would open here, not where the browser is."""
        app, c = served
        assert app._web_terminal_refusal('192.0.2.7')[0] == 403
        port = app._web_server.server_address[1]
        app._web_server.server_address = ('192.0.2.7', port)
        status, body = c.action(_uid(pb, app, '10.0.0.1'), 'terminal')
        assert status == 403
        assert 'loopback' in _error(body)
        assert launches.calls == []

    def test_read_only_refuses_it_too(self, pb, served, launches):
        app, c = served
        app._dispatch_cmd(':set web-commands read-only')
        status, body = c.action(_uid(pb, app, '10.0.0.1'), 'terminal')
        assert status == 403
        assert 'read-only' in _error(body)

    def test_a_refusal_is_audited_by_host(self, pb, served_off, launches):
        app, c = served_off
        seen = []
        with patch.object(pb.Application, '_kiosk_audit',
                          lambda self, a, d='', principal=None:
                          seen.append((a, d))):
            c.action(_uid(pb, app, '10.0.0.1'), 'terminal')
            c.action('0123456789', 'terminal')
        assert ('web-cmd-refused', 'terminal 10.0.0.1') in seen, seen
        # No host to name: the uid it asked for.
        assert ('web-cmd-refused', 'terminal 0123456789') in seen, seen
        assert 'was refused' in _events(app)

    def test_a_session_cannot_bury_the_display_in_windows(self, pb, served,
                                                          launches):
        app, c = served
        uid = _uid(pb, app, '10.0.0.1')
        codes = [c.action(uid, 'terminal')[0]
                 for _ in range(pb._WEB_TERMINAL_MAX + 1)]
        assert codes[:-1] == [200] * pb._WEB_TERMINAL_MAX
        assert codes[-1] == 429
        assert len(launches.calls) == pb._WEB_TERMINAL_MAX

    def test_the_limit_is_per_session_not_per_address(self, pb, served,
                                                      launches):
        """Every client of a loopback listener is 127.0.0.1."""
        app, c = served
        uid = _uid(pb, app, '10.0.0.1')
        for _ in range(pb._WEB_TERMINAL_MAX):
            assert c.action(uid, 'terminal')[0] == 200
        other = Client(app).sign_in()
        assert other.action(uid, 'terminal')[0] == 200

    def test_signing_in_again_does_not_start_a_new_allowance(self, pb, served,
                                                              launches):
        """Each login is a new session; the display has one cap overall."""
        app, c = served
        uid = _uid(pb, app, '10.0.0.1')
        opened = 0
        for client in [c] + [Client(app).sign_in() for _ in range(2)]:
            for _ in range(pb._WEB_TERMINAL_MAX):
                status, body = client.action(uid, 'terminal')
                if status == 200:
                    opened += 1
                else:
                    assert status == 429
                    assert 'on this display' in _error(body)
        assert opened == pb._WEB_TERMINAL_TOTAL_MAX
        assert len(launches.calls) == pb._WEB_TERMINAL_TOTAL_MAX

    def test_the_gate_forgets_keys_whose_window_has_passed(self, pb):
        """A session used once must not keep its entry for the process's life."""
        gate = pb._WebLoginGate(limit=6, window=0.05)
        for key in ('session-a', 'session-b', '*'):
            gate.count_in_window(key)
        time.sleep(0.1)
        gate.count_in_window('session-c')
        assert set(gate._fails) == {'session-c'}

    def test_only_launches_count(self, pb, served, launches):
        app, c = served
        for _ in range(pb._WEB_TERMINAL_MAX * 2):
            assert c.action('0123456789', 'terminal')[0] == 404
        uid = _uid(pb, app, '10.0.0.1')
        assert c.action(uid, 'terminal')[0] == 200


# ===========================================================================
# Who may turn it on, and who sees the button
# ===========================================================================

class TestTheSetting:

    def test_a_browser_cannot_turn_it_on(self, pb, served_off):
        app, c = served_off
        for cmd in (':set web-terminal on', ':web-terminal on'):
            status, _body = c.command(cmd)
            assert status == 403, cmd
            app._web_drain()
        assert app.web_terminal == 'off'
        assert 'web-terminal' not in pb._WEB_SAFE_COMMANDS

    def test_values(self, pb, tmp_path):
        app = _make_app(pb, tmp_path, HOSTS)
        app._dispatch_cmd(':set web-terminal on')
        assert app.web_terminal == 'on'
        app._dispatch_cmd(':set web-terminal off')
        assert app.web_terminal == 'off'
        app._dispatch_cmd(':set web-terminal sometimes')
        assert app.web_terminal == 'off'
        assert "unknown value 'sometimes'" in _events(app)

    def test_it_is_saved_only_when_on(self, pb, tmp_path):
        app = _make_app(pb, tmp_path, HOSTS)
        assert 'web-terminal' not in app._config_text()
        app._dispatch_cmd(':set web-terminal on')
        assert ':set web-terminal on\n' in app._config_text()

    def test_kiosk_refuses_it_typed(self, pb, tmp_path):
        app = _make_app(pb, tmp_path, HOSTS, kiosk=True)
        app._dispatch_cmd(':set web-terminal on')
        assert app.web_terminal == 'off'
        hits = [e for e in app.events
                if 'kiosk' in e.text and e.level <= pb.LEVEL_NORMAL]
        assert hits, _events(app)

    def test_kiosk_refuses_it_from_the_hosts_file_too(self, pb, tmp_path):
        """Unlike web-anonymous: the console refuses the X terminal itself."""
        app = _make_app(pb, tmp_path, ':set web-terminal on\n' + HOSTS,
                        kiosk=True)
        assert app.web_terminal == 'off'

    def test_kiosk_refuses_the_request_whatever_the_setting(self, pb, tmp_path):
        app = _make_app(pb, tmp_path, HOSTS, kiosk=True)
        app.web_terminal = 'on'          # however it got there
        assert app._web_terminal_refusal('127.0.0.1')[0] == 403

    def test_turning_it_on_off_loopback_warns(self, pb, served_off):
        app, _c = served_off
        port = app._web_server.server_address[1]
        app._web_server.server_address = ('192.0.2.7', port)
        app._dispatch_cmd(':set web-terminal on')
        assert 'not on loopback' in _events(app)

    def test_starting_off_loopback_with_it_on_warns(self, pb, tmp_path):
        """Bound on loopback, told it is not: nothing listens on every
        interface for the length of a test."""
        app = _make_app(pb, tmp_path, HOSTS)
        app._dispatch_cmd(':set web-terminal on')
        app._dispatch_cmd(':set web-password-file '
                          + _password_file(tmp_path))
        app._dispatch_cmd(':set web-listen 127.0.0.1:0')
        with patch.object(pb, '_web_is_loopback', lambda host: False):
            app._dispatch_cmd(':web start')
        try:
            assert app._web_server is not None, _events(app)
            assert 'terminal button is not offered' in _events(app)
        finally:
            app._web_stop(quiet=True)

    def test_the_start_line_names_it(self, pb, served):
        app, _c = served
        line = [e.text for e in app.events if 'listening on' in e.text][-1]
        assert 'terminal button: on' in line


class TestTheButton:

    def test_the_state_says_whether_to_draw_it(self, pb, served, served_off,
                                               launches):
        _app, on = served
        _app2, off = served_off
        assert on.state()['terminal'] is True
        assert off.state()['terminal'] is False

    def test_polling_does_not_walk_path_every_time(self, pb, served, display):
        """The state is polled by every browser; the answer is cached."""
        app, c = served
        app._web_terminal_which = None
        asked = []

        def find(name):
            asked.append(name)
            return TERMINAL

        with patch.object(pb.XTermBackend, '_find_binary', staticmethod(find)):
            for _ in range(5):
                assert c.state()['terminal'] is True
            assert asked == ['auto']
            app._dispatch_cmd(':set terminal xterm')
            c.state()
            assert asked == ['auto', 'xterm']   # a new setting is asked at once

    def test_it_is_not_drawn_where_it_cannot_work(self, pb, served, launches):
        app, c = served
        env = {k: v for k, v in os.environ.items()
               if k not in ('DISPLAY', 'WAYLAND_DISPLAY')}
        with patch.dict(os.environ, env, clear=True):
            assert c.state()['terminal'] is False
        port = app._web_server.server_address[1]
        app._web_server.server_address = ('192.0.2.7', port)
        assert c.state()['terminal'] is False

    def test_an_anonymous_reader_is_not_told_and_cannot_use_it(self, pb,
                                                               tmp_path,
                                                               launches):
        app = _serve(pb, tmp_path, ':set web-terminal on',
                     ':set web-anonymous read-only')
        try:
            anon = Client(app)
            assert 'terminal' not in anon.state()
            status, _body = anon.action(_uid(pb, app, '10.0.0.1'),
                                        'terminal', token=None)
            assert status == 401
            assert launches.calls == []
        finally:
            app._web_stop(quiet=True)

    def test_the_page_draws_it_only_when_told(self, pb):
        js = pb._WEB_JS
        assert "canTerminal = !!state.terminal;" in js
        draw = js[js.index('if (canTerminal) {'):]
        assert "button('terminal', 'term', r.uid, 'terminal')" in draw[:200]

    def test_the_page_shows_the_servers_reason(self, pb):
        js = pb._WEB_JS
        act = js[js.index('function act(uid, verb)'):]
        assert 'j.error' in act[:900]
