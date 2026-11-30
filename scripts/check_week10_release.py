"""Audit release configuration without printing local secrets."""
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/week10-frontend'


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def main():
    env = dict(line.split('=', 1) for line in (ROOT / '.env').read_text().splitlines()
               if '=' in line and not line.lstrip().startswith('#'))
    signing = dict(line.split('=', 1) for line in (ROOT / 'android/key.properties').read_text().splitlines()
                   if '=' in line)
    values = [env['TMDB_ACCESS_TOKEN'].strip().strip('\"\''),
              signing['storePassword'], signing['keyPassword'], signing['storeFile']]
    assert all(values)
    tracked = git('ls-files', '.env', 'android/key.properties', '*.jks', '*.keystore')
    history = git('log', '--all', '--format=%h', '--', '.env', 'android/key.properties', '*.jks', '*.keystore')
    assert not tracked and not history, 'Signing/env files unexpectedly tracked'
    assert git('check-ignore', '.env', 'android/key.properties').splitlines() == ['.env', 'android/key.properties']
    assert not Path(signing['storeFile']).is_relative_to(ROOT)
    files = [ROOT / p for p in git('diff', '--name-only', 'origin/codex/week-9-backend').splitlines()]
    files += list(OUT.rglob('*'))
    files += [ROOT / 'scripts/check_week10_release.py', ROOT / 'scripts/week10_android_smoke.py']
    checked = 0
    for path in set(files):
        if not path.is_file() or '.local' in path.parts:
            continue
        if path.suffix.lower() in {'.png', '.jpg', '.mp4', '.ttf'}:
            continue
        data = path.read_bytes()
        for value in values:
            assert value.encode() not in data, f'Private release value exposed in {path.name}'
        checked += 1
    apk = ROOT / 'build/app/outputs/flutter-apk/app-release.apk'
    with zipfile.ZipFile(apk) as archive:
        embedded_env = archive.read('assets/flutter_assets/.env')
        assert values[0].encode() in embedded_env
    # Bundled TMDB credentials are required by this workbook. Never publish this APK in Git/PR.
    result = {
        'envPresent': True, 'tmdbTokenPresentValueHidden': True,
        'envAndSigningIgnored': True, 'envAndSigningTrackedOrInHistory': False,
        'privateKeyOutsideRepository': True, 'privateValuesFoundInReviewedText': False,
        'textFilesReviewed': checked, 'apkContainsRequiredEnvAsset': True,
        'bundledTokenIsNotASecretVault': True,
        'apkIsLocalOnlyNotForGitOrPublicDistribution': True,
        'apkSha256': hashlib.sha256(apk.read_bytes()).hexdigest(),
    }
    (OUT / 'security-check.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
