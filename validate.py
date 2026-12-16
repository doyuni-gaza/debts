from pathlib import Path
import json, zipfile, sys
try:
    import yaml
except Exception:
    yaml = None
R = Path(__file__).resolve().parents[1]
errors = []
with zipfile.ZipFile(R / 'app.zip') as z:
    bad = z.testzip()
    if bad: errors.append(f'app.zip corrupt member: {bad}')
    names = set(z.namelist())
    for n in ['index.html','sw.js','manifest.webmanifest','native-bridge.js','notif-dark.png','badge-96.png']:
        if n not in names: errors.append(f'app.zip missing {n}')
    html = z.read('index.html').decode('utf-8')
    sw = z.read('sw.js').decode('utf-8')
for token in ['nativeShareBlob','initDebtNamePickers','debt-name-options','handleAndroidBack','PushNotifications']:
    if token not in html: errors.append(f'index.html missing {token}')
for token in ['20*1024*1024','debt-ledger','Number.isFinite']:
    if token not in html: errors.append(f'backup validation missing {token}')
if 'debt-v1.7.33' not in sw: errors.append('service worker cache version not bumped')
conf = json.loads((R/'firebase/google-services.json').read_text())
if conf['project_info']['project_id'] != 'debit-face': errors.append('wrong Firebase project')
if conf['client'][0]['client_info']['android_client_info']['package_name'] != 'com.doyunigaza.debts': errors.append('wrong Android package')
native = (R/'native-entry.js').read_text()
for token in ['@capacitor/app','@capacitor/push-notifications','@capacitor/filesystem','@capacitor/share']:
    if token not in native: errors.append(f'native-entry missing {token}')
yml = (R/'.github/workflows/build.yml').read_text()
for token in ['@capacitor/push-notifications@6.0.2','@capacitor/app@6.0.1','@capacitor/filesystem@6.0.3','@capacitor/share@6.0.1','google-services.json','com.google.gms.google-services','com.google.gms:google-services:4.4.2','debt-release.jks','repair/android-stability']:
    if token not in yml: errors.append(f'workflow missing {token}')
if 'FIREBASE_SA' in (R/'firebase/google-services.json').read_text(): errors.append('service-account secret must not be in client config')
with zipfile.ZipFile(R/'android-res.zip') as z:
    if z.testzip(): errors.append('android-res.zip corrupt')
    if len([n for n in z.namelist() if n.endswith(('.png','.xml'))]) != 18: errors.append('launcher resources should contain 18 files')
if yaml:
    try: yaml.safe_load(yml)
    except Exception as e: errors.append(f'workflow YAML invalid: {e}')
if errors:
    print('\n'.join('FAIL: '+e for e in errors)); sys.exit(1)
print('PASS: app archive, UI fixes, backup validation, SW cache, Firebase identity, native plugins, Android resources and workflow.')
