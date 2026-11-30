"""Inspect and operate the installed release APK through Android UI Automator.

This is device UI verification, not a fixture app or a Flutter test entry point.
Credentials are read from an ignored local file and never written to reports.
"""
import json
from pathlib import Path
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/week10-frontend'
ADB = '/Users/yeonie/Library/Android/sdk/platform-tools/adb'
DEVICE = 'emulator-5556'


def adb(*args, binary=False):
    return subprocess.check_output([ADB, '-s', DEVICE, *args],
                                   text=not binary, stderr=subprocess.DEVNULL)


def nodes():
    adb('shell', 'uiautomator', 'dump', '/sdcard/week10-ui.xml')
    return list(ET.fromstring(adb('exec-out', 'cat', '/sdcard/week10-ui.xml')).iter('node'))


def label(node):
    return node.get('content-desc') or node.get('text') or node.get('hint') or ''


def select(text, *, exact=True, clickable=None):
    for node in nodes():
        value = label(node)
        if (value == text if exact else text in value) and (
            clickable is None or node.get('clickable') == str(clickable).lower()
        ):
            return node
    raise AssertionError(f'Expected Android UI element: {text}')


def tap_node(node):
    x1, y1, x2, y2 = map(int, re.findall(r'\d+', node.get('bounds')))
    adb('shell', 'input', 'tap', str((x1 + x2)//2), str((y1 + y2)//2))
    time.sleep(.5)


def tap(text, **kwargs):
    tap_node(select(text, **kwargs))


def wait(text, timeout=25, **kwargs):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            return select(text, **kwargs)
        except AssertionError:
            time.sleep(.3)
    raise AssertionError(f'Android UI timeout: {text}')


def capture(name):
    path = OUT / f'{name}.png'
    path.write_bytes(adb('exec-out', 'screencap', '-p', binary=True))
    print(f'Captured actual release screen: {name}', flush=True)


def summary():
    print('\n'.join(dict.fromkeys(label(n) for n in nodes()
                                if label(n) and n.get('password') != 'true')))


def smoke_flow():
    """Start at the authenticated home; verify the production widget tree."""
    actions = []
    started = time.monotonic()
    record = subprocess.Popen([ADB, '-s', DEVICE, 'shell', 'screenrecord',
                               '--bit-rate', '3000000', '--time-limit', '180',
                               '/sdcard/week10-smoke.mp4'],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def checked(name, screen):
        capture(screen)
        actions.append({'check': name, 'result': 'success', 'screenshot': f'{screen}.png',
                        'videoSeconds': round(time.monotonic() - started, 2)})

    passed = False
    try:
        wait('MovieLog')
        checked('authenticated home / live TMDB popular', '04-release-home')
        tap('영화 검색', clickable=True)
        wait('전체')
        checked('movie list', '05-release-movies')
        tap('영화 검색', clickable=True)
        tap('영화 제목')
        adb('shell', 'input', 'text', 'Batman')
        adb('shell', 'input', 'keyevent', 'KEYCODE_BACK')
        tap('검색', clickable=True)
        wait('상세 보기', exact=False)
        checked('live TMDB search Batman', '06-release-search')
        tap('상세 보기', exact=False, clickable=True)
        wait('즐겨찾기 추가')
        checked('movie detail', '07-release-detail-before')
        tap('즐겨찾기 추가', clickable=True)
        wait('즐겨찾기 해제')
        checked('favorite created', '08-release-favorite-added')
        tap('뒤로 가기', clickable=True)
        tap('Back', clickable=True)
        tap('마이', exact=False)
        wait('내 즐겨찾기', exact=False)
        checked('My Page', '09-release-my-page')
        tap('내 즐겨찾기', exact=False)
        wait('상세 보기', exact=False)
        checked('favorite visible in My favorites', '10-release-my-favorites')
        tap('상세 보기', exact=False, clickable=True)
        wait('즐겨찾기 해제')
        tap('즐겨찾기 해제', clickable=True)
        wait('즐겨찾기 추가')
        checked('favorite removed', '11-release-favorite-removed')
        tap('뒤로 가기', clickable=True)
        wait('아직 즐겨찾기한 영화가 없습니다.')
        checked('My favorites refreshed empty', '12-release-favorites-empty')
        tap('Back', clickable=True)
        tap('앱 정보', clickable=True)
        wait('버전 1.0.0 (1)')
        wait('This product uses the TMDB API but is not endorsed or certified by TMDB.')
        checked('installed version and TMDB attribution', '13-release-about')
        tap('Back', clickable=True)
        wait('로그아웃')
        tap('로그아웃', clickable=True)
        wait('MovieLog에 오신 것을 환영해요')
        checked('logout returns to login', '14-release-logged-out')
        adb('shell', 'input', 'keyevent', 'KEYCODE_BACK')
        adb('shell', 'am', 'start', '-n', 'com.lea.movielog/.MainActivity')
        wait('MovieLog에 오신 것을 환영해요')
        assert not any('내 즐겨찾기' in label(n) for n in nodes())
        checked('back/reopen does not reveal protected page', '15-release-protected-blocked')
        passed = True
    finally:
        adb('shell', 'pkill', '-2', 'screenrecord')
        record.wait(timeout=15)
        adb('pull', '/sdcard/week10-smoke.mp4', str(OUT / 'release-smoke-flow.mp4'))
        (OUT / 'installed-release-flow.json').write_text(json.dumps({
            'passed': passed, 'device': DEVICE, 'android': '17 / API 37.1',
            'entrypoint': 'lib/main.dart', 'buildMode': 'release',
            'backend': 'actual workbook v8 / actual TMDB',
            'automation': 'Android UI Automator; no fake catalog or auth injected',
            'actions': actions,
        }, ensure_ascii=False, indent=2)+'\n')


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'inspect'
    if mode == 'login':
        account = json.loads((ROOT / 'build/week10-private/smoke-account.json').read_text())
        tap('이메일')
        adb('shell', 'input', 'text', account['email'])
        tap('비밀번호')
        adb('shell', 'input', 'text', account['password'])
        adb('shell', 'input', 'keyevent', 'KEYCODE_BACK')
        tap('로그인', clickable=True)
        wait('MovieLog')
        time.sleep(2)
        capture('04-release-home')
        print('Installed release login succeeded. Credentials omitted.')
    elif mode == 'flow':
        smoke_flow()
        print('Installed production release UI flow passed.', flush=True)
    else:
        summary()
