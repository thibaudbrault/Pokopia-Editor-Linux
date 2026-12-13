"""Self-update for the Linux AppImage built by this fork (.github/workflows/appimage.yml).

Only active when the app runs from an AppImage (the AppImage runtime sets $APPIMAGE).
It replaces the upstream update button behaviour (open the releases page) with:
  1. check the fork's "latest" release; its notes carry "Build N" (the workflow run number),
  2. show the button only when that build is newer than the one running (build_info.json, written by CI),
  3. on click: download the new AppImage next to the current one, check it, swap it in, offer to restart.

Kept in its own module so syncing with the original repository rarely conflicts:
gui/app.py only calls install(window) once.
"""
import json, os, re, subprocess, sys

from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import QMessageBox

from version import VERSION_STR

DEFAULT_REPO = 'thibaudbrault/Pokopia-Editor-Linux'
ASSET = 'PokopiaEditor-x86_64.AppImage'


def _bundle_dir():
    return getattr(sys, '_MEIPASS', None) or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build_info():
    """{'repo', 'build', 'commit'} of this binary. A local build has none: build 0, any CI build is newer."""
    info = {'repo': DEFAULT_REPO, 'build': 0, 'commit': ''}
    try:
        with open(os.path.join(_bundle_dir(), 'build_info.json'), encoding='utf-8') as f:
            info.update(json.load(f))
    except (OSError, ValueError):
        pass
    try:
        info['build'] = int(info.get('build') or 0)
    except (TypeError, ValueError):
        info['build'] = 0
    return info


def appimage_path():
    p = os.environ.get('APPIMAGE')
    return p if p and os.path.isfile(p) else None


def parse_build(text):
    m = re.search(r'\bBuild (\d+)', text or '')
    return int(m.group(1)) if m else None


def _request(url, accept):
    req = QNetworkRequest(QUrl(url))
    # Release assets redirect to another GitHub host.
    req.setAttribute(QNetworkRequest.RedirectPolicyAttribute, QNetworkRequest.NoLessSafeRedirectPolicy)
    req.setRawHeader(b'Accept', accept)
    req.setRawHeader(b'User-Agent', f'PokopiaEditor/{VERSION_STR}'.encode())
    # Qt's HTTP/2 can stall on large downloads; HTTP/1.1 is reliable for one big file.
    req.setAttribute(QNetworkRequest.Http2AllowedAttribute, False)
    # Fail after 30 s without any data rather than hang forever.
    req.setTransferTimeout(30000)
    return req


class AppImageChecker(QObject):
    """Same interface as gui.updates.UpdateChecker (start(force), found signal), for the fork's releases.

    found(label, release_url) fires when the release holds a newer build. The asset to download is kept in .asset."""
    found = Signal(str, str)

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.info = build_info()
        self.net = QNetworkAccessManager(self)
        self._reply = None
        self.asset = None     # {'url', 'size'} of the newer AppImage
        self.label = ''

    def start(self, force=False):
        del force
        if not self.settings.get('check_updates', True):
            return
        api = f"https://api.github.com/repos/{self.info['repo']}/releases/tags/latest"
        reply = self.net.get(_request(api, b'application/vnd.github+json'))
        reply.setParent(self)
        self._reply = reply
        reply.finished.connect(lambda reply=reply: self._done(reply))

    def _done(self, reply):
        try:
            if reply.error() != QNetworkReply.NetworkError.NoError or not self.settings.get('check_updates', True):
                return
            d = json.loads(bytes(reply.readAll()).decode('utf-8'))
            build = parse_build(d.get('body')) or parse_build(d.get('name'))
            asset = next((a for a in d.get('assets') or [] if a.get('name') == ASSET), None)
            if build is None or not asset or build <= self.info['build']:
                return
            m = re.search(r'\d+\.\d+(?:\.\d+)?', d.get('name') or '')
            version = m.group(0) if m else ''
            self.asset = {'url': asset['browser_download_url'], 'size': int(asset.get('size') or 0)}
            self.label = f'{version} (build {build})' if version else f'build {build}'
            self.found.emit(self.label, d.get('html_url') or '')
        except Exception:
            pass
        finally:
            if self._reply is reply:
                self._reply = None
            reply.deleteLater()


