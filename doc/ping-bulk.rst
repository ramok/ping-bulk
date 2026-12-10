=========
ping-bulk
=========

-------------------------------------------
monitor multiple hosts with continuous ping
-------------------------------------------

:Manual section: 1
:Manual group: User Commands


SYNOPSIS
========

| **ping-bulk** [**-f** *FILE*] [**-l** *LOGFILE*] [**--dns** *MODE*] [**--stats** *MODE*] [**--sort** *MODE*] [**--ping-view** *MODE*] [*HOST* ...]
| **ping-bulk** **-f** *FILE*


DESCRIPTION
===========

**ping-bulk** monitors one or more hosts simultaneously using a
persistent ``ping`` subprocess per host.  Results are shown in a
continuously updated terminal interface with a rolling ping-history
strip, colour-coded status, optional statistics columns, a scrollable
event log, and SSH-based remote monitoring.

The program requires no third-party Python packages.  Only the Python
3 standard library and the system ``ping`` binary (iputils-ping, which
supports ``-O`` and ``-D``) are needed.


INSTALLATION
============

**Requirements:** Python 3.8+, a system ``ping`` binary with ``-O`` and
``-D`` support (iputils-ping ≥ 20121221), a colour-capable terminal.

Via pip::

    # From a local clone
    pip install .

    # Directly from a Git repository
    pip install git+https://github.com/ramok/ping-bulk.git

Single-file copy (no pip required)::

    cp ping-bulk ~/.local/bin/
    chmod +x ~/.local/bin/ping-bulk

or download the raw script straight from GitHub (curl or wget)::

    curl -fsSL https://raw.githubusercontent.com/ramok/ping-bulk/master/ping-bulk \
        -o ~/.local/bin/ping-bulk && chmod +x ~/.local/bin/ping-bulk

The ``install.sh`` script in the repository automates the single-file
install: it verifies that the system ``ping`` supports the required
``-O``/``-D`` flags, downloads the raw script into
``~/.local/bin/ping-bulk`` (overwriting a previous copy), and — when
``~/.local/bin`` is not on ``PATH`` — appends an ``export PATH`` line to
``~/.bashrc`` or ``~/.zshrc``, picked from ``$SHELL``.  Re-running it just
refreshes the installed copy::

    curl -fsSL https://raw.githubusercontent.com/ramok/ping-bulk/master/install.sh | sh


OPTIONS
=======

``-f FILE``, ``--file FILE``
    Read hosts from *FILE* instead of (or in addition to) positional
    arguments.  See **HOSTS FILE** below for the file format.

    *FILE* may be a pipe, such as ``-f <(generate-hosts)``; it is read once at
    start-up.  ``:edit``, ``:reload`` and the multiplexer relaunch refuse for
    it, since a pipe cannot be read again.  ``:source!`` is the form that
    re-runs.  ``-f -`` (stdin) is not supported: stdin is the terminal.

``-l LOGFILE``, ``--log-file LOGFILE``
    Append every event-log entry to *LOGFILE* in real time.
    Overrides any ``:log`` setting in the config file **or** in the hosts
    file; typing ``:log`` interactively still takes effect.
    A leading ``~`` is expanded.

``--dns MODE``
    Set the DNS display mode at startup.
    Valid values: ``off``, ``hostname``, ``ip``.

``--stats MODE``
    Set the stats column at startup.
    Valid values: ``off``, ``Down``, ``Loss%``, ``Avg``, ``Min``,
    ``Max``, ``StDev``, ``RX``, ``TX``, ``XX``, ``All``.

``--sort MODE``
    Set the sort order at startup.
    Valid values: ``none``, ``name``, ``status``, ``latency``.

``--ping-view MODE``
    Set the ping-history display mode at startup.
    Valid values: ``success``, ``rtt``, ``scaled``.

``--log-level LEVEL``
    Set the event-log verbosity at startup.
    Valid values: ``quiet``, ``normal``, ``info``, ``debug``.
    Default: ``normal``.  See **Log levels** under **COMMANDS**.

``-v``
    Increase the log level by one step (can be repeated: ``-vv``, ``-vvv``).
    Applied as an offset on top of ``--log-level`` (or the default).

``-q``
    Decrease the log level by one step (can be repeated: ``-qq``, ``-qqq``).

``--kiosk``
    Start in kiosk mode.  Designed for unattended physical consoles
    (e.g. ``/dev/tty1``).  When not already inside tmux, the process
    relaunches itself in a hardened tmux session using
    ``/etc/ping-bulk/kiosk.tmux.conf``.  Quitting is not prevented, but
    ``Restart=always`` in the systemd unit brings the console straight
    back.  SSH keys are isolated from ``~/.ssh/``, arbitrary commands
    are blocked, the editor is restricted (``rnano``/``rvim``), and
    every command dispatch is logged to syslog.  See
    ``kiosk/README.md`` for full setup instructions and the security
    model.

``--help-full``
    Print the complete built-in manual — every hotkey, ``:command``,
    hosts-file directive, and expansion rule (the same content as the
    ``?`` help overlay inside the app) — and exit.

``--help-example``
    Print a fully commented advanced hosts file demonstrating most
    features and exit.  A good starting point for a new configuration:
    ``ping-bulk --help-example > my.hosts``.

``--dump-hosts``
    Print the hosts file as a simplified, fully expanded inventory and
    exit.  ``:for`` loops, ``:if`` conditionals, ``:let`` variables and
    brace expansion are resolved; the output contains only ``IP  ## name``
    host lines (static ``:resolv`` mappings are merged into the inline
    ``##`` form) and ``##``/``###`` section titles — every other directive
    is omitted.  ``:remote-ping`` targets are flattened to plain host
    lines (the relay is dropped) and ``:source``'d files are spliced in.

``--dump-simple-script FILE``
    Write the same fully expanded configuration to *FILE* as a
    self-executing script and exit.  Unlike ``--dump-hosts``, the other
    directives (``:set``, ``:bind-key``, ``:prog-options``, …) are kept
    verbatim and a ``#!/bin/sh`` bootstrap header is prepended, so the
    result runs directly (``./FILE``).  *FILE* is overwritten when it
    already exists and is marked executable.  Useful for handing a
    working, loop-free configuration to someone who only needs to
    update IPs.

    A *FILE* of ``-`` writes to standard output instead, so the script can
    be piped or redirected::

        ping-bulk -f net.hosts --dump-simple-script - | less
        ping-bulk -f net.hosts --dump-simple-script - > flat.hosts

    ``/dev/stdout``, ``/dev/fd/1``, and ``/proc/self/fd/1`` are accepted as
    spellings of the same thing.  They are recognised by name rather than
    opened, because ``chmod`` on ``/dev/stdout`` follows the symlink: it
    would make whatever standard output points at executable, including a
    plain file the caller merely redirected into.  The executable bit is
    therefore set only when a real file was named.

    Neither form reports success, so the command is quiet in a cron job or
    a Makefile; only real problems (parse warnings, an unwritable target)
    reach standard error.

    Variables are already substituted at this point, so a ``:log
    $SCRIPT_DIR/…`` line is written out expanded and the dumped script
    logs beside the *original* file rather than beside itself.  Edit that
    line by hand if the copy should keep its own log.

``HOST ...``
    One or more host names, IP addresses, or host:port combinations to monitor.
    If a port is specified (e.g. ``example.com:443``), it will perform a TCP
    connection check instead of an ICMP ping. Brace expansion is supported
    (see **BRACE EXPANSION** below).
    Tokens beginning with ``:`` are treated as startup commands
    (same syntax as the interactive ``:`` command line).


KEYBOARD REFERENCE
==================

All keys below are default bindings and can be remapped with
:`:bind-key`` (see **Key bindings** under **COMMANDS**).

Navigation
----------

``q`` / ``Q``
    Quit.

``?``
    Open the built-in help overlay on the **Bindings** tab, which lists every
    active key binding.  ``Tab`` / ``Shift-Tab`` or ``1``-``6`` switch tabs.
    Close with ``q``, ``Q``, or ``Esc``.

``:``
    Open the command line (see **COMMANDS** below).

``j`` / ``k``
    Move host selection down / up.

``↑`` / ``↓``
    Move host selection down / up (same as ``j``/``k``).  With nothing
    selected yet, ``↑`` starts at the last host and ``↓`` at the first.

``G``
    Move selection to the last host.

``gg``
    Move selection to the first host.

``Ctrl-F`` / ``Ctrl-B``
    Scroll the event log forward / backward one page.

``←`` / ``→``
    Scroll the ping-history strip backwards / forwards in time.

``PgUp`` / ``PgDn``
    With a host or a section selected, move the selection up / down by one
    page — as many entries as the host list is showing.  Paging stops at
    the first and last entry instead of wrapping around.  With nothing
    selected, scroll the event log up / down one page instead.

    ``Ctrl-B`` / ``Ctrl-F`` page the event log in both cases, so the log
    stays reachable while a host is selected.  The **Events** header names
    whichever pair currently drives it.

``Space``
    With a section header selected, fold or unfold it **and its
    sub-sections** (as ``zA``), unless that header owns no hosts of its
    own — a pure grouping header is left alone, since folding it would
    hide nothing that ``zA`` does not already reach.  ``Ctrl-Space``
    toggles the selected section only (``za``).  Otherwise, insert a
    timestamped *seen* separator into the event log.

``/``
    Open the search prompt (regex).  When a host is selected, searches
    hostnames; otherwise searches the event log.  Plain text matches as
    a substring; regex metacharacters work too.  ``n`` / ``N`` navigate
    to the next / previous match.  ``Esc`` cancels and clears highlights.
    Press **Tab** inside the search prompt to switch to filter mode.

``f``
    Open the filter prompt.  Type a regex to show only matching hosts;
    non-matching hosts are hidden.  Plain text matches as a substring;
    use regex metacharacters (``\d``, ``|``, ``^``, ``$``, …) for more
    power.  Invalid regex is treated as a literal string.  A full-width
    banner below the column header shows the active filter and match
    count.  Press **Enter** to confirm, **Esc** to cancel (restoring the
    previous filter), **Tab** to switch to search mode.

``F``
    Clear the active host filter immediately.

``Esc``
    Clear the active host filter (if one is set), or clear the host
    selection and return to live ping history.

Display
-------

``D``
    Cycle the DNS display mode forward.
    Modes: ``off`` → ``hostname`` → ``ip``.

``s``
    Cycle the stats column forward.
    Modes: ``off`` → ``Down`` → ``Loss%`` → ``Avg`` → ``Min`` → ``Max`` →
    ``StDev`` → ``RX`` → ``TX`` → ``XX`` → ``All``.

``o`` / ``O``
    Cycle the sort order forward / backward.
    Orders: ``none`` → ``name`` → ``status`` → ``latency``.

``H``
    Cycle the ping-history display mode forward.
    Modes: ``success`` → ``rtt`` → ``scaled``.

``S``
    Cycle sync-history mode on or off (wall-clock-aligned history bars);
    bound to ``:sync-history cycle``.
    In sync mode all hosts share the same time axis; a host that started
    late shows a leading gap instead of appearing shifted.

    A second in which no ping process was running is drawn ``_`` (dimmed)
    rather than left blank.  That covers a host still starting up, an SSH
    connection still being established — several seconds through a jump
    host — and the backoff wait between reconnection attempts::

        127.0.0.1          ............
        relay → 10.0.0.1   ......._____

    Both bars are anchored at *now* on the left, so the marked seconds are
    the oldest.  A blank means the other thing: no sample and no
    explanation.

    These seconds carry no probe, so they are absent from every statistic;
    a recorded reply, a loss or a process error always outranks the marker
    in a cell.  The dense (non-sync) bar is one cell per probe and has no
    empty seconds, so it never shows ``_``.

    **A second holds one cell, and the worse sample wins it.**  Two samples
    can share a second — a relayed host is stamped when its line reaches
    ping-bulk, and ``ssh`` delivers in bursts, so one second gets two lines
    and the next gets none (those are the blanks in a relayed host's sync
    bar).  The ranking is the one a folded section header uses:

        ``?`` (process error) > ``X`` (lost) > ``x`` (late) > ``.`` (reply)
        > ``o`` (expected loss) > ``_`` (no ping running) > blank

    So a loss is never overwritten by a reply that happened to land in the
    same second, and the sync bar of a relayed host shows as many ``X`` as
    the dense bar of the same history.  Two replies rank equal, and there
    the slower one is kept — in the ``rtt`` and ``scaled`` views that is the
    reading the cell shows.

    **A lost probe is dated when it was sent**, not when it was written off.
    ``ping -O`` reports an unanswered probe one interval after it went out,
    ``:set late-grace`` seconds pass on top before the probe is declared
    lost, and the state loop adds up to another half second — so with the
    defaults the verdict is some two and a half seconds younger than the
    probe it describes, and more if *late-grace* is raised.  Sync mode files
    the ``X`` under the second the probe was sent; the newest two or three
    seconds of a failing host therefore stay blank until the verdict is in,
    which is honest — nothing is known about them yet.  A late reply (``x``)
    is dated the same way, for the same reason.

    For a relayed host the correction is approximate: the ``-O`` line is
    timestamped when it reaches ping-bulk, so the recovered send time is off
    by the one-way delay through the jump host — tens of milliseconds, which
    matters only for a probe sent within that margin of a second boundary.

    Since the verdict for a probe can arrive after the replies of later
    probes, the *dense* bar shows such an ``X`` in append order — to the left
    of replies that actually preceded it.  In sync mode the cell is in the
    right second regardless.

``p`` / ``P``
    Toggle pause (freeze the display without stopping pings).

``A``
    Toggle autofold: healthy sections collapse to one line and reopen the
    moment a host in them goes unexpectedly down.  See ``:set autofold``
    under **Folding**.

``l``
    Show the event log full screen; press again to return to the previous
    layout.  A there-and-back peek at the log, rather than cycling around.
    The Events header labels this key ``[l full]`` or ``[l back]`` to match
    what the next press will do.

``Ctrl-L``
    Cycle the screen layout: ``all`` → ``ping`` → ``log`` → ``all``.
    See ``:layout`` under **COMMANDS**.

``W``
    Open the *write event log to file* prompt, pre-filled with the active
    log file when one is set.  If the target file already exists a second
    prompt offers ``[t]runcate`` or ``[a]ppend``.

``X``
    Open the *clear event log* confirmation prompt.

``C``
    Put the SSH command for the selected host on the command line **without
    running it**, so it can be edited first — a different user, an extra
    ``-o``, a port forward.  Press ``Enter`` to run it or ``Esc`` to
    abandon it.

    The text is identical to what ``c`` would run, ``:prog-options`` and the
    relay hop included::

        :mux ssh -l root -J 217.160.7.176 10.111.1.1

``c``
    Open an SSH connection to the selected host in a split pane.  A host
    behind a relay is reached by jumping through it.  See **``c`` hotkey
    (SSH connect)** below.

``t``
    Run ``mtr`` against the selected host in a split pane.  Bound only when
    ``mtr`` is on ``PATH``.  For a host behind a relay the trace runs *on the
    relay*, since the host is not reachable from here — see **Commands that
    run where the host is reachable** below.


COMMANDS
========

Commands are entered at the ``:`` prompt.  The leading ``:`` is
optional when the command is used inside a hosts file.

Quitting
--------

``:q``, ``:quit``
    Quit the application.

Display
-------

Every parameter here follows one rule, and each is both a ``:set`` parameter
and a command of its own — ``:set dns cycle`` and ``:dns cycle`` are the same
command:

+----------------------------+----------------------------------------------+
| Form                       | Effect                                       |
+============================+==============================================+
| ``:set <param>``           | Report the value; change nothing             |
+----------------------------+----------------------------------------------+
| ``:set <param> cycle``     | Step to the next value                       |
+----------------------------+----------------------------------------------+
| ``:set <param> cycle-``    | Step to the previous value                   |
+----------------------------+----------------------------------------------+
| ``:set <param> <value>``   | Set it                                       |
+----------------------------+----------------------------------------------+

The report is worded as the command that would set it — ``dns name+ip`` is
exactly what ``:set dns`` takes — so it can be pasted straight back.  It
appears in the status bar, which is visible at any log level, and is filed in
the event log at ``info``.

A parameter with a free-form value (``stats`` as a column list,
``ssh-options``) cannot be cycled from a list; ``stats`` has its own cycle
through the single-column modes, and ``ssh-options`` says so and stays as it
was.

**Nothing changes state without being asked.**  A bare ``:dns`` used to cycle
and a bare ``:sync-history`` used to toggle, which made a hosts file
order-dependent: a plain ``:sync-history`` line flipped whatever the saved
config held, so the result depended on which file was read first and every
``:edit`` reload flipped it back.  Write the value, or write ``cycle``.

``:set dns [cycle|cycle-|off|hostname|ip|name+ip|ip+name]``
    Report, cycle, or set the DNS display mode.

``:set stats [cycle|cycle-|mode|col,col,…]``
    Report, cycle, or set the stats column.
    Valid single modes: ``off``, ``Down``, ``Loss%``, ``Avg``, ``Min``, ``Max``,
    ``StDev``, ``RX``, ``TX``, ``XX``, ``All``.

    To display multiple custom columns side-by-side, pass a comma-separated
    list of column names.  Valid column names (case-insensitive): ``last``,
    ``down``, ``loss%``, ``avg``, ``min``, ``max``, ``stdev``, ``rx``,
    ``tx``, ``xx``.  The special names ``all`` and ``off`` are not valid in a
    comma list.  A bare comma (``,``) resets to ``off``.

    Examples::

        :set stats last,avg,stdev
        :set stats down,loss%
        :set stats ,

``:set sort [cycle|cycle-|mode]``
    Report, cycle, or set the sort order.
    Valid modes: ``none``, ``name``, ``status``, ``latency``.
    ``reverse`` is kept as an alias for ``cycle-``.

``:set ping-view [cycle|cycle-|mode]``
    Report, cycle, or set the ping-history display mode.
    Valid modes: ``success``, ``rtt``, ``scaled``, or the name of a
    ``:probe`` to show that series instead.

``:set <setting> [cycle|cycle-|value]``
    Generic form that accepts any parameter name.  With no *value*, reports
    what the setting is.  With no *setting* either, opens the **Settings**
    tab of the help overlay.

    Examples::

        :set stats               # → stats last,avg
        :set stats Loss%
        :set dns cycle
        :set log-size 50000

``:pause [cycle|on|off]``
    Report, cycle, or set the global pause.  An unrecognised value is
    rejected rather than treated as a toggle — ``:pause yes`` used to
    unpause a paused fleet.

Event log
---------

``:seen``
    Insert a timestamped *seen* separator into the event log.

``:clear``
    Clear the event log (with confirmation prompt).

``:layout [--toggle] [cycle|cycle-|all|ping|log]``
    Choose how the host list and the event log share the window.  With no
    argument, report the current mode; ``cycle`` steps to the next one (same
    as ``Ctrl-L``).  ``--toggle`` stays a flag with its own meaning — it
    remembers where it came from, which stepping through a list cannot do.

    +------------+--------------------------------------------------------+
    | Mode       | Effect                                                 |
    +============+========================================================+
    | ``all``    | Hosts take the space they need, the log gets the rest  |
    +------------+--------------------------------------------------------+
    | ``ping``   | Host list only — the event log is hidden               |
    +------------+--------------------------------------------------------+
    | ``log``    | Event log only, full height — the host list is hidden  |
    +------------+--------------------------------------------------------+

    In ``all`` the host list is served first, so a list long enough to fill
    the window leaves the log no rows at all.  ``log`` is the way to read the
    log in that situation.  ``ping`` only differs from ``all`` when the hosts
    do *not* fill the window, where it suppresses the log anyway.

    With ``--toggle``, switch to *mode* (default ``log``) or, when already
    there, back to the layout in use before the jump — so one key is a
    there-and-back peek rather than a cycle to walk around.  ``l`` is bound to
    ``:layout --toggle log``.  Coming back from ``log`` returns to ``ping`` if
    that is where you were, not blindly to ``all``.

    Switching to ``log`` clears the host selection: with the host list
    hidden there is no cursor to page, so ``PgUp``/``PgDn`` stay with the
    log.  The mode is shown in the status bar as ``layout:<mode>`` while it
    is not ``all``, and is saved by ``:save-config``.

``:save [--follow] [file]``
    Write the buffered event log to *file* (same as ``W``).

    By default this is a **snapshot**: the file is written and logging is
    left alone.  With ``--follow`` the file also becomes the active
    streaming log, so later events keep landing there — the same thing
    ``:log`` does.

    With no filename a prompt opens, pre-filled with the active log file:

    1. ``Write log to:`` — type a path and press ``Enter``.
    2. Only if the file exists: ``[t]runcate`` or ``[a]ppend``.
    3. ``[w]rite once`` or ``[f]ollow`` — the snapshot/stream choice above.

    ``Esc`` at any step cancels without writing.

    ``Tab`` completes file and directory names at step 1.  A single match is
    filled in; several fill in the longest common prefix and open a list that
    further ``Tab`` presses cycle through (``Shift-Tab`` cycles backwards).
    Directories keep a trailing ``/`` so the next ``Tab`` descends into them.

    A path longer than the terminal is scrolled so its end stays visible — the
    file name is the part worth reading — with a leading ``…`` marking the
    hidden head.

    Naming a directory is refused with an error rather than treated as an
    existing file, and the prompt stays open so the name can be finished.  The saved file always
    contains **all** log levels regardless of the current ``log-level``
    setting, so it stays greppable.

``:log [file|off]``
    With a file path, stream *future* events to that file — it does not
    write the already-buffered log; use ``:save`` for that.  With ``off``,
    disable streaming.  A leading ``~`` is expanded.

    With **no argument**, report the log's health: the active path, how many
    lines this session has appended, the file's size, and — if the last
    append failed — when and why.  A quiet log and a broken one look
    identical from outside, so this is the way to tell them apart (each is one
    line, wrapped here to fit the page)::

        active log file: pb.log; 812 lines written this session;
        file is 66104 bytes

        active log file: pb.log; 2 lines written this session;
        last write FAILED at 12:24:28: PermissionError: [Errno 13]
        Permission denied: 'pb.log'

    A failed append is also reported by itself, once, in the on-screen log —
    it cannot be written to the file it is complaining about.  A later
    successful append reports that the file is writable again, so a gap in
    the file has a matching explanation at both ends.  ping-bulk never stops
    trying: fix the permission or free the space and it resumes on the next
    event.

    The file is written as UTF-8 regardless of the locale ping-bulk was
    started with, so a relayed host's ``→`` and the session banner's em dash
    are written even under ``LANG=C``.

    A ``:log`` in the config file or the hosts file yields to
    ``-l``/``--log-file`` on the command line, and the skipped path is
    reported at ``info`` log level.  Typing ``:log`` interactively always
    takes effect.

``:set log-size <n>``
    Set the maximum number of lines kept in the in-memory event log.
    When the limit is reached the oldest lines are discarded.
    Default: ``10000``.  Example: ``:set log-size 50000``.

Log levels
----------

``:set log-level quiet|normal|info|debug``
    Control which events appear in the event log panel.  The setting is
    applied at *display time*, so changing the level immediately reveals
    or hides previously buffered entries without losing history.  The
    active level is saved by ``:save-config``.

    +-----------+-------+------------------------------------------------------+
    | Level     | Value | What is visible                                      |
    +===========+=======+======================================================+
    | ``quiet`` |   0   | Host status changes only (up / down / recover)       |
    +-----------+-------+------------------------------------------------------+
    | ``normal``|   1   | + warnings and errors  *(default)*                   |
    +-----------+-------+------------------------------------------------------+
    | ``info``  |   2   | + command output, config, settings, resolv entries   |
    +-----------+-------+------------------------------------------------------+
    | ``debug`` |   3   | + key-binding dispatch and all internal events       |
    +-----------+-------+------------------------------------------------------+

    Event lines are colour-coded: errors are shown in red, warnings in
    yellow, and debug-level lines are dimmed.

    A background thread that dies on an exception is reported here as an
    ``error``, naming the thread and the exception, with the traceback at
    ``debug`` level.  Python writes such a traceback to stderr, which under
    curses is painted over by the next redraw and lost — so a worker could
    die silently and take its whole job with it.  Two are worth knowing
    about: the state loop is the only producer of host up/down events, so
    losing it stops the event log dead while the pings, the history and the
    display carry on looking healthy; and a monitor's own loop dying stops
    that host being probed at all.  The state loop additionally survives a
    failure in any single host, reporting it once and carrying on with the
    rest.

    One exception to the table: a ``:command`` **rejected while a config or
    hosts file is being read** is reported at ``normal`` rather than ``info``.
    A line written in a file that then does nothing — an unknown setting, a bad
    value, an unrecognised ``--%x`` guard — is a configuration error the user
    has to see, and at the default level ``info`` would hide it.  Command
    output typed interactively stays at ``info``, since the log is right there
    in front of whoever typed it.

    The level can also be set at startup via ``--log-level`` or the
    ``-v`` / ``-q`` flags (see **OPTIONS**).

Configuration
-------------

``:save-config``
    Save current display settings (dns, stats, sort, history, log) and
    user-defined key bindings to the XDG config file
    (``~/.config/ping-bulk/config``).  Only bindings that differ from
    the defaults are saved; unbinds of default keys are also persisted.

Key bindings
------------

``:bind-key [--mode MODE] [--desc TEXT] [--hint TEXT] [--if-cmd PRG] [--if-sh "CMD"] <key> <command>``
    Bind *key* to *command*.  The key is specified in vim-like notation
    (see **KEY NOTATION** below).  The command is any ``:``-prefixed
    command (e.g. ``:quit``, ``:set dns hostname``).

    Multiple commands can be chained with ``\;``::

        :bind-key x :set stats down \; :set dns hostname

    Append ``...`` (three dots) to the command to enter *edit mode*:
    the command line is pre-filled but not executed, letting the user
    review and modify it before pressing Enter::

        :bind-key t :mux mtr %i...

    Optional flags:

    ``--mode MODE``
        Bind the key in a specific UI layer.  Valid modes:

        ``normal``   Main host list (default).
        ``help``     Help overlay (``?``).
        ``details``  Host details overlay (``Enter``).
        ``command``  ``:`` command line.

        Multiple modes can be given as a comma-separated list, registering
        the same binding in each mode at once::

            :bind-key --mode help,details q :close
            :bind-key --mode normal,help,details q :quit

        When ``normal`` is included, the binding is also registered in the
        main key trie (supports multi-key sequences and context flags).
        When only overlay modes are listed, context flags are ignored.

        A ``details`` binding acts on the overlay's host: its ``%h``, ``%i``
        … are that host's, a ``:mux`` in it gets that host's
        ``:prog-options`` and relay, as a main-view binding does for the
        highlighted host, and its ``--hint`` (else ``[key] --desc``) is named
        in the overlay's footer.  A literal ``%`` there is ``%%``; a variable
        the host lacks runs nothing (a warning in the event log).  When the
        binding leaves a prompt or a pre-filled command line, the overlay
        closes so it can be answered::

            :bind-key --mode details --hint "[t]race" t :mux mtr %r

        Example — close the help overlay with ``h``::

            :bind-key --mode help h :close

    ``--desc TEXT``
        Short description shown in the ``?`` help overlay under
        *Custom bindings*::

            :bind-key --desc "Open MTR trace" t :mux mtr %i

    ``--hint TEXT``
        Short label rendered in the bottom menu bar.  Use ``[x]``
        notation to mark the hotkey character::

            :bind-key --hint "[t]race" t :mux mtr %i

    ``--if-cmd PRG``
        Only register the binding if *PRG* is found in ``PATH``
        (checked via ``shutil.which`` at load time).  When the
        check fails the binding is silently skipped and an
        info-level event is logged.  Multiple ``--if-cmd`` flags
        may be given; all must pass::

            :bind-key --if-cmd mtr --%h t :mux mtr %r

    ``--if-sh "CMD"``
        Only register the binding if *CMD* exits with status 0
        (run via ``sh -c`` at load time, 5 s timeout).  Useful for
        checking file existence or more complex conditions.
        **Blocked in kiosk mode** for security::

            :bind-key --if-sh "man -wW ping-bulk 2> /dev/null" \
                      --mode help m :mux man ping-bulk

    ``--%x`` (context guard)
        Only fire the binding when variable ``%x`` has a value for the
        current selection.  This lets one key mean different things for
        different kinds of host — the built-in ``c`` uses ``--%d`` to
        treat a relayed host differently from a direct one.  Valid
        guards are exactly the variable names listed under **Variable
        expansion** below:

            ``--%h``  ``--%i``  ``--%r``  ``--%d``  ``--%j``
            ``--%p``  ``--%s``  ``--%H``  ``--%R``

        Several may be combined; all must have a value.  Guards apply to
        normal mode only.  An unrecognised guard is rejected and the whole
        binding is dropped — reported at ``normal`` level, so a mistake in
        a hosts file is visible without raising the log level::

            :bind-key --if-cmd mtr --%i T :mux --no-focus mtr %i

        A guard is not always needed: a binding using ``%i`` on a host with
        no resolved IP is simply ignored, with a ``%i: no value`` warning.
        The guard is for when a *different* binding should take over
        instead.

        More specific guards win over less specific ones, and an explicit
        user binding wins over a built-in default of equal specificity.

``:bind-key <key>``
    Query: print what command is bound to *key* in the event log.
    Does **not** remove the binding.

``:unbind-key [--mode MODE] [--%x] <key>``
    Remove a key binding.  If the key had a default binding, the default is
    removed and the unbind is recorded in the saved config as ``:unbind-key
    <key>`` so it survives restart.

``:bind-key``
    List all user-defined key bindings in the event log.

``:probe-source [--name N] [--cmd 'CMD' | --script PATH | --local 'CMD'] [--interval SEC] [--retain N] [--hosts GLOBS] | [--name N] off``
    Command run on each monitored host that prints one ``key=value`` per
    line.  It is wrapped in a loop on the far side and the SSH connection is
    held open, so one connection per host serves every reading and the
    interval is not a cost decision.  A host reached through a relay is
    probed *through* that relay, since the values belong to the host.
    Default interval 60 s; ``--retain`` bounds the samples kept per host.

    ``--hosts`` limits which hosts run the command, as a comma- or
    space-separated list of ``fnmatch`` globs matched against the host name
    and its ':resolv' alias — the same resolution ``:no-alarm`` applies.
    The default is every host.  Undeclared keys are already ignored, but
    that is a display filter: the connection is opened either way, so a file
    describing Linux boards, routers and cameras together needs this to say
    which of them have a shell at all.  The rest would each hold a failing
    connection open on a backoff loop for the life of the run.

    ``--name`` makes it one of several.  Each named source has its own
    command or script, ``--hosts`` scope and interval, and its own connection
    per host; without ``--name`` it is the single unnamed source it always
    was.  ``:probe-source --name N off`` removes one, bare ``:probe-source``
    lists them all.  A key two sources both print is read from both, last
    write wins, so give them different keys.

    ``--local 'CMD'`` (needs ``--name``) runs the command on **this** machine,
    once per round for each matching host, instead of over ssh — for a device
    with nothing to log in to, such as a radio with a JSON-RPC port.  ``%h``
    (host name), ``%i`` (address) and ``%%`` are replaced in each argument.
    The command is split into arguments and run directly, never through a
    shell, so a host name cannot become a command; credentials are the
    command's own business.  It prints the same ``key=value`` lines, and each
    round is bounded by twice the interval (at least 5 s, at most 60 s).
    It needs no ssh login, so ``--disable`` in ``:prog-options ssh`` does not
    exclude a host.  In kiosk mode it follows the declared-not-typed rule and
    the command check below.

    The login is the host's own ``:prog-options ssh`` rule, so a site records
    it once for ``:mux``, ``[c]`` and the probe alike; ``--disable`` there
    means no probe connection either.  A ``ProxyJump`` in such a rule cannot
    displace a relayed host's own chain, which is placed first — ssh keeps
    the first value of a repeated option.

    ``--cmd`` names a command that already exists on the host; ``--script``
    names a **local** file, whose contents are carried inside the remote
    command and run there.  Nothing is installed on the host and nothing is
    left behind: the script is decoded once per connection into a shell
    variable, not written to disk, so there is no temporary file to clean up
    when ssh is killed.  The two are alternatives, not a pair.

    A relative ``--script`` path is resolved against the **hosts file's**
    directory, not the working directory, so a file that names the script
    beside it works wherever ping-bulk is started from.  A leading ``~``
    expands as it does for ``:log`` and ``:save``.

    The script is carried as base64, which is what makes it safe: the payload
    has no ``$``, quote or backslash in it, so the hosts-file variable
    expander, ``shlex`` and the remote shell all pass it through unchanged.
    Writing the same shell inline in ``--cmd`` cannot work — a hosts file
    substitutes ``$name`` at parse time and reads ``$1`` as a ``:for``
    backreference, so most of a real script is emptied or rewritten before it
    is ever sent.  The target needs ``base64`` (coreutils or busybox); where
    it is missing, the remote shell's complaint reaches the event log.
    ``--script`` is capped at 64 KiB, since the whole thing travels as one
    argument.  In kiosk mode the ownership rules above apply to the local
    script file.

    In kiosk mode this may only be declared in the hosts file, not typed at
    the ``:`` prompt, and the command must be an absolute path to a script
    that is not group- or world-writable and has no writable directory on the
    path to it.  Shell metacharacters (``;`` ``|`` ``&`` ``$`` ``>`` and
    backticks) are refused there, since only the first token's ownership can
    be checked.  The connection carries the same SSH isolation flags as
    ``:mux``.

``:probe <name> [--unit U] [--range MIN:MAX] [--warn N] [--crit N] [--on-fail retry|give-up] [--label TEXT] [--combine A,B,C] [--text]``
    ``:probe <name> --hosts GLOBS [--warn N] [--crit N]`` declares nothing;
    it overrides the thresholds for the matching hosts (name or ``:resolv``
    alias).  Rules apply in order and a later one wins per field, so one that
    sets only ``--warn`` leaves ``--crit`` as it was.  Unit, range and label
    stay the probe's own so the columns still line up.  It applies to the
    column, the strip, the overlay and the web view.

    Declare how one key from ``:probe-source`` is displayed.  Keys with no
    declaration are ignored, so a single site-wide script can serve hosts
    that show different subsets.  ``--range`` sizes the history-strip cell,
    ``--warn``/``--crit`` colour every view, and ``--unit`` labels the column
    and the overlay.

    In the strip (``:set ping-view <name>``) a cell holds the **reading
    itself**, right-aligned in a field sized from ``--range`` — ``28``, not a
    0-9 bucket of it — the way the ``rtt`` view prints a latency, and the
    **newest sample is leftmost**, as it is for ping.  Cells are coloured by
    ``--warn``/``--crit`` like the column, so a probe with no thresholds is
    uncoloured rather than judged by a latency palette.  The details overlay
    keeps a one-column-per-sample sparkline, which reads left to right and
    says so with ``^ 38 min ago … now ^``.  ``--label`` sets the column header, which otherwise is the
    name with its first letter capitalised — that suits ``temp`` and not an
    acronym, where ``gps`` would head a column ``Gps``.  The label is
    presentation only: ``:set stats`` and ``:set ping-view`` still take the
    name the probe command emits.

    ``--combine`` makes one column out of several readings, joined with
    ``/``, instead of one header per value::

        :probe gpsall --combine gps,gpsoff,gpssat --label 'GPS s/off/sat'
        :set stats gpsall            # -> GPS s/off/sat
                                     #    0/0/29

    Three related numbers then cost one column rather than three headers each
    wide enough to name itself.  A member with no reading shows ``-`` and a
    failed one ``err``, in place, so the cell says which field is missing —
    except when *every* field agrees and carries no reading, where the cell
    collapses to a single ``-`` or ``err``: on a fleet where four hosts of
    fifty carry the sensor, ``-/-/-`` on the other forty-six is punctuation
    saying what one ``-`` says.
    The column takes the colour of its **worst** member — one bad field cannot
    hide behind two good ones — and "nothing read yet" outranks "fine", since
    a dim cell says a field is missing where a green one would not.

    A group has no reading of its own, so the flags that describe one
    (``--unit``, ``--range``, ``--warn``, ``--crit``) are refused on it and
    belong on the members, which carry their own.  ``--label`` is the header,
    used as written and with no unit appended.  A member that has no ``:probe``
    of its own gets a plain one, so ``--combine`` alone is enough; an explicit
    declaration, before or after, is the one that carries the thresholds.
    ``:set ping-view`` needs a single series and so names a member, not the
    group; the details overlay likewise shows the members.

    ``--text`` keeps the reading as the words the command printed — a
    receiver's mode, the bands it tracks, a firmware string — rather than a
    number::

        :probe tualmode --text --label Mode
        :set stats tualmode          # -> Mode
                                     #    ANTIJAM

    It is a column and one line in the details overlay, under ``Text
    probes:`` (``Mode:  ANTIJAM   (4s ago)``), and nothing more: a word has
    nothing to scale, colour by a threshold or draw, so ``--unit``,
    ``--range``, ``--warn``, ``--crit``, ``--combine`` and ``--hosts`` are
    refused beside it, a ``--combine`` group refuses it as a member (whichever line comes
    first), and ``:set ping-view`` refuses it.  Only the latest value is kept.
    ``-`` is a failed read, ``err``, as a non-number is for a number probe;
    an empty value (``mode=``) clears the reading, so its line goes as if
    never read — a source that fills fixed slots empties the ones it no longer
    needs.  A character that is not printable becomes ``?``, and the
    text is cut at 80 characters.  The details overlay widens for the line
    rather than wrapping it.  What the command prints reaches every reader of
    the web view, an anonymous one under ``:set web-anonymous read-only``
    included: print a fact, never a secret.

    **Declare a probe before the** ``:set stats`` **that names it.**  A hosts
    file is read top to bottom, and a column that is neither a built-in stat
    nor an already-declared probe refuses the whole line, leaving the columns
    as they were.

    A probe never changes host status: a host at 95 °C that answers ping is
    still UP.  ``-`` means nothing has been read yet, ``err`` means the read
    or the connection failed.  With ``--on-fail give-up`` polling stops after
    three failed rounds — the behaviour ``no-rt`` has for clocks — and the
    details overlay says so; the default keeps retrying, which costs nothing
    while the connection is open.

    The value appears in three places::

        :set stats temp          # a column, latest value
        :set ping-view temp      # the history strip, one cell per reading
        Enter on a host          # current value, spread, and a sparkline
                                 # (a --text probe: its text and age)

    See ``doc/custom-probes.md`` for the design and the alternatives weighed.

``:set ssh-options <flags> | default | none``
    SSH options for the connections **ping-bulk makes itself** — running
    ``ping`` on a relay, reading a ``:probe``, taking a clock reading.
    Sessions opened by ``c``, ``C`` or ``:mux ssh`` are deliberately not
    affected: those are interactive, where X11 or agent forwarding may be
    exactly what is wanted.  Use ``:prog-options ssh`` for those.

    The default answers two things a monitoring connection never needs, both
    of which a ``Host *`` block in ``~/.ssh/config`` commonly turns on::

        -o ForwardX11=no -o ForwardX11Trusted=no
        -o ClearAllForwardings=yes

    ``ForwardX11`` makes every connection ask the relay for an X11 channel;
    a relay without ``xauth`` refuses and logs *X11 forwarding request
    failed on channel 0* once per host.  ``ClearAllForwardings`` stops a
    ``LocalForward`` meant for an interactive session from being set up once
    per monitored host, where the first to bind holds the port.

    **Log level.** ``-o LogLevel=ERROR`` is added to every connection
    ping-bulk opens, unless you name ``LogLevel`` yourself here or in the
    ``:remote-ping`` arguments.  ssh's *notices* are per connection while
    ping-bulk opens one per host, so each arrives as many times as there are
    hosts: *Warning: Permanently added '<relay>' to the list of known
    hosts.* comes once per host on every startup — and on every reconnect
    for ever with a ``UserKnownHostsFile=/dev/null`` in ``ssh_config``,
    where every connection is then a first connection.  ``ERROR`` still
    carries everything that decides anything — *permission denied*, *host
    key verification failed*, *kex_exchange_identification*, *channel N:
    open failed* — so fatal-error classification is unaffected.  Write
    ``-o LogLevel=INFO`` to get the notices back.

    Like the sharing flags below, it is applied *outside* this setting, so
    replacing the value here does not switch it off.  Naming ``LogLevel`` in
    the value does.

    **Connection sharing** is deliberately not part of that default, because
    the right answer differs by connection kind:

    +----------------------+--------------------------+---------------------+
    | Connection           | Reaches                  | Sharing             |
    +======================+==========================+=====================+
    | ``ping``             | the relay                | ``ControlMaster=no``|
    +----------------------+--------------------------+---------------------+
    | clock probe (drift)  | the relay                | ``ControlMaster=no``|
    +----------------------+--------------------------+---------------------+
    | ``:probe-source``    | the host itself          | shared master       |
    +----------------------+--------------------------+---------------------+

    Many monitored hosts share one relay, and sharing *those* onto a single
    master is a trap rather than an optimisation: ``sshd``'s ``MaxSessions``
    defaults to **10**, so behind a relay carrying more hosts than that the
    eleventh onwards is refused with *Session open refused by peer*.

    Declining it takes both ``-o ControlMaster=no`` **and**
    ``-o ControlPath=none``.  ``ControlMaster=no`` is the *client* mode, not
    "off": ssh_config(5) says additional sessions connect to an existing
    socket *with ``ControlMaster`` set to no*, so on its own it makes every
    connection join whatever master the user's own ``ControlPath`` points at.
    ``ControlPath=none`` is the documented way to disable sharing.  It also
    stops them racing for that path — the losers of such a race log
    *ControlSocket … already exists, disabling multiplexing*.

    A probe reader is the opposite case: one endpoint per host, reconnecting
    whenever its remote loop restarts, so a master turns each reconnection
    into a channel instead of a fresh handshake and authentication.  Its
    socket goes in ``$XDG_RUNTIME_DIR/ping-bulk/`` — already private,
    on tmpfs, and cleared at logout so no stale socket survives — falling back
    to ``$XDG_CACHE_HOME/ping-bulk/`` (or ``~/.cache/ping-bulk/``) and then
    ``/tmp/ping-bulk-<uid>/``, each created mode ``0700``.  The directory is
    private for a reason beyond tidiness: SSH options are decided by the
    *master*, so a socket anything else could join would impose this
    connection's ``ForwardX11=no`` on a later session that reused it.

    Naming any ``Control*`` option in ``:set ssh-options`` turns all of this
    off and uses yours instead, for every connection kind.

    ``ForwardAgent`` is deliberately absent from the default — it is how the
    next hop authenticates in a multi-jump chain, so it stays under the
    control of ``~/.ssh/config``.

    A change applies to connections started from then on; those already
    running keep the options they were started with until they reconnect.
    Saved by ``:save-config`` when not the default.  In kiosk mode the same
    blocklist as ``:remote-ping`` applies, since an option here reaches every
    monitoring connection.

``:no-alarm [--remove|--mark|--unmark|--toggle] <host|glob>``
    Mark hosts where a lost reply is **expected** rather than a fault: a
    device that is normally switched off, or one that drops ICMP.  A red
    ``X`` every second and a permanently red section header is noise, not
    information.

    A marked host draws a dim ``o`` in the history strip instead of a red
    ``X``, is counted apart in a section badge (``8↑/1↓/1○``), and logs its
    up and down events at ``info`` rather than the default level — still
    recorded, so the log file stays greppable, without filling the visible
    log with expected silence.

    Not yellow, and not only a colour: yellow already means *answered,
    slowly* in that strip (``x`` for a late reply, ``5``-``9`` for 50-90 ms),
    and a colour-only difference is lost in a screenshot, in a log, and to
    anyone colourblind.

    Patterns are ``fnmatch`` globs matched against the displayed name and the
    ``:resolv`` alias, as ``:prog-options`` patterns are.  Three equivalent
    ways to mark, all usable in a hosts file::

        :no-alarm *-power-switch      # a glob
        ~10.0.3.99                    # a leading '~' on a host line
        :with no-alarm                # block form
            *-cam*
        :end

    ``~`` combines with the optional marker ``?`` in either order, and works
    inside a ``:for`` body and a ``:with remote-ping`` block.  With no
    argument, lists the active rules; ``--remove`` drops one.

    ``:set no-alarm-release on`` (default ``off``) lifts a mark declared by a
    glob or ``~`` the first time the host answers: the event is logged at the
    normal level as ``host up (no-alarm released)`` (or ``host recover …``),
    and the host is watched like any other from then on, including after an
    ``:edit`` or ``:reload``.  A decision made with ``o`` or ``--mark`` is
    never lifted.  It is off by default because a device that comes and goes
    by design would otherwise raise the alarm the mark exists to prevent.

    ``--toggle`` (bound to ``o``) records a decision about the **selected
    host alone**, kept apart from the globs above.  So turning off a host
    that a glob marked leaves that glob in force for every other host it
    covers, and the press outlives an ``:edit`` reload — which resets the
    rules the file declares, so that deleting a ``:no-alarm`` line takes
    effect.  Where both apply, the key press wins: it is the more recent
    decision.

    ``--mark <host>…`` and ``--unmark <host>…`` set the same per-host
    decision by name, and are what ``:save-config`` writes, so a toggled host
    survives a restart.  ``--remove`` cannot serve here: it deletes a *glob*,
    which would unmark every host that glob covers.  ``:no-alarm`` with no
    argument lists the globs and these overrides separately.

    **Inside a ``:with`` block, use ``~`` rather than the command.**  Like
    ``:resolv`` and ``:prog-options``, a ``:no-alarm`` *command* is refused
    inside one::

        :with remote-ping ses-wg-video
            ~10.123.1.20  ## sh1-power-switch     # this works
            :no-alarm *-power-switch              # this is an error
        :end

    The block only accepts host lines (and a nested ``:remote-ping``), because
    a command there usually means a missing ``:end`` — and carrying on would
    quietly turn every following host into a relayed one.  The error says so.
    Put the glob rule before the block instead; since patterns match the
    ``:resolv`` alias, one rule outside covers relayed hosts declared inside.

    This is **presentation only**.  The host is still down: ``alive`` stays
    factual, loss statistics still count the misses, and a process error
    still shows ``?``.  What changes is how loudly it is reported.

    Fold decisions follow the same rule.  A marked host that is down neither
    holds its section open under ``:set autofold`` nor stops ``z[`` from
    folding it: a section whose hosts are all either answering or expected to
    be silent counts as healthy.  A marked host whose ping *process* failed
    still counts as down, so a mistyped address cannot fold itself out of
    sight.

``:set ssh-connect-rate <n>``
    SSH connection attempts per second, per endpoint.  Default: ``5``.
    ``0`` removes the limit.

    ping-bulk opens one connection per monitored host, and without a limit it
    opens them all at once — twenty relayed hosts spawn twenty ``ssh``
    processes within milliseconds.  ``sshd``'s ``MaxStartups`` defaults to
    ``10:30:100``, meaning it starts refusing at ten concurrent
    *unauthenticated* connections, so a relay carrying dozens of monitored
    hosts drops a share of them at every startup with *kex_exchange_
    identification: read: Connection reset by peer*.  Those hosts recover
    through the usual backoff, several seconds late.

    Key authentication clears in well under a second, so pacing the attempts
    keeps the concurrent count far below the limit without any multiplexing.
    At the default a 54-host relay is fully up in about eleven seconds.

    The budget is **per endpoint**, and the endpoint is the host actually
    authenticated to — with ``-J`` that is the jump host, not the final
    target.  Hosts behind one relay therefore share a budget, matching
    ``MaxStartups`` being per-daemon, while hosts on different relays never
    wait for each other.  A directly pinged host contacts no daemon and is
    never paced.

    The limit applies to reconnections as well as startup, which is the reason
    it is a rate rather than a one-off stagger: a relay restart has every
    monitor behind it retry at once.

    Every connection ping-bulk opens for itself is paced: the monitoring
    ``ping``, a ``:probe-source`` reader, the remote-clock probe behind the
    *Drift* column, and the one ``uname -s`` that identifies a relay's OS.

    The clock probe is the one to watch on a large relay, because its bursts
    repeat: each host schedules its next probe one interval after the last,
    so the probes stay in step and all of them come due on the same tick.
    Dozens at once are enough to trip ``MaxStartups`` on the shared hop and
    stall the monitoring connections behind it, which the stale-child
    watchdog answers by restarting them.  Pacing spreads the burst; raising
    ``:set clock-interval`` spreads it further, and a ``:set stats`` without
    ``drift``/``rtime`` stops the probes entirely.

``:set late-grace <seconds>``
    How long a probe reported unanswered by ``ping -O`` may still be
    answered before it counts as lost.  Default: ``1``.

    **Late replies.**  ``ping -O`` prints ``no answer yet for icmp_seq=N``
    as soon as the *next* request goes out, so its deadline is the ping
    interval (1 s) — not ``-W``.  A host whose RTT exceeds that interval
    therefore has every probe reported unanswered and then answered a
    moment later.  ping-bulk pairs the two by ``icmp_seq``: such a probe
    is a single reply, drawn ``x`` (yellow) instead of ``.``, counted as
    one success, and it never marks the host down.

    A probe still unanswered *late-grace* seconds after the ``-O`` line is
    written off as genuinely lost — drawn ``X``, counted in ``XX``, and the
    host goes down.  So the effective tolerance is the ping interval plus
    this value: the default catches replies up to about 2 s.

    Raising it tolerates slower hosts but delays down-detection by the same
    amount; lowering it detects outages sooner at the cost of drawing very
    slow hosts as down.  Saved by ``:save-config`` when not the default.

    The delay affects when a loss is *known*, not where it is drawn: sync mode
    dates the ``X`` at the second the probe was sent, so raising this value
    does not slide the history bar out of step with the other hosts.  It does
    leave the newest seconds of a failing host blank for longer — nothing is
    known about them yet.  See ``S`` under **KEYBOARD REFERENCE**.

``:set multikey-timeout <ms>``
    Set the multi-key timeout in milliseconds (0–2000).
    Default: ``0`` (wait forever for the next key in a multi-key sequence).
    When non-zero and a pressed key has both a binding and longer
    sequences starting with it, wait *ms* milliseconds for a follow-up
    key; if none arrives, execute the single-key binding.

**Key notation**

+--------------------------+-----------------------------------+
| Notation                 | Meaning                           |
+==========================+===================================+
| ``a``, ``1``, ``/``      | Single characters                 |
| ``za``, ``gg``           | Multi-key sequences               |
| ``<C-x>``                | Ctrl+x                            |
| ``<C-Space>``            | Ctrl+Space                        |
| ``<CR>``                 | Enter                             |
| ``<Esc>``                | Escape                            |
| ``<Space>``              | Space bar                         |
| ``<Tab>``                | Tab                               |
| ``<BS>``                 | Backspace                         |
| ``<Up>`` ``<Down>``      | Arrow keys                        |
| ``<Left>`` ``<Right>``   | Arrow keys                        |
| ``<PageUp>`` ``<PgDn>``  | Page navigation                   |
| ``<Home>`` ``<End>``     | Home / End                        |
+--------------------------+-----------------------------------+

**Variable expansion** (expanded at keypress time)

+-------------------+-------------------------------------------------------+
| Token             | Expands to                                            |
+===================+=======================================================+
| ``%h``            | Selected host display name                            |
+-------------------+-------------------------------------------------------+
| ``%i``            | Selected host IP (resolved)                           |
+-------------------+-------------------------------------------------------+
| ``%r``            | Connectable target: static ``:resolv`` IP if set,     |
|                   | otherwise the display hostname                        |
+-------------------+-------------------------------------------------------+
| ``%d``            | SSH destination (``SshPingMonitor`` only, e.g.        |
|                   | ``user@gateway``)                                     |
+-------------------+-------------------------------------------------------+
| ``%j``            | Jump host(s) (``SshPingMonitor`` only, from ``-J``    |
|                   | flags; space-separated by default)                    |
+-------------------+-------------------------------------------------------+
| ``%J``            | The whole chain that reaches the selected host: its   |
|                   | jump hosts followed by the relay.  Absent when there  |
|                   | is nothing to jump through, which is why the ``c``    |
|                   | binding writes ``%{J?-J %{J:,} }`` — see below        |
+-------------------+-------------------------------------------------------+
| ``%H``            | All hosts in section (space-sep)                      |
+-------------------+-------------------------------------------------------+
| ``%R``            | All hosts in section using ``%r`` logic (space-sep)   |
+-------------------+-------------------------------------------------------+
| ``%p``            | Port number (TCP monitor only)                        |
+-------------------+-------------------------------------------------------+
| ``%s``            | Section title                                         |
+-------------------+-------------------------------------------------------+
| ``%%``            | Literal ``%``                                         |
+-------------------+-------------------------------------------------------+

Custom separator: ``%{H:,}`` for comma, ``%{H:\n}`` for newline.
The same syntax applies to list variables: ``%{j:,}`` joins jump hosts
with a comma, which is the form ``ssh -J`` expects for multiple hops.
Note that repeating the flag instead (``%{j: -J }``) does *not* work:
``ssh`` uses the first value of a repeated option, so ``-J a -J b``
silently ignores ``b``.

Conditional variable expansion
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``%{var?template}``
    Expands *template* if *var* is set (non-empty), otherwise produces
    an empty string.  Inner ``%``-variables inside *template* are also
    expanded.  This is useful to build flags that should only appear
    when an optional value is present::

        %{j?-J %{j:,}}

    When jump hosts exist this produces ``-J host1,host2``; when there
    are no jump hosts it expands to nothing.

If a required variable is unavailable (e.g. ``%p`` on an ICMP host),
the keypress is ignored and a warning is shown in the event log.

Examples::

    :bind-key t :mux mtr %i
    :bind-key x :set stats down \; :set dns hostname
    :bind-key gt :select first
    :bind-key <C-p> :pause cycle

Hosts and DNS
-------------

``:ping HOST[:port]``
    Add a new host or TCP port to monitor interactively.

``:source <file>``
    Load hosts and commands from the specified file.

``:source! [--timeout SEC] <command...>``
    Run a command and read what it prints as a hosts file: hosts, ``##``
    sections and every directive (``:let``, ``:prog-options``,
    ``:probe-source``, ``:probe``, ``:resolv``...).  The command is split
    like a shell would but **not** run by one, has no stdin and no
    terminal, and is killed after ``--timeout`` (default 30 s, at most 300 s)
    or after 4 MiB of output.  Its stderr goes to the event log.

    One-shot: it runs when the line is read and again on every reload
    (``:edit`` or ``:reload``).  A host it stopped printing is dropped by the
    reload like one deleted from a file.  If it fails — non-zero exit,
    timeout, too much output — nothing new is loaded, the reason is shown, and
    the hosts it printed last time are kept.  Under ``--kiosk`` it must be
    declared in the hosts file, and the command is checked like a
    ``:probe-source`` one.

    A reload runs the file's ``:source!`` commands first, in the background:
    the hosts on screen keep pinging under a ``RELOAD`` banner that shows the
    seconds so far and what the command last said it is doing, and the new
    hosts appear once every command is done.  Ctrl-C abandons the reload
    (the command is killed, the hosts on screen stay).  The command finds
    ``PING_BULK_PROGRESS=1`` in its environment; a line ``progress: <text>``
    on its stderr is that banner's text and never reaches the event log.  A
    shell script reports progress with::

        [ -n "$PING_BULK_PROGRESS" ] && echo "progress: sweeping eth1" >&2

``:reload``
    Re-read the hosts file in place, without an editor; ``:source!`` commands
    run again, in the background (see ``:source!``): a second ``:reload``
    while they run is refused, Ctrl-C abandons it, and the new hosts wait for
    an open overlay or prompt to close.  Unchanged hosts keep their
    connections; a probe reader that
    gave up after a fatal ssh error is started again, once — if the cause is
    still there it gives up again (see the ``probe:`` line in the events).
    Not available for a hosts file read from a pipe.

``:dump-script [--hosts-only] [--force] <file>``
    ``--dump-simple-script`` from the running program: write the expanded hosts
    script to *file* (mode +x, ``#!/bin/sh`` header).  A ``:source!`` line is
    replaced by what it printed the last time it ran, so a generated fleet is
    saved as the list on screen; nothing is run.  Hosts come from the hosts
    file as it is on disk (or the command line when there is none), so hosts
    added at the ``:`` line are not in it.  An existing file is refused unless
    ``--force``.  ``--hosts-only`` writes just hosts and section titles, like
    ``--dump-hosts``.  There is no ``-`` for stdout.

``:resolv <ip-pattern> <hostname-template>``
    Register a static name↔IP mapping.  *ip-pattern* may use brace
    expansion.  Back-reference placeholders in *hostname-template* are
    substituted for each expanded IP:

    * ``$N`` / ``${N}`` — value produced by brace
      group *N* (1-based).
    * ``$0`` — the full expanded IP address for this iteration.

    Mappings work for both local ping targets and SSH destinations.
    When using ``user@hostname`` format with ``:remote-ping``, the hostname
    portion is resolved while the username is preserved.

    Examples::

        :resolv 10.0.1.{1..4} leaf-sw$1

    Registers ``10.0.1.1``→``leaf-sw1``, ``10.0.1.2``→``leaf-sw2``,
    etc., so those IPs display with meaningful names and the ``ping``
    subprocess is also given the IP directly. ::

        :resolv 10.{1..4}.{1..2} dc$1-rack$2

    Two brace groups: ``10.1.1.0``→``dc1-rack1``, ``10.1.2.0``→``dc1-rack2``,
    ``10.2.1.0``→``dc2-rack1``, etc.  (8 mappings total from a single line.) ::

        :resolv 192.168.1.10 remote-server
        :remote-ping user@remote-server localhost

    The SSH destination becomes ``user@192.168.1.10`` while preserving
    the username.

``:resolv-port <port> <service>``
    Register a static port↔service mapping, overriding default names from
    ``/etc/services``. This affects how TCP ports are displayed in the UI.

    Examples::

        :resolv-port 8080 http-alt
        :resolv-port 8443 https-alt

Monitoring via SSH
------------------

``:remote-ping [--os <os>] [ssh-opts] <relay> <target>``
    Add a monitor that runs ping on the remote machine *relay* via
    ``ssh -o BatchMode=yes``.  *ssh-opts* may include any SSH flags
    (e.g. ``-J bastion``).  The last token is always the ping target;
    everything before the last token is the SSH command line.

    ``--os`` names the operating system the relay runs — ``auto`` (the
    default), ``linux``, ``freebsd`` or ``mikrotik`` (alias
    ``routeros``) — which decides the ping command and how its output is
    read: ``ping -O -D`` on Linux, plain ``ping`` on FreeBSD/OPNsense,
    ``/ping`` on RouterOS.  With ``auto`` the relay is probed once with
    ``uname -s`` on the first connection (RouterOS gives itself away by
    answering ``bad command name``); the answer is cached for the run, and
    the flag beats any ``:relay-os`` rule.  See `Relay operating systems`_
    for what each OS can and cannot report.

    Examples::

        :remote-ping user@remote 8.8.8.8
        :remote-ping -J bastion ops@remote-a 10.10.0.1
        :remote-ping --os mikrotik admin@192.168.190.9 10.0.0.197

``:with remote-ping [--os <os>] [ssh-opts] <relay>``
    Open a remote-ping block.  Every plain host line that follows (until
    ``:end``) is automatically wrapped as
    ``:remote-ping [--os <os>] [ssh-opts] <relay> <host>``.  ``:for``
    loops may appear inside the block.  Only valid inside a hosts file.

    Example::

        :with remote-ping -J bastion.example.com ops@remote-a
            10.10.0.{1..4}
            :for sensor-{1..3}
                10.10.1.$1
            :end
        :end

``:relay-os [--remove] <host|glob> <auto|linux|freebsd|mikrotik>``
    Declare the OS of every relay matching the pattern, instead of writing
    ``--os`` on each ``:remote-ping``.  Patterns are ``fnmatch`` globs
    matched against the relay destination (with and without ``user@``) and
    its ``:resolv`` alias, the same resolution ``:no-alarm`` applies to
    hosts; the last matching rule wins, and an ``--os`` flag on the
    directive itself beats any rule.  ``:relay-os <glob> auto`` also
    forgets a cached detection answer, so the matching relays are probed
    again on their next connection.  With no argument, lists the current
    rules.  Saved by ``:save-config``.

    Example::

        :relay-os *-router    mikrotik
        :relay-os tent-router freebsd

.. _Relay operating systems:

Relay operating systems
~~~~~~~~~~~~~~~~~~~~~~~

Not every feature is available through every relay OS, because the three
pings differ in what they report.  What each one can do:

======================  =====================  ==========================  ==========================
Feature                 linux (iputils)        freebsd / OPNsense          mikrotik RouterOS
======================  =====================  ==========================  ==========================
Per-probe loss report   yes (``-O``)           no; losses come from        yes (``timeout`` rows)
                                               silence at ~1/s, corrected
                                               by the next reply's
                                               icmp_seq
Remote ``-D`` stamps    printed, and ignored   not available (``-D``       not available; receipt
                        over ssh in favour of  there sets Don't            time is used
                        local receipt time     Fragment)
Late-reply detection    yes (icmp_seq          no; a slow reply is         a timed-out probe becomes
                        pairing)               recorded as a normal one    a loss after
                                                                           ``late-grace``
Drift / RTime column    yes, via               not available; the column   not available; the column
                        ``-T tsandaddr``       reads ``no-remote-time``    reads ``no-remote-time``
``:probe-source``       yes                    yes; the loop runs under    only if RouterOS ssh
                                               ``sh -c``, so a csh login   forwarding is enabled
                                               shell is fine               (see below)
Stale-child watchdog    restarts after 3       never restarts for          restarts after 3 silent
                        silent windows         silence; a wedged link is   windows — ``/ping`` prints
                                               caught by ssh keepalive     a row every second
======================  =====================  ==========================  ==========================

Two RouterOS notes.  A MikroTik used as a **jump hop** (``-J``) must have
ssh forwarding enabled — ``/ip ssh set forwarding-enabled=both`` — or every
connection through it fails with ``administratively prohibited``; when that
error appears, ping-bulk logs the tip alongside it.  And a FreeBSD relay
gets ``ServerAliveInterval=5`` added to its ssh connection (unless your
``:set ssh-options`` already names a ``ServerAlive*`` option): with no
``-O`` output to watch, a dead link would otherwise be indistinguishable
from a down target, so ssh itself is made to notice and exit.

``:with prog-options <prog>``
    Open a :prog-options block for *prog*.  Every non-directive line
    until ``:end`` is treated as ``<glob> [opts|--disable]``
    and applied as ``:prog-options <prog> <glob> [opts]``.
    Only valid inside a hosts file.

    Example::

        :with prog-options ssh
          *.internal.example.com  -o ProxyJump=bastion
          *-router                -l admin
          restricted.example.com  --disable
        :end

Help
----

``:help [tab-number]``, ``:man [tab-number]``
    Open the built-in help overlay, or switch tab when it is already open.
    With no argument the *Interactive* tab is shown; ``?`` opens the
    *Bindings* tab instead.

    *tab-number* is exactly as printed in the tab bar and as bound to the
    number keys in the overlay::

        1 Interactive   2 Hosts file   3 Example
        4 Commands      5 Bindings     6 Settings
        7 Probes        (only when a ':probe' has been declared)

    The *Probes* tab lists what each probe reads — its range, thresholds, unit
    and the column header it draws — because those come from the hosts file and
    nothing else in the overlay can know them.  It is appended rather than
    inserted, so the six standing tabs keep their numbers.

    A tab name or any unique prefix works too, so ``:help bindings`` and
    ``:help bind`` both reach *Bindings*.  ``next`` and ``prev`` cycle.

    Opening the overlay starts every tab at the top; switching tabs while it
    is open preserves each tab's scroll position.

    Inside the overlay, ``Tab`` / ``Shift-Tab`` cycle tabs and ``1``-``6``
    jump straight to one.  ``↑``/``↓``/``k``/``j`` scroll, ``←``/``→``/``h``/``l``
    scroll horizontally, and ``/`` searches the current tab.

    The *Bindings* tab is generated from the live key table, so it shows
    defaults and anything ``:bind-key`` added, grouped by UI mode.  Each row
    is the key, its context guard, the command it runs, and what that does —
    from the binding's ``--desc`` when it has one, otherwise the command's own
    one-line help.  A row marked ``[user]`` came from a ``:bind-key``
    directive rather than a default.  Where two rows share a key, the one
    whose guard matches the current selection is the one that fires.

Folding
-------

``:fold <action>``
    Fold or unfold sections.  *action* accepts either vim z-notation or
    plain word aliases:

    +------------------------+---------+------------------------------------+
    | Word alias             | z-key   | Effect                             |
    +========================+=========+====================================+
    | ``toggle``             | ``za``  | Toggle fold under cursor           |
    +------------------------+---------+------------------------------------+
    | ``toggle-recursive``   | ``zA``  | Toggle fold recursively            |
    +------------------------+---------+------------------------------------+
    | ``open``               | ``zo``  | Open (unfold) section              |
    +------------------------+---------+------------------------------------+
    | ``open-recursive``     | ``zO``  | Open recursively                   |
    +------------------------+---------+------------------------------------+
    | ``close``              | ``zc``  | Close (fold) section               |
    +------------------------+---------+------------------------------------+
    | ``close-recursive``    | ``zC``  | Close recursively                  |
    +------------------------+---------+------------------------------------+
    | ``open-all``           | ``zR``  | Open all sections                  |
    +------------------------+---------+------------------------------------+
    | ``close-all``          | ``zM``  | Close all sections                 |
    +------------------------+---------+------------------------------------+
    | ``open-level``         | ``zr``  | Open one level                     |
    +------------------------+---------+------------------------------------+
    | ``close-level``        | ``zm``  | Close one level                    |
    +------------------------+---------+------------------------------------+
    | ``close-other [pat]``  | ``zx``  | Close all except match             |
    +------------------------+---------+------------------------------------+
    | ``close-healthy``      | ``z[``  | Close sections with nothing to see |
    +------------------------+---------+------------------------------------+
    | ``close-unhealthy``    | ``z]``  | Close sections with a host down    |
    +------------------------+---------+------------------------------------+

    ``close-other`` folds every section, then recursively unfolds sections
    whose title matches the regex *pat*.  Without *pat*, unfolds the section
    at the cursor.  Plain text works as a substring match.

    ``close-healthy`` and ``close-unhealthy`` are the two halves of one
    question, asked of each section's **direct** hosts: is there anything in
    here worth looking at?  A host marked ``:no-alarm`` is expected to be
    silent, so being down does not make its section unhealthy — but a host
    whose ping *process* failed does.  Hosts still connecting, and paused
    hosts, decide nothing; a section with no hosts of its own is left alone.
    This is the same judgement ``:set autofold`` makes on its own.

    ``--if-hosts`` makes the action apply only to a section that owns hosts,
    leaving a header whose children are all sub-sections untouched.  Folding
    such a header hides nothing on its own, so this keeps ``Space`` — which is
    recursive — from collapsing a whole group from a pure container.  The
    ``z``-actions do not take the flag and stay unconditional, which is what
    makes ``zA`` the deliberate way to fold a group.

    Examples::

        :fold toggle
        :fold close-all
        :fold zA
        :fold toggle-recursive --if-hosts
        :fold close-other sensor-hub-3

``:fold-all`` / ``:unfold-all``
    Fold / unfold all sections at once (shorthand for ``:fold close-all``
    and ``:fold open-all``).

``:set autofold [cycle|on|off]`` (also ``:autofold``)
    Fold sections that are healthy and unfold them the moment something in
    them goes down (same as ``A``).  Off by default.  Written for a console
    whose window is shorter than the unfolded list: healthy groups collapse
    to one line each, and the one with a problem is the one that is open.

    A section is judged by its **direct** hosts only, so a subsection is
    decided on its own.  Hosts still connecting (no result yet) are not
    counted either way, and paused hosts are ignored.  A section marked
    ``##!`` (or ``:title!``) is exempt and never moves on its own.

    A host marked ``:no-alarm`` — one where a lost reply is *expected* — does
    not count as down here, so a group holding a normally-off power switch
    folds like any other healthy one.  A host whose ping process failed
    (``?`` in the strip) is never exempt: that is a fault, not expected
    silence.

    While a section is held open this way its header says
    ``(autofold lock)``, since folding it by hand would only last until the
    next tick.

``:set autofold-delay <seconds>``
    How long a section must stay healthy before ``autofold`` closes it again.
    Default: ``30``.  Unfolding on a failure is immediate — the delay only
    slows the *re*-fold, so a host flapping once a minute does not make the
    list jump.

Search and Filter
-----------------

``:search``
    Open the search prompt (same as ``/``).  When a host is selected,
    searches host display names; otherwise searches the event log.
    Matching uses case-insensitive regex (plain text works as substring).
    Press ``Enter`` to confirm and jump to the first match, ``Esc`` to
    cancel.  Press **Tab** to switch to the filter prompt.

``:search-next [prev]``
    Jump to the next search match (same as ``n``).  With ``prev``,
    jump to the previous match (same as ``N``).

``:filter [pattern|--clear]``
    Set or clear the host filter (same as ``f`` / ``F``).

    With a *pattern*, show only hosts whose display name, resolved IP, or
    resolved hostname matches the regex (substring search).  Invalid regex
    is treated as a literal string.  With no arguments, open the
    interactive filter prompt.  With ``--clear``, clear the active filter.

    When a filter is active:

    * A full-width reverse-video banner is shown below the column header,
      displaying the pattern and the number of visible hosts.
    * Sections with at least one matching child are kept; empty sections
      are hidden.  Folded sections that contain a match are automatically
      expanded.
    * Navigation (``↑``/``↓``, ``j``/``k``, ``G``/``gg``) operates only
      over the visible (matching) hosts.
    * Pressing **Esc** from the normal view clears the filter first; a
      second press clears the host selection.
    * The filter is transient and is **not** saved to the config file.


HOSTS FILE
==========

A hosts file lists one entry per line.  Lines are processed in order.

Format
------

``# comment``
    Comment line — ignored entirely.

(empty line)
    Ignored.

``entry1; entry2; …``
    Semicolons may be used as statement separators within a single physical
    line, equivalent to placing each entry on its own line.  For example::

        :title Gateways; 10.0.0.1; 10.0.0.2

    is identical to writing three separate lines.  The separator is applied
    *before* inline-comment stripping, so a ``## label`` only covers the
    segment it appears in.

``## Title`` or ``:title Title``
    Insert a level-1 section-header row in the display (display only;
    not pinged).

``### Title`` or ``:title2 Title``
    Insert a level-2 section-header row, indented two spaces relative
    to a level-1 section.  ``####`` / ``:title3`` etc. follow the same
    pattern.  Hosts listed under a section are indented two spaces per
    section level they belong to.

``hostname ## inline-label``
    A hostname followed by a ``##`` inline section marker.  The marker
    and everything after it are stripped from the target name and treated
    as if ``## inline-label`` appeared before the host line.  This is
    equivalent to placing a ``## Title`` directive immediately before
    the host.  ``###``, ``####``, … set the section level.

``ip-address ## label``
    An IP address followed by a ``##`` inline comment.  The label is
    registered as a static name for the IP via ``:resolv`` so that
    DNS modes ``hostname`` and ``ip`` display the label.  Example::

        10.0.0.1 ## router

``hostname-or-ip``
    A host or IP address to monitor.  Brace expansion is applied.

``?hostname-or-ip``
    An **optional** host.  Added to the monitor list only when a
    ``:resolv`` mapping for the expanded name has been registered
    earlier in the same file (or config).  If no mapping exists the
    line is silently skipped.  Useful inside ``:for`` loops where some
    iterations do not have a particular device:

    .. code-block:: none

        :resolv 10.0.{1,2,4}.10  hub$1-cam
        # hub3 does not have a camera
        :for hub-{1..4}
            ### $0
            hub$1-router
            ?hub$1-cam
        :end

``:for pattern``
    Open a loop.  Every body line between ``:for`` and ``:end`` is
    repeated once for each expansion of *pattern*.  Back-reference
    placeholders (``$N`` / ``${N}`` for numeric, ``$name`` / ``${name}``
    for named) in body lines are substituted with the value produced by
    brace group *N* of the expanded pattern.  ``$0`` / ``${0}`` is the
    entire expanded string.  Body lines without any back-reference are
    included only once.  ``:with`` may appear inside a ``:for`` body.

``:end``
    Close the current ``:with``, ``:for``, or ``:if`` block.  If the file ends
    without a ``:end`` (e.g. the ``:for`` block is the last thing in the file),
    an implicit ``:end`` is applied at EOF so the loop still produces its entries.
    This also applies when a file is loaded interactively via ``:source``.

``:let name [value]``
    Define (or redefine) a variable named *name* with the given *value*.
    When *value* is omitted the variable is set to the empty string.

    Variables can be referenced anywhere in subsequent non-``:let`` lines
    using bare syntax (``$name``) or brace-delimited syntax (``${name}``).
    Both forms behave identically.  A name is resolved in three steps: the
    ``:let`` value if one is defined, then the **environment** variable of
    the same name, and finally the **empty string**.  The brace form is
    useful to delimit the variable name from adjacent characters::

        :let net 10.0.1
        ${net}.100      # → 10.0.1.100
        $net.100        # same result
        $HOME/logs      # environment, when no :let defines HOME

    Because the environment is only a fallback, a ``:let`` of the same name
    always wins — a hosts file can therefore pin a value that would
    otherwise vary between machines.

    **Brace expansion on the name** — *name* may itself use brace
    expansion to define multiple indexed variables at once::

        :let fold{1..3,5} -

    This stores ``fold1``, ``fold2``, ``fold3``, and ``fold5`` each set to
    ``"-"``.  Inside the value, ``$1`` refers to the corresponding brace
    group, so::

        :let hub{1..4} 10.0.$1.0/24

    stores ``hub1=10.0.1.0/24``, ``hub2=10.0.2.0/24``, and so on.

    **Two-level ``${name_$N}`` expansion** — inside ``${...}`` the inner
    ``$N`` digits are expanded using the current loop back-references
    *first*, then the resulting string is looked up as a variable name.
    Undefined variables expand to the empty string, so only the iterations
    that need a special value require a ``:let``::

        :let fold4 -            # only hub-4 starts folded

        :for sensor-hub-{1..5}
            :title${fold$1} $0
            sensor-hub-$1-router
        :end

    For iteration ``$1=4`` the directive becomes ``:title-`` (folded by
    default); for all other iterations ``${fold$N}`` is undefined and
    expands to ``""`` giving ``:title`` (unfolded).

    **Loop-local scope** — a ``:let`` inside a ``:for`` body creates a
    loop-local variable.  It is visible only within that iteration and
    does not modify the outer variable store.

**Predefined variables**

Two variables are set automatically while a hosts *file* is being parsed:

``$SCRIPT_DIR``
    Absolute directory holding the file, without a trailing slash.

``$SCRIPT_FILE``
    Base name of the file.

They let a self-executing hosts file keep its log beside itself, so the
script and its log travel together and no ``-l`` is needed at the call
site::

    #!/usr/bin/env -S ping-bulk -f
    :log $SCRIPT_DIR/$SCRIPT_FILE.log

The path is built with ``abspath``, not ``realpath``: a script reached
through a symlink writes beside the name that was typed, not beside the
link target.  Both are ordinary variables, so a later ``:let`` of the same
name overrides them, and a file pulled in with ``:source`` gets its own
values — each file is expanded in its own parse pass.

Hosts read from the command line have no file, so neither variable is
defined there.  An undefined variable inside a ``:log``, ``:save``, or
``:source`` path is reported as a warning, because it would silently
truncate the path (``:log $TYPO/pb.log`` becomes ``:log /pb.log``).
Elsewhere an empty expansion stays silent — the ``${fold$N}`` pattern
above depends on it.

``:if VALUE in val1,val2,...``
    Open a conditional block.  The lines between ``:if`` and ``:end`` are
    included only when the condition is true.  *VALUE* is a plain string
    or a ``$variable`` / ``${variable}`` reference; it is expanded before
    the test is evaluated.  The comma-separated token list on the right
    side may also contain ``$variable`` references (expanded the same
    way), but no brace expansion is applied and the list must not
    contain spaces.

    Two condition operators are supported:

    * ``VALUE in val1,val2,...`` — true when *VALUE* matches any token.
    * ``VALUE not in val1,val2,...`` — true when *VALUE* matches **none**
      of the tokens.

    An ``:if`` block may be followed by zero or more ``:elif`` clauses and
    an optional ``:else`` clause, and must be closed with ``:end``::

        :if VALUE in val1,val2
            ...lines included when condition is true...
        :elif VALUE in other1,other2
            ...included if the first condition was false and this one is true...
        :else
            ...included if all preceding conditions were false...
        :end

    **Inline form** — when the body is a single line, the ``->`` shorthand
    avoids the block/``:end`` boilerplate::

        :if COND -> BODY

    This is exactly equivalent to the three-line block form.  No ``:end``
    is required or allowed.  ``:else``/``:elif`` are not available in the
    inline form; use the block form when they are needed.

    Conditional blocks work **at the top level** (using ``:let`` variables)
    as well as **inside** ``:for`` loop bodies (using loop back-references
    such as ``$1`` or named variables).  Blocks may be nested to arbitrary
    depth.

    **Top-level example** — select hosts based on a ``:let`` variable::

        :let env production

        :if $env in staging,production -> 10.0.0.1 ## monitoring-server

        :if $env in production
            10.0.0.2            ## prod-db
        :end

    **Inside a** ``:for`` **loop** — conditionally include per-iteration
    hosts based on the brace-group back-reference::

        :for hub in sensor-hub-{1..4}
            10.123.$1.1         ## sh$1-router
            :if $1 in 1,2 -> 10.123.$1.16 ## sh$1-activesonar
        :end

    Here ``$1`` is the numeric capture from the brace group (``1``,
    ``2``, ``3``, ``4``), so ``sh1-activesonar`` and ``sh2-activesonar``
    are added but ``sh3-activesonar`` and ``sh4-activesonar`` are not.

``:elif VALUE in val1,val2,...``
    Add a follow-on condition to the preceding ``:if`` (or ``:elif``).
    The same operators (``in`` / ``not in``) apply.  Only valid between
    ``:if`` and ``:end``.

``:else``
    Optional fallback clause.  Lines that follow are included when all
    preceding ``:if`` / ``:elif`` conditions were false.  Only valid
    between ``:if`` and ``:end``.

``:cmd [args]``
    Any command listed under **COMMANDS** above; applied immediately
    when the file is loaded.  This includes ``:bind-key``, so
    administrators can pre-configure key bindings in a hosts file.

``:prog-options <prog> <glob> <opts>``
    Add or replace an option rule for *prog* (e.g. ``ssh``).  When
    ``:mux <prog>`` is invoked from a key binding, the options matching
    the current host are automatically prepended to *prog*'s argument
    list.  Rules use ``fnmatch`` glob matching (case-sensitive) against
    both the literal hostname and the resolved hostname.

    A rule naming **one host exactly beats any glob**, whatever order they
    are written in::

        tent-router  -l root      # this host
        *-router     -l admin     # every other router

    Among rules of the same kind the **last match wins**, so an exact rule
    can be overridden by a later exact rule and a glob by a later glob.  A
    specific rule therefore keeps working wherever it sits in the file, and
    a glob appended after it does not take it over.

    For a host monitored through a relay (``:remote-ping`` or ``:with
    remote-ping``) the patterns are matched against the **target** — its
    address and its ``:resolv`` alias — not against the composite
    ``relay→target`` display name.  So ``*-router -l admin`` applies to
    ``tent-router`` whether it is pinged directly or through a relay.  A
    rule naming the relay applies only when the relay itself is monitored
    as a host, not to the hosts reached through it; the injected options
    describe the connection endpoint, and the relay is only a ``-J`` hop.

    The special value ``--disable`` suppresses the launch entirely for
    matching hosts::

        :prog-options ssh *.internal.example.com -o ProxyJump=bastion
        :prog-options ssh *-router                -l admin
        :prog-options ssh *-comm-mod              -l root

        # Disable SSH connect for public monitoring targets
        :prog-options ssh restricted.example.com  --disable
        :prog-options ssh 1.1.1.1                 --disable

    When there are many rules for one program, the block form avoids
    repeating the program name on every line::

        :with prog-options ssh
          *.internal.example.com  -o ProxyJump=bastion
          *-router                -l admin
          *-comm-mod              -l root
          restricted.example.com  --disable
        :end

    Each inner line is ``<glob> [opts|--disable]`` — identical to the
    last two arguments of the inline form.  The inline form continues
    to work; the block form is purely syntactic sugar.

    ``:prog-options ssh <glob> --askpass <program>`` lets a ``:probe-source``
    connection answer a password prompt.  ``BatchMode`` is dropped for
    matching hosts (one attempt only) and ssh is pointed at *program* with
    ``SSH_ASKPASS_REQUIRE=force``.  The program must be a **single
    executable** — ssh runs it without a shell, so a command with arguments
    does not work; use a wrapper.  ping-bulk stores no credentials.  It cannot
    combine with ``--disable``.  Only probe sources use it: ping, clock and
    relay-OS connections stay ``BatchMode=yes``.  In kiosk mode it is declared
    in the file only, with the ``:probe-source`` command check.

    Additional forms:

    ``:prog-options <prog> <glob>``
        Remove the rule for that exact pattern.

    ``:prog-options <prog>``
        List all rules registered for *prog*.

    ``:prog-options``
        List all rules for all programs.

``c`` hotkey (SSH connect)
--------------------------

When a host is highlighted (``↑``/``↓`` to navigate), pressing ``c``
pre-fills the command line for editing and executes after **Enter**.

The default ``c`` binding behaves as follows:

- For ``SshPingMonitor`` hosts (those that have an SSH destination
  ``%d``, e.g. hosts added via ``:remote-ping`` or ``:with remote-ping``)::

      :mux ssh %{J?-J %{J:,} }%r

  ping-bulk reaches these hosts by running ``ping`` on the relay, so a
  shell on the host itself means jumping through that relay: ``%J`` is the
  jump hosts from the ``:remote-ping`` directive followed by the relay, and
  ``%r`` the monitored host.  For ``:with remote-ping ses-wg-video`` over
  ``10.111.1.1`` this runs::

      ssh -J ses-wg-video 10.111.1.1

  A relay that is also one of its own monitored hosts is the exception:
  there the relay would be both the last hop and the destination, which
  ssh refuses with *jumphost loop via <host>*.  ``%J`` stops before that
  host instead and ``%r`` becomes the relay's own spelling of it — the
  login ping-bulk already uses to reach it.  A ``proxmox`` monitored
  through ``:with remote-ping -J ses-wg-video admin@proxmox`` therefore
  connects with::

      ssh -J ses-wg-video admin@proxmox

  and with no jump host in front of it, with ``ssh admin@proxmox``: ``%J``
  is then empty, so the ``-J`` inside the conditional is not written at
  all.  An alias, a name and the address behind them count as one host
  here, so it does not matter which spelling the directive and the host
  line each used.

- For plain ICMP/TCP hosts::

      :mux ssh %r

  ``%r`` resolves to the static ``:resolv`` IP if one is registered,
  otherwise to the display hostname.

A pane opened by ``:mux`` — including the one ``c`` opens — prints the
command it is about to run as its first line, prefixed with ``$``::

    $ ssh -J ses-wg-video 10.111.1.1

That is the command after ``:prog-options`` injection and relay wrapping, so
it is the whole story of what the key did, and it can be copied out of the
pane to run a variant of it by hand.

The pane also carries ping-bulk's own ``SSH_AUTH_SOCK``, so a connection
opened with ``c`` reaches the same ssh agent the monitoring connections use
and ``ForwardAgent`` has something to forward.  The multiplexer starts the
pane from the **server's** environment rather than ping-bulk's, so a tmux or
screen session older than the running agent otherwise hands every pane it
opens a socket path that no longer exists — invisibly, since an interactive
shell started in that pane may repair the variable for itself while the
``ssh`` that ``c`` runs does not.  The value is passed on only when it names
a socket that is really there: where ping-bulk holds the stale path instead,
the pane's own value is the better of the two and is left alone.  In kiosk
mode nothing is passed, since the agent belongs to the operator rather than
to whoever is at the console.

Users can override the ``c`` binding in their config or hosts file::

    :bind-key c :mux ssh -l admin %r

Any ``:prog-options ssh`` rules that match the host are automatically
injected by ``:mux``, so `:prog-options` is the recommended way to
supply per-host SSH flags rather than duplicating them in every
``:bind-key`` definition.


Commands that run where the host is reachable
---------------------------------------------

A host behind a relay is reachable *only* from that relay — that is why its
``ping`` runs there.  A diagnostic tool aimed at such a host therefore has no
route to it from here at all: ``mtr 10.123.1.8`` on the local machine does not
reach a host that lives behind the relay, it fails or traces something else
entirely.

So when a ``:mux`` command comes from a key binding and is aimed at a relayed
host, ping-bulk runs it on that host's relay::

    :bind-key --if-cmd mtr t :mux mtr %r

    # selected host is plain      → mtr <host>
    # selected host is relayed    → ssh -t <relay> mtr <target>
    # relayed, with -J bastion    → ssh -t -J bastion <relay> mtr <target>

One binding covers both cases, and it works for any program — ``traceroute``,
``tracepath``, ``iperf3``, ``curl``, ``nmap``.  There is no list of known tools.

Whether a command is aimed at the host is decided by the variables the binding
uses:

+-------------------------+-----------------------------------------------+
| Binding uses            | Behaviour                                     |
+=========================+===============================================+
| ``%h`` / ``%i`` / ``%r``| Names the host, so it runs on the relay       |
+-------------------------+-----------------------------------------------+
| ``%d``                  | Already relay-aware (as ``c`` is, jumping     |
|                         | through it) — left exactly as written         |
+-------------------------+-----------------------------------------------+
| neither                 | Nothing to do with the host (``:mux man       |
|                         | ping-bulk``) — stays local                    |
+-------------------------+-----------------------------------------------+

``-t`` is always added, because these are interactive terminal tools and their
display needs a tty on the far side.  The ``-J`` chain stops *before* the relay:
the wrapper logs in **to** it, unlike ``c``, which jumps **through** it.

``:prog-options`` are resolved per endpoint.  The wrapped program keeps being
matched against the target it acts on, while the ``ssh`` rules applied to the
wrapper are matched against the **relay**, because that login lands there::

    :prog-options ssh ses-wg-video  -l admin      # the relay login
    :prog-options ssh *-jetson      -l jetson     # the target, used by 'c'
    :prog-options mtr *             -4

    # t on a relayed jetson → ssh -l admin -t ses-wg-video mtr -4 <target>
    # c on the same host    → ssh -l jetson -J ses-wg-video <target>

If ``:prog-options ssh`` disables the relay itself there is no way in, so the
command is refused with a message rather than run in a misleading form.

Two limits worth knowing.  ``--if-cmd`` tests the **local** machine, so a tool
present here but missing on the relay still binds the key and the pane reports
``command not found`` from the far side; there is no remote equivalent.  And a
tool needing extra privileges (``mtr`` wants ``CAP_NET_RAW``) may fail over SSH
where a local run would have worked.

If ping-bulk is **not** running inside a terminal multiplexer (tmux or
screen), ``c`` offers to relaunch it inside tmux.

The ``[c connect]`` hint is shown in the ping history column header when
a host is highlighted and connect is not disabled.  The host details
overlay (``Enter``) also shows the effective connect command and allows
pressing ``c`` directly.

``:mux [--split-v|--split-h|--split-window] [command…]``
    Run *command* in a new tmux or screen pane/window.  Also available
    as ``:tmux`` and ``:screen``; the command name serves as a preference
    hint for which backend to use.

    When called **without a command**:

    - If already inside a tmux or screen session, opens a new split/window
      running the current ping-bulk invocation (same arguments).  If a host
      is highlighted, ``--select <host>`` is appended so the new instance
      starts with that host pre-selected.
    - If **not** inside any multiplexer, offers to relaunch the current
      process inside tmux (same as the automatic relaunch prompt).

    Split options override the ``:set mux-split`` default for that call:

    ``--split-v`` (or ``-v``)
        New pane below (vertical split).  This is the default.
    ``--split-h`` (or ``-h``)
        New pane to the right (horizontal split).
    ``--split-window`` (or ``-w``)
        New window.

    In **kiosk mode** only ``ssh`` and ``login`` are permitted as the
    command; all others are blocked.

``:set mux-split v|h|window``
    Set the default split direction used by ``:mux`` and the ``c``
    hotkey.  Saved by ``:save-config``.

``:edit``
    Open the loaded hosts file in an external editor.  After the editor
    exits, if the file was modified a three-option prompt appears:

    * ``[1] re-exec`` — replace the current process with a fresh
      ping-bulk invocation (``os.execvp``), picking up both the updated
      hosts script and any newer version of the ping-bulk binary itself.
      Ping history is not preserved.
    * ``[2] reload`` — in-process reload.  The file is re-read and **every
      host whose definition did not change keeps running**: the same monitor
      stays in place, with its ping or SSH connection, its history, its
      pause and its ``:no-alarm`` mark untouched.  Only what the edit
      actually changed is restarted, and a host that is no longer listed is
      stopped.  A host whose definition changed but whose name did not — an
      edited SSH line, say — is a new connection to the same host, and
      inherits the history measured through the old one.  The event log says
      how many were kept and how many restarted.
    * ``[3] / Esc / any other key`` — ignore; continue with the current session.

    What counts as a change is everything that shapes the probe, plus the
    displayed name: the target, a ``:resolv`` override, a TCP port, a ``##``
    label, the SSH jump chain and relay login, and the relay's declared OS.
    Re-pointing ``:with remote-ping`` at a different proxy therefore rebuilds
    the hosts behind it — which is the point, since the new relay may run a
    different operating system — while the hosts that do not go through it
    are left alone.  Reordering hosts, renaming a section or moving a host
    between sections restarts nothing.

    A reload also **resets the rules the file declares** — ``:no-alarm``
    patterns and ``:relay-os`` rules — before re-reading it, so deleting a
    line takes effect.  A ``:no-alarm`` mark set at runtime with ``o`` is a
    live decision rather than something the file said, and is kept.

    If the file was not modified (or is read-only), no prompt is shown.

    Editor resolution order: ``$VISUAL`` → ``$EDITOR`` → ``editor``
    (Debian alternatives) → ``vim`` → ``vi``.

    In **kiosk mode** the editor is restricted to ``rnano`` or ``rvim``
    (``vim -Z``), which disables ``:!``, ``:shell``, and external filters
    to prevent shell escapes.  The same three-option prompt appears after
    editing.

Web interface
-------------

``:web [start|stop|status]``
    Serve the host list over HTTP, on a thread inside this process reading the
    same live state the terminal draws from.  With no argument, report.

    Each host row carries **pause/resume** and **quiet/alarm** buttons, and
    what they do is governed by ``:set web-commands``.  With ``:set
    web-terminal on`` it carries a **terminal** button as well.

    Starting it puts a URL with a one-time token in it on the **status bar**::

        web sign-in: http://127.0.0.1:8765/?t=hT2s…

    Open that and the token is exchanged for a session cookie and dropped
    from the address bar, so it stops living in history and in any
    ``Referer``.  The token is fresh on every start and is never written
    down; for a listener that has to outlive one run, set a password.

    The status bar rather than the event log, because the event log is not
    private: ``/api/state`` serves the same events, and ``:set web-anonymous``
    lets an unauthenticated client read them.  The line that *is* logged names
    the address without the token, and says ``:web status`` — which re-mints a
    spent token, so the link is always one command away.  On a terminal too
    narrow for the whole URL the token is shown on its own rather than cut.

    **A wildcard bind is announced as a real address.**  ``0.0.0.0`` is where
    to listen, not somewhere to browse, and the point of putting the link on
    the status bar is that it can be read off and typed on another machine.
    So for ``0.0.0.0`` or ``::`` the link names the first ``:set web-hosts``
    entry that is an address this machine actually holds — which is also, by
    construction, a name the ``Host`` pin accepts, so the link cannot lead to
    a 421.  A shared hosts file may name both ends of a fleet, and the
    non-local entries are skipped.  With no ``web-hosts`` there is nothing
    safe to invent: the wildcard is printed as before, and a line says which
    setting would fix it.

    The page leads with what is down, then shows the host rows with their
    sections, stats columns and history strips, then the event log.  It polls
    once every two seconds and collapses to a single column on a phone.

    Click a row for the same figures the ``Enter`` overlay shows in the
    terminal — command, connect line, uptime, packet and latency statistics,
    remote clock, probe sparklines and that host's recent events.  They open
    directly beneath the row you clicked, so the answer is where the question
    was.  Both views are rendered from one snapshot, so they cannot report a
    host differently.

    Reading without signing in shows the list and the strips, but not a
    host's command or connect line, and nothing can be changed — the
    ``sign in`` button in the header is how you get the rest.  A host's
    recent events are shown either way; without a session they are the ones
    the page's own event list carries, so the log level applies to them.

    Click a host again to close its details.  Click a section header to fold
    or unfold it, as ``Space`` does in the terminal.  A folded section
    summarises the hosts it hides — the counts, and a strip whose worst
    reading per slot stands in for all of them.

    Folding happens **in the browser**, like the filter below: it changes
    what you are looking at and moves nobody else's screen, not the
    terminal's and not another viewer's.  So it needs no sign-in, and each
    browser remembers its own.  A section you have never touched starts as
    the hosts file left it.

    The order is the browser's too.  The page is always sent the hosts file's
    own order with the section headers in it, whatever ``:set sort`` the
    terminal is using, and the ``sort`` control beside the filter reorders
    your copy.  Sorting hides the headers while it is on, as in the terminal
    — a section says where a host sits in the configured order, so it means
    nothing once the rows are somewhere else.

    A relay's SSH server limits how many sessions it will hold at once, and
    a fleet behind one relay can exceed it — every host behind it then fails
    with ``Session open refused by peer``.  On a MikroTik the setting is in
    ``/ip service`` and **not** in ``/ip ssh``, where there is nothing about
    concurrency; it defaults to 20::

        /ip service set ssh max-sessions=64

    On an OpenSSH relay the equivalent is ``MaxSessions``.  Sharing one
    connection does not help: the limit counts sessions, not connections.
    ping-bulk says all this the first time a relay refuses one.

    If ping-bulk is restarted while the page is open, the page reloads
    itself within a poll.  An open tab keeps the stylesheet and script it
    first loaded, so without this it would go on drawing live readings with
    an old page and give no sign of it.

    The box on the ``Hosts`` heading filters the list **in the browser**.
    ``/`` focuses it and ``Esc`` clears it, as in the terminal — but unlike
    ``:filter`` it moves nobody else's screen, which matters when two people
    are looking at once.

    The list is sized to what it holds: the name column is as wide as the
    longest name on show, and the history strip takes the rest of the window,
    following it as the window or the font changes.

    The buttons beside the summary work the same way.  ``light``/``dark``
    switches the palette, the two panel buttons hide the *down* list and the
    event log, the ``sort`` menu reorders the list, and the row of column
    names below hides columns you do not need.

    Every order is the one ``:sort`` gives in the terminal, down to the
    details: ``status`` leads with the hosts that are **up**, ``latency`` puts
    a host that has not answered at the end rather than treating no reading as
    nought, and ``name`` sorts by code point, so ``Echo`` comes before
    ``alpha``.  Sorting also **hides the section headers**, again as ``:sort``
    does — a section says where a host sits in the configured order, so once
    the rows are in another order it describes an arrangement no longer on
    screen.

    A column can be hidden but not added: the payload carries the columns
    ``:set stats`` asked for, and showing another would mean asking the server
    for a different snapshot.

    All of it is this browser's, kept in ``localStorage``, and
    none of it posts a command — so one viewer tidying their page leaves the
    terminal and every other viewer exactly as they were.  Without a stored
    choice the palette follows the system's, and a browser that refuses
    storage — a private window, or one with site data blocked — simply starts
    from the defaults each time rather than failing.

    Columns follow ``:set stats``, including ``:probe`` columns, and the
    strip follows ``:set ping-view``, including a probe series.  Every cell is
    coloured by the terminal's own verdict rather than by anything the page
    infers: a probe reading is judged by its ``--warn`` and ``--crit``, which
    only ping-bulk knows.

    While the server is running the status bar carries a ``web:<host>:<port>``
    slot, so a listening socket is not something to discover months later.
    ``:web status`` adds the request count and the address of the last client.

``:set web-listen <host:port>``
    Where to bind.  Default ``127.0.0.1:8765``.  Port ``0`` asks the kernel
    for any free port, which ``:web status`` and the status bar then report.
    IPv6 goes in brackets: ``[::1]:8765``.

    **A trailing** ``+`` **takes the next free port** — ``0.0.0.0:8765+``
    tries 8765 and then up to fifteen ports above it, reporting where it
    landed.  It is opt-in on purpose: the usual reason for ``Address already
    in use`` is a copy of this program that is already running, and quietly
    binding a second listener elsewhere hides that while leaving whatever
    bookmark, firewall rule or ``web-allow`` entry names the configured port
    pointing at nothing.  Without the ``+`` a busy port is still refused, and
    the refusal now names this as the alternative.  Unlike port ``0``, the
    port stays predictable from one start to the next.

    **A non-loopback address needs a password.**  The start-up token dies
    with the process, which is fine for a tunnel and useless for a listener
    other machines keep coming back to, so binding anywhere but loopback is
    refused until ``web-password-file`` is set.  The address is still
    remembered; only starting on it is refused, with a reminder of the
    alternative::

        ssh -L 8765:localhost:8765 <the monitored host>

    Changing the address while the server is running rebinds it, so the
    setting and the socket cannot disagree.

``:set web-anonymous off | read-only``
    Whether a client with **no session** may read.  Default ``off``, which is
    the historical behaviour: ``/api/state`` and ``/api/host/<uid>`` answer
    401 without a cookie, so the only ways in are the one-shot link and the
    password.

    ``read-only`` opens those two endpoints to anyone the allow-list and the
    ``Host`` pin already let through — for a monitor on a LAN or a VPN that
    colleagues and wall displays should be able to watch without a credential.

    It does not touch writes.  Those go through the same gate as before, which
    wants a session before it looks at anything else, so **no value of this
    setting reaches a write**.  The two settings are orthogonal:
    ``web-anonymous`` says who may look, ``web-commands`` says what a
    signed-in browser may change.  The password file therefore changes meaning
    rather than becoming redundant — it stops being the way in and becomes the
    way to become an admin, which is why a routable bind still refuses without
    one.  A listener anyone may read and nobody may ever administer is not
    worth offering.

    In kiosk mode it may be **declared by the hosts file and never typed at
    the console** — the rule ``:web start`` already follows.  That model's
    threat is the person at the keyboard, not the operator who deployed the
    file: publishing the whole estate to anyone who
    can reach the port is exactly the decision the first must not be able to
    make, and exactly the one the deployment may legitimately want.  Switching
    it on there is audited, like the bind itself.

    **What it publishes**, because a setting cannot narrow it afterwards:
    every host name, address and ``:resolv`` alias — together an inventory of
    the estate — plus the event tail.  That tail is wider than "errors": at
    the default log level it carries client addresses, verbatim ``ping`` and
    ``ssh`` stderr, and **file paths** — a failed ``:save`` names the path it
    could not write, a hosts-file warning names the file and the line.  ``/api/host/<uid>`` is redacted for
    these callers: ``cmd`` (the whole ssh invocation, with key paths and the
    jump chain), ``connect`` (a command ready to paste into a shell) and its
    unfiltered per-host event list are withheld, because those say how to
    reach the estate rather than what it is doing.  The readings are not.

    A routable bind also wants ``:set web-hosts``, or clients using the
    machine's LAN or VPN name are answered 421, and ``:set web-allow`` to name
    the ranges rather than leaving it open to everything that can route.
    Without ``:set web-tls-cert`` the password and every reading cross the
    network in clear.

``:set web-commands read-only | safe``
    What a browser may change.  Default ``safe``; in kiosk mode it is
    ``read-only`` and cannot be changed.

    ``safe`` is an allowlist of commands that touch nothing but ping-bulk's
    own state: pause, ``:no-alarm``, folding, the display filter, clearing the
    log, and the display settings.  Everything that reaches the operating
    system is absent from it **by construction** — ``:mux`` and ``:term``
    spawn processes, ``:edit`` runs an editor on the console's terminal,
    ``:source``/``:log``/``:save`` touch arbitrary paths, ``:set`` could
    rewrite the SSH options every monitor uses, and ``:web`` could switch off
    the very checks that let the request in.  It is an allowlist rather than a
    blocklist so that a command added to ping-bulk later has to be considered
    before a browser can run it.

    A command from the browser is **addressed by host, never by row number**.
    The list is rebuilt whenever the hosts file is reloaded, and the page is
    showing a picture up to two seconds old, so a request that meant "pause
    row 7" could otherwise arrive after row 7 had become a different host.

    Writes are also never applied by the server thread.  They are queued and
    run by the main loop at the start of its next tick, through the same
    ``:command`` path the keyboard uses — which is where validation happens
    and where the audit record is written.  Every one of them goes to syslog
    with the client's address, whether or not kiosk mode is on, and is shown
    in the event log.

    Each write must carry an ``X-PB-Token`` header whose value the page gets
    from ``/api/state``.  A page on another site can make your browser send a
    request here, but it cannot add a header of our choosing without a
    preflight, and this server answers no preflight at all.

    ``full`` is accepted for compatibility and sets ``safe``, so a
    configuration file that names it still loads.

    A command from the browser behaves exactly like one typed at the ``:``
    line, including that ``%h``/``%r`` are **not** expanded — those belong to
    key bindings.

``:set web-terminal off | on``
    Whether a signed-in browser gets a **terminal** button on each host row.
    Default ``off``.  The button opens what the ``c`` key runs for that host
    — ``ssh`` to it, through its relay when it has one, with its
    ``:prog-options`` — in an X terminal window **on this machine's
    display**, not in the browser.  ``:set terminal`` chooses the program, as
    it does for ``:term``; unlike ``:term``, it is always a window, because
    inside tmux a split pane would be in a session nobody at the browser can
    see.

    **The window opens on this machine's display and runs with this
    machine's ssh agent**, whoever clicked.  A browser that reaches the page
    through ``ssh -L`` cannot be told apart from one sitting here, so its
    click opens the window on the console here, not on the machine it is at.

    Nothing from the request reaches the command but the host it names.  The
    request is refused, and the browser is told why, when the setting is off,
    when ``web-commands`` is ``read-only``, in kiosk mode, when a reverse
    proxy has added ``Forwarded``, ``X-Forwarded-For`` or ``Via`` (one that
    adds none, such as nginx with a plain ``proxy_pass``, is not detected and
    looks like a browser here), when the listener is not on loopback, when neither ``DISPLAY``
    nor ``WAYLAND_DISPLAY`` is set, when no terminal emulator is found, when
    ``c`` has nothing to run for that host (unbound, pre-fill only, or
    disabled by ``:prog-options``), when a value ``c`` would pass splits into
    more than one word or a word starting with ``-`` (ssh would read it as a
    remote command or an option), or when the terminal exits at
    once with an error.  The button is drawn only where the request could
    succeed.  One signed-in browser may open at most six a minute, and all of
    them together twelve, since signing in again starts a new session;
    refusals do not count.  Each window is audited and logged by host and terminal,
    never by the command, since the event tail can be public.

    It needs a session, like every write; ``web-anonymous`` does not reach it.
    In kiosk mode it is refused outright, from the hosts file too — that mode
    refuses the X terminal at the ``:`` line as well.

``:set web-allow <cidr>[,<cidr>…] | any``
    Client addresses permitted to connect.  Checked against the peer address
    before routing, so an address outside the list learns nothing about which
    paths exist.  Default ``any``, which means "whatever the bind address
    already allows" — with a loopback bind that is this machine.

``:set web-password-file <path> | none``
    A file holding either a plain password or an already-derived
    ``pbkdf2_sha256$…`` verifier — the second form lets a deployment keep the
    plaintext out of the image entirely.  It must not be group- or
    world-readable; ping-bulk refuses to start the listener otherwise,
    because the whole point is that the local user cannot read it.

    The file is checked when it is read, at ``:web start``.  Setting a path
    that cannot be read right now says so and keeps the path, so a mode
    relaxed by an installer or a restore costs a ``chmod`` rather than the
    setting itself — including on a loopback bind, where the listener refuses
    to start rather than quietly falling back to the sign-in link.

    The password is never stored in the config and never echoed.  Only the
    *path* is saved, so what it contains stays where you put it, under
    permissions you chose.  That matters under the kiosk unit, where the
    config directory is readable by the console user — who is exactly who
    kiosk mode is guarding against.

    Failed logins are counted per client and refused outright after five in a
    minute.  Refused, not delayed: a request handler that slept would be
    holding one of a bounded number of threads, which would hand an attacker
    the denial of service the limit is meant to prevent.

``:set web-hosts <name>[,<name>…] | none``
    Extra ``Host:`` names to answer to.  Only needed for a non-loopback bind —
    ``localhost``, the bind address and this machine's own name are already
    accepted.  They are declared rather than inferred, because accepting any
    ``Host`` is the same as not checking it.

``:set web-tls-cert <file> | none``, ``:set web-tls-key <file> | none``
    Serve HTTPS instead.  The key may live in the certificate file; the
    second setting is only needed when it does not.  Both take effect at the
    next ``:web start``.

    Binding a non-loopback address without this logs a warning every time,
    because the password and every reading then cross the network in clear.
    For anything beyond a small trusted network the better answer is still to
    bind loopback and let nginx or caddy terminate TLS in front.

All of these are written by ``:save-config``.  The server itself is not
started by a saved setting: a network socket should open because someone asked
for it, not because a preference file was written.  To have it up from the
start, put ``:web start`` in the hosts file.

Why a browser cannot be tricked into driving it
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Binding to loopback is not a boundary against a browser.  A page the operator
visits can resolve a name of its own choosing to ``127.0.0.1`` and then treat
the reply as same-origin — DNS rebinding — because the request comes *from*
the browser on this machine.  Three things answer that:

* The ``Host:`` header is pinned to the names this server was asked to answer
  to (``localhost``, the bind address, this machine's own name).  Anything
  else gets ``421``.
* Every response carries
  ``Content-Security-Policy: default-src 'none'; script-src 'self'``.  The
  page has no inline script and no event-handler attributes, so a string that
  reached the DOM could not execute even if the client were careless.
* The client writes text with ``textContent`` and never ``innerHTML``, and
  ``<``, ``>`` and ``&`` are escaped in the JSON.  Every string in the payload
  is chosen by somebody else: display names come from the hosts file,
  addresses from reverse DNS — whoever owns the PTR record picks that string —
  and error text from ping's stderr.

In kiosk mode
~~~~~~~~~~~~~

``:web start`` is refused at the console.  Kiosk mode exists because the
person at the keyboard is not trusted, and opening an inbound socket would be
a way around that.  The hosts file may still declare it, exactly as it may
declare ``:probe-source``, and starting it is written to syslog through the
usual audit.  A port below 1024 is refused with the reason: the kiosk unit
sets ``NoNewPrivileges=yes``, so the bind would fail anyway.

Kiosk mode
----------

Passing ``--kiosk`` on the command line enables kiosk mode, which is
intended for unattended deployment on a physical console (e.g. ``/dev/tty1``)
controlled by systemd.

When ``--kiosk`` is active and ping-bulk is **not** already inside a
terminal multiplexer, it automatically executes::

    tmux -f /etc/ping-bulk/kiosk.tmux.conf new -As <session-name> -- <argv>

The session name is derived from the loaded hosts file: ``-`` and ``.``
are replaced with ``_`` (e.g. ``ping-bulk.evo-lan`` → ``ping_bulk_evo_lan``).
When no hosts file is used, the session is named ``ping_bulk``.

The hardened tmux configuration (``kiosk/ping-bulk-kiosk.tmux.conf``
in the repository) removes all tmux key bindings (``unbind-key -a``) and
sets ``default-command login``, so any new window or pane opened by the
user requires login authentication.

Security features in kiosk mode:

- All SSH connections (both monitoring via ``:remote-ping`` and interactive via
  ``c``) prepend ``-F none -o IdentityFile=none -o IdentitiesOnly=yes``
  to ignore ``~/.ssh/`` entirely.
- If ``/etc/ping-bulk/id_ed25519`` exists it is used as the sole
  identity file (``-i /etc/ping-bulk/id_ed25519``).
- The SSH options that run a command or load code — ``ProxyCommand``,
  ``LocalCommand``, ``PermitLocalCommand``, ``KnownHostsCommand``,
  ``PKCS11Provider`` — and the forwarding options are rejected wherever
  ``-o`` is accepted, in every spelling ssh itself takes
  (``Key=value``, ``Key value``, and the run-together ``-oKey=value``).
- ``:mux`` only allows ``ssh`` and ``login`` as commands.
- ``:bind-key --if-sh`` is blocked (arbitrary shell execution).
- ``:log`` and ``:source`` paths are restricted to ``/tmp/``,
  ``~/.local/state/ping-bulk/``, ``/etc/ping-bulk/``, and the directory
  containing the hosts file.  Symlinks are resolved before the check.
  The restriction covers the startup commands in the hosts file as well
  as those typed interactively.
- Every ``:cmd`` dispatch is logged to syslog (``LOG_NOTICE``,
  facility ``DAEMON``) for auditing.
- ``:q`` / ``q`` quit is not disabled, but ``Restart=always`` in the
  systemd unit ensures ping-bulk is restarted immediately.

See ``kiosk/README.md`` in the repository for the full setup guide.


Section headers (``##`` / ``:title``, ``###`` / ``:title2``, …) group
hosts into collapsible blocks.  Sections can be nested up to any depth.

**Display layout**

A level-1 section header is not indented.  Each additional level adds
two spaces of indentation.  Hosts are indented by ``level × 2`` spaces
relative to the left edge.  Example::

    ── [-] LAN                    5↑
      router               0.3 ....
      nas                  0.2 ....
      ── [-] servers           3↑/1↓
        web                0.4 ....
        db                 0.3 ....

**Section status badge**

When a section is expanded the badge shows the aggregate status of all
descendant hosts.  When folded it also shows the section's combined
ping-history bar.

The badge format is ``N↑/N↓/N-`` where each counter is only shown when
non-zero:

``N↑`` (green)
    Hosts with at least one successful reply (``alive = True``).

``N↓`` (red)
    Hosts whose last probe was written off as lost (``alive = False``).
    A probe that ``ping -O`` reported as unanswered is *not* counted here
    until the ``late-grace`` window expires — see **Late replies** below.

``N-`` (yellow)
    Hosts that have not yet received any reply — either because they
    are still starting up, waiting in backoff after an unexpected exit,
    or connecting via SSH.

When **any** host in the section has a fatal process error (e.g. SSH
authentication failure, DNS resolution failure, or an unresolvable
hostname), the ``↓`` and ``-`` counters are displayed in **bold**.
This distinguishes "some monitors are still connecting" (``N-``,
non-bold) from "some monitors hit an unrecoverable error" (``N-``,
bold).  A fatal-error host always shows ``??`` in its own stat column.

**Folding keys**

``[`` / ``]``
    Fold all / unfold all sections.

``z`` + ``M``
    Fold all sections (vim-style).

``z`` + ``R``
    Unfold all sections (vim-style).

``z`` + ``c`` / ``z`` + ``o``
    Fold / unfold the section under the cursor.

``Space``
    Toggle fold state of the section under the cursor and of its
    sub-sections (when a section header is selected).  A section header
    stands for a whole subtree on screen, so unfolding one reveals the
    subtree rather than leaving its children closed.  Use ``Ctrl-Space``
    to toggle just the selected section.

    A header whose children are *all* sub-sections is skipped: it owns no
    hosts, so a single-level fold would hide nothing, and a recursive one
    would collapse a whole group from a header that has nothing of its own
    in it.  A short message names ``zA`` as the way to fold such a group
    on purpose.  This is ``:fold <action> --if-hosts``; the ``z``-actions
    are unconditional.

Shebang support
---------------

A hosts file may include a shebang on its first line so that it can be
run directly like a script::

    #!/usr/bin/env -S ping-bulk -f

Make the file executable and invoke it directly::

    chmod +x myhosts
    ./myhosts

**Why** ``env -S`` **?**
    The Linux kernel only passes a *single* argument string to the
    interpreter named in a ``#!`` line.  Without ``-S``, ``env`` would
    try to find a binary literally named ``ping-bulk -f``, which does
    not exist.  The ``-S`` flag (``--split-string``) tells ``env`` to
    split that single argument on whitespace before executing, so
    ``ping-bulk`` and ``-f`` are passed as two separate tokens.

**Portability**
    ``env -S`` requires **GNU coreutils ≥ 8.30** (Linux, available in
    Debian 10+, Ubuntu 20.04+, Fedora 29+) or **macOS 12 Monterey or
    later** (which ships a compatible ``/usr/bin/env``).

    On older systems that lack ``env -S`` you can use a small wrapper
    script instead::

        #!/bin/sh
        exec ping-bulk -f "$0" "$@"

    Place that block as the first two lines of the hosts file and
    ``chmod +x`` it as usual.  The ``$0`` passes the file's own path to
    ``-f``, and ``$@`` forwards any additional arguments.

**Passing extra flags via the shebang**
    Additional flags supported by ``ping-bulk`` (such as ``-l``) can be
    appended to the shebang line::

        #!/usr/bin/env -S ping-bulk -f -l /var/log/myhosts.log

    Because ``-S`` splits on whitespace, all tokens after ``env -S``
    are passed verbatim to ``ping-bulk``.

**What** ``ps`` **shows**
    ping-bulk names itself, so nothing in the process table says
    ``python3``::

        $ ps -o comm= -p $(pgrep -x ping-bulk)
        ping-bulk
        $ ps -o args= -p $(pgrep -x ping-bulk)
        ping-bulk -f myhosts
        $ ps -T -o tid,comm= -p $(pgrep -x ping-bulk)
         173700 ping-bulk
         173771 ping:10.0.0.1
         173772 ping:23.254.161
         173773 state-loop

    Two different things are set.  The task name — ``ps -o comm``, ``ps -T``,
    ``top``, ``htop``, ``pgrep -x`` — comes from ``prctl(PR_SET_NAME)``, and
    the kernel caps it at 15 bytes, so a relayed host keeps the tail that
    identifies it (``ping:23.254.161``) rather than the shared head.

    The ``COMMAND`` column of ``ps aux`` is the argument vector the kernel
    recorded at ``execve``, and a ``#!`` line puts the interpreter at the
    front of it, so it read ``python3 /path/to/ping-bulk -f myhosts``.
    ping-bulk rewrites it in place: the region is its own memory and the
    kernel publishes the bounds as ``arg_start``/``arg_end`` in
    ``/proc/self/stat``.  Only the display changes — ``sys.argv`` is
    untouched, and so is which file is running.

    Both are best-effort and silent: on a system without ``prctl`` or without
    ``/proc``, ``ps`` keeps saying ``python3`` and nothing else differs.

    ``pgrep -f`` still matches the full arguments, so a script that looks for
    ``pgrep -f myhosts`` keeps working; one that looks for ``python3`` does
    not, which is the point.


BRACE EXPANSION
===============

Brace expansion applies to host/IP arguments and to the IP side of
``:resolv`` commands.

Supported forms:

``{a,b,c}``
    Comma-separated list — expands to each item in turn.

``{n..m}``
    Inclusive integer range — expands to every integer from *n* to *m*.
    A descending range (``{4..1}``) is supported.

``{n-m}``
    Same as ``{n..m}`` (zsh-style dash separator).

Mixed items (``{10,11..13,15}``) are allowed within a single group.
Multiple brace groups in a single string produce the **cartesian
product** of all groups.  Nested braces are expanded inside-out.

Backreferences
--------------

When using brace expansion with ``:for`` loops or ``:resolv`` commands,
you can reference the expanded values using backreference placeholders:

**Numeric backreferences:**

``$N`` or ``${N}``
    Reference the value from brace group *N* (1-based index).
    ``$0`` or ``${0}`` references the entire expanded string.

**Named backreferences:**

``$name`` or ``${name}``
    Reference named capture groups when supported by the expansion
    context. Names must start with a letter or underscore and may
    contain letters, digits, and underscores.

The braced form ``${...}`` is useful when the placeholder is immediately
followed by a digit or letter that would otherwise be interpreted as part
of the reference.

Examples::

    10.0.0.{1,2,5}          → 10.0.0.1  10.0.0.2  10.0.0.5
    10.0.0.{1..4}           → 10.0.0.1 … 10.0.0.4
    10.0.0.{1-4}            → same (zsh-style)
    10.{1..2}.0.{1,5}       → 4 addresses (cartesian product)
    web{1..3}.example.com   → web1.example.com … web3.example.com
    10.0.0.{10,11..12,14}   → .10 .11 .12 .14
    10.0.{1..2}.{10,2{1,2}} → 8 addresses (nested braces)

    # Backreference examples
    :for 10.0.{1..3}.{10..12}
        :resolv $0 rack$1-node$2    # rack1-node10, rack1-node11, etc.
        $0
    :end

    # Named backreference examples
    :for r,n in 10.0.{1..3}.{10..12}
        :resolv $0 rack$r-node$n    # rack1-node10, rack1-node11, etc.
        $0
    :end


HISTORY MODES
=============

``success``
    One character per ping: ``.`` success, ``X`` timeout, ``?``
    process error.

``rtt``
    Numeric RTT (ms) right-justified in a fixed-width cell.  Cell
    width adapts to the largest RTT seen.

``scaled``
    Digit 0–9 mapping 10 ms buckets: 0 = <10 ms, 1 = 10–19 ms, …,
    9 = 90–99 ms, ``>`` = ≥ 100 ms.


STATS COLUMNS
=============

``off``
    Show the last RTT only (colour-coded green/yellow).

``Down``
    Time spent in the current state (up or down).  Shown in red when
    the host is currently down.

``Loss%``
    Packet-loss percentage since startup.

``Avg``
    Average RTT (ms) of all successful pings since startup.

``Min`` / ``Max``
    Minimum / maximum RTT since startup.

``StDev``
    Population standard deviation of all RTT samples.

``RX``
    Total successful pings received.

``TX``
    Total pings sent (RX + XX).

``XX``
    Total lost pings (timeouts).

``All``
    All of the above in a single wide row.


DNS MODES
=========

``off``
    Display the name exactly as given on the command line.

``hostname``
    Reverse-DNS lookup: IP → hostname.  Forward lookup for hostnames.
    Falls back to the original value on failure.

``ip``
    Forward-DNS lookup: hostname → IP.  Pass-through for IPs.
    Falls back to the original value on failure.

Resolution runs in a background thread and does not block the UI.
Static ``:resolv`` mappings take priority over DNS and are applied
immediately.


CONFIGURATION FILE
==================

Settings are stored in ``$XDG_CONFIG_HOME/ping-bulk/config``
(defaults to ``~/.config/ping-bulk/config``).

A skeleton file with commented defaults is created on first run.
Use ``:save-config`` to write the current settings, or edit the file
directly.

The file is read and written as UTF-8 regardless of the locale ping-bulk
was started with, so a hostname or a path that is not ASCII survives a
save and reload.  A file that cannot be read — wrong encoding, bad
permissions — is skipped rather than allowed to stop the program.

Recognised settings
-------------------

``:set dns off|hostname|ip``
    DNS display mode.

``:set stats off|Down|Loss%|Avg|Min|Max|StDev|RX|TX|XX|All``
    Stats column — single mode.

``:set stats last,avg,stdev``
    Custom multi-column stats.  Comma-separated list of column names:
    ``last``, ``down``, ``loss%``, ``avg``, ``min``, ``max``, ``stdev``,
    ``rx``, ``tx``, ``xx``.  Use ``:set stats ,`` to reset to ``off``.

``:set sort none|name|status|latency``
    Sort order.

``:set ping-view success|rtt|scaled``
    History display mode.

``:set log-size <n>``
    Event log maximum line count.  Default: ``10000``.

``:set autosave on|off``
    Write this file whenever a setting it holds changes.  Default ``off``,
    and the skeleton written on first run says so in an active line rather
    than a commented one.

    What counts as a change is every setting this section lists, plus
    ``:layout``, ``:log``, ``:no-alarm``, ``:relay-os``, ``:prog-options``
    and user key bindings — anything the file holds.  Commands that change
    nothing it holds, such as ``:seen`` or ``:clear``, write nothing.

    Settings applied by a *hosts* file are not written here: they belong to
    the file that declared them.

    A save that fails — a read-only directory, a full disk — is reported
    once, and reported again when saving works.  The previous contents are
    never destroyed by a failed save.

``:log /path/to/file``
    Path to stream the event log; omit to disable.

Write a value, not a bare parameter name.  A bare ``:set dns`` (or ``:dns``)
is a *query* — it reports the value and changes nothing — so a saved config
or hosts file that omits the value sets nothing.  ``cycle`` is accepted where
stepping is really what is wanted.

``:set multikey-timeout <ms>``
    Multi-key sequence timeout in milliseconds (0–2000).  Default: ``0``.

``:bind-key [--mode MODE] [--desc TEXT] [--hint TEXT] [--if-cmd PRG] [--if-sh "CMD"] <key> <command>``
    User key bindings.  Only bindings that differ from the defaults
    are saved.  Explicit unbinds of default keys are stored as
    ``:unbind-key <key>`` lines.

Example::

    # ping-bulk configuration
    :set dns hostname
    :set stats Loss%
    :set sort status
    :set ping-view scaled
    :log /var/log/ping-bulk.log
    :bind-key --desc "MTR trace" --hint "[t]race" t :mux mtr %i
    :bind-key x :set stats down \; :set dns hostname


EVENT LOG
=========

**ping-bulk** records the following events:

- Host starts up (first successful ping after launch).
- Host goes down (first timeout after being up).
- Host recovers (first successful ping after being down), including
  total downtime.
- Fatal process errors (DNS resolution failure, permission denied, …).
- Diagnostic messages written by ``ping`` itself (e.g.
  ``ping: sendmsg: Network is unreachable``).  Such a message can repeat for
  every probe, so each distinct text is reported **once** per host rather than
  once per second.
- ``ping-bulk: no output for Ns — restarting ping``.  A ``ping`` that has been
  answering and then goes completely silent is presumed stuck: the missed
  probes are recorded as losses, and after a few silent intervals the process
  is terminated and a fresh one started.  Nothing else would end that state —
  a stuck child neither exits nor speaks — so without this the host would stay
  frozen at its last reading indefinitely.  A process that has not produced any
  output *yet* is left alone, so a slow SSH connection is never cut short.

Each line is prefixed with an ISO 8601 timestamp including timezone
offset::

    2026-03-20T14:05:32+0200   192.168.1.1   host down
    2026-03-20T14:06:10+0200   192.168.1.1   host recover. Down time: 38 sec

When ``ping`` reported a reason shortly before the host went down, that reason
is appended to the *host down* line, so the log says why and not merely that::

    2026-03-20T14:05:32+0200   192.168.1.1   host down.    Up time:   3600 sec (60 min 0 sec)  (network is unreachable)

A complaint from ``ping`` or ``ssh`` is also reported on its own line, once per
distinct message — but rephrased around the host, because the original names
the system call that failed and says nothing about whether the host ever
worked.  Which of three headings it gets depends on the host's own history::

    host startup fail: no route to host  (ping: sendmsg: No route to host)
    host unreachable: no route to host   (ping: sendmsg: No route to host)
    probe error: no route to host        (ping: sendmsg: No route to host)

The first is a host that has never answered, the second one that answered
before and does not now, the third a single failed probe on a host that is
answering — worth a line, not an alarm.  The original text is kept in
brackets, so the log stays greppable for the exact wording.  A message with
no known meaning is passed through untouched.

One ssh wording is worth naming here, because it names nothing itself:
*Connection closed by UNKNOWN port 65535*.  With ``-J`` the connection to the
relay rides a channel through the jump host, which has no peer address of its
own, so when the far sshd drops it during the handshake ssh cannot say who
did.  It is the same event as *kex_exchange_identification: Connection reset
by peer*: the relay's ``sshd`` refusing an unauthenticated connection under
``MaxStartups``, or the jump hop tearing the channel down.  Lower
``:set ssh-connect-rate`` if it happens on every startup.

The log is scrollable in the UI (``PgUp``/``PgDn`` with nothing selected,
``Ctrl-B``/``Ctrl-F`` always) and can be streamed to a file with
``-l``/``--log-file`` or ``:log``.

Each logging session opens with a banner line naming the process and what it
is watching::

    # ###### log started 2026-03-20T14:05:30+0200 — ping-bulk, pid 31337, hosts file /opt/net/pb.hosts, 47 targets

The pid is there because a log path set inside a hosts file is reused by every
run of that script: two concurrent runs append to the same file, and the
banners are what separate them.  A banner is written once per logging session —
switching to another file, or turning logging off and on again, starts a new
one, so a resumed log shows where the gap was.  The ``#`` prefix matches the
headers ``:save`` writes, keeping a file that has been both streamed to and
saved into readable as one document.


SSH MONITORING
==============

Remote monitoring requires passwordless SSH access (key-based
authentication or an active ssh-agent).  The connection uses
``BatchMode=yes`` so no password prompt ever appears.

Fatal errors (permission denied, host-key verification failure, too
many authentication failures) stop the monitor permanently.  Transient
errors (connection refused, no route to host, timeout) trigger an
automatic retry with exponential backoff (1 s → 2 s → 4 s … capped at
30 s).

The display label for an SSH monitor is ``dest→ping-host``, e.g.
``ops@remote-a→10.10.0.1``.


EXAMPLES
========

Ping a few public resolvers::

    ping-bulk 8.8.8.8 1.1.1.1 9.9.9.9

Load hosts from a file and stream events to a log::

    ping-bulk -f /etc/ping-bulk/hosts.txt -l /var/log/ping-bulk.log

Use brace expansion to monitor a whole subnet::

    ping-bulk 10.0.0.{1..254}

Combine a hosts file with extra command-line hosts::

    ping-bulk -f office.hosts 8.8.8.8 1.1.1.1

Run an executable hosts file directly::

    chmod +x office.hosts
    ./office.hosts

Monitor remote hosts via an SSH jump host::

    :remote-ping -J bastion.example.com ops@remote 10.10.0.{1..8}


FILES
=====

``~/.config/ping-bulk/config``
    User configuration file (XDG: ``$XDG_CONFIG_HOME/ping-bulk/config``).


SEE ALSO
========

**ping**\(8), **ssh**\(1)


CREDITS
=======

**ping-bulk** was inspired by
`ping-multi <https://github.com/famzah/ping-multi>`_ by
Ivan Zahariev (famzah).