class Updater(QObject):
    """Downloads the new AppImage next to the running one and swaps it in."""

    def __init__(self, win, checker, target):
        super().__init__(win)
        self.win, self.checker, self.target = win, checker, target
        self.reply = self.file = None
        self.tmp = target + '.download'
        self.installed = False

    # ---------- button ----------
    def on_found(self, label, url):
        if self.installed or self.reply is not None:
            return
        b = self.win.st_update
        b.setText(f'Update to {label}')
        b.setToolTip('Download and install the new version, then restart the editor.')
        b.setEnabled(True)
        b.show()
        if self.win.settings.get('appimage_update_toasted') != label:
            self.win.settings['appimage_update_toasted'] = label
            self.win.toast(f'Pokopia Editor {label} is available.\n'
                           'Click "Update" at the bottom right to install it.', 'info')

    def clicked(self):
        if self.installed:
            return self.restart()
        if self.reply is not None or not self.checker.asset:
            return
        folder = os.path.dirname(self.target)
        if not os.access(folder, os.W_OK) or not os.access(self.target, os.W_OK):
            QMessageBox.warning(self.win, 'Cannot update',
                                f'The editor cannot write to\n{self.target}\n\n'
                                'Move the AppImage to a folder you own (for example ~/Applications) and try again.')
            return
        try:
            self.file = open(self.tmp, 'wb')
        except OSError as ex:
            return self.fail(str(ex))
        self.win.st_update.setEnabled(False)
        self.win.st_update.setText('Downloading…')
        self.reply = self.checker.net.get(_request(self.checker.asset['url'], b'application/octet-stream'))
        self.reply.setParent(self)
        self.reply.readyRead.connect(self._read)
        self.reply.downloadProgress.connect(self._progress)
        self.reply.finished.connect(self._finished)

    # ---------- download ----------
    def _read(self, reply=None):
        reply = reply or self.reply
        try:
            self.file.write(bytes(reply.readAll()))
        except OSError as ex:
            reply.abort()
            self._error = str(ex)

    def _progress(self, got, total):
        total = total if total > 0 else self.checker.asset['size']
        if total:
            self.win.st_update.setText(f'Downloading… {got * 100 // total}%')

    def _finished(self):
        reply, self.reply = self.reply, None
        try:
            self._read(reply)
            self.file.close()
            err = getattr(self, '_error', None)
            if reply.error() != QNetworkReply.NetworkError.NoError:
                raise RuntimeError(err or reply.errorString())
            size = os.path.getsize(self.tmp)
            want = self.checker.asset['size']
            if want and size != want:
                raise RuntimeError(f'Incomplete download ({size} of {want} bytes).')
            with open(self.tmp, 'rb') as f:
                if f.read(4) != b'\x7fELF':
                    raise RuntimeError('The downloaded file is not an AppImage.')
            os.chmod(self.tmp, 0o755)
            # The running AppImage is mounted, so replacing the file does not disturb this instance.
            os.replace(self.tmp, self.target)
        except Exception as ex:
            self._cleanup()
            return self.fail(str(ex))
        finally:
            self._error = None
            reply.deleteLater()
        self.installed = True
        b = self.win.st_update
        b.setEnabled(True)
        b.setText('Restart to finish update')
        b.setToolTip('The new version is installed. Restart the editor to use it.')
        if QMessageBox.question(self.win, 'Update installed',
                                f'Pokopia Editor {self.checker.label} is installed.\nRestart now?') == QMessageBox.Yes:
            self.restart()

    def _cleanup(self):
        try:
            if self.file and not self.file.closed:
                self.file.close()
            if os.path.exists(self.tmp):
                os.remove(self.tmp)
        except OSError:
            pass

    def fail(self, msg):
        b = self.win.st_update
        b.setEnabled(True)
        b.setText(f'Update to {self.checker.label}')
        self.win.toast(f'Update failed: {msg}', 'err')

    # ---------- restart ----------
    def restart(self):
        if not self.win.close():   # asks about unsaved edits; the user can cancel
            return
        env = {k: v for k, v in os.environ.items()
               if not k.startswith('_PYI') and k not in ('APPIMAGE', 'APPDIR', 'ARGV0', 'OWD')}
        # This process runs from PyInstaller inside the old AppImage: hand the new one a clean environment.
        env['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
        # AppRun and PyInstaller both prepend their own folders to LD_LIBRARY_PATH; restore the user's value.
        user = env.pop('POKOPIA_USER_LD_LIBRARY_PATH', None)
        if user is None:
            user = os.environ.get('LD_LIBRARY_PATH_ORIG', '')
        env.pop('LD_LIBRARY_PATH_ORIG', None)
        if user:
            env['LD_LIBRARY_PATH'] = user
        else:
            env.pop('LD_LIBRARY_PATH', None)
        try:
            subprocess.Popen([self.target], env=env, cwd=os.path.expanduser('~'), start_new_session=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            pass


def install(win):
    """Called by App.__init__ right after the upstream UpdateChecker is made. No-op outside an AppImage."""
    target = appimage_path()
    if not target:
        return
    old = win.updates
    try:
        old.found.disconnect()
    except (RuntimeError, TypeError):
        pass
    checker = AppImageChecker(win.settings, win)
    updater = Updater(win, checker, target)
    checker.found.connect(updater.on_found)
    win.updates = checker
    win.appimage_updater = updater
    try:
        win.st_update.clicked.disconnect()
    except (RuntimeError, TypeError):
        pass
    win.st_update.clicked.connect(updater.clicked)
