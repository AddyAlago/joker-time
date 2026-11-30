"""Build/sign a resource-only debug APK using the installed Android SDK.

No Android Gradle plugin download is needed. Android Studio/Gradle is also
supported by the project at the repository root.
"""
from pathlib import Path
import argparse
import os
import shutil
import subprocess
import sys
from model import ROOT

def run(*args,env=None):
    subprocess.run([str(a) for a in args],check=True,cwd=ROOT,env=env)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--skip-generate',action='store_true')
    parser.add_argument('--art-dir',type=Path,help='Optional private folder of user-supplied PNGs')
    args=parser.parse_args()
    (ROOT/'artifacts').mkdir(exist_ok=True)
    sdk=Path(os.environ.get('ANDROID_HOME',os.environ.get('ANDROID_SDK_ROOT',str(Path.home()/'AppData/Local/Android/Sdk'))))
    java=Path(os.environ.get('JAVA_HOME','C:/Program Files/Android/Android Studio/jbr'))
    if not (java/'bin/java.exe').exists():raise SystemExit('Set JAVA_HOME to a JDK 17 or newer.')
    env={**os.environ,'JAVA_HOME':str(java)}
    if args.art_dir:
        if not args.art_dir.is_dir():raise SystemExit(f'Artwork folder does not exist: {args.art_dir}')
        env['JOKER_TIME_ART_DIR']=str(args.art_dir.resolve())
    if not args.skip_generate:
        for script in ['make_assets.py','generate_wff.py','render_preview.py']:run(sys.executable,ROOT/'tools'/script,env=env)
    validator=ROOT/'tools/vendor/watchface/third_party/wff/specification/validator/build/libs/wff-validator.jar'
    if validator.exists():
        run(java/'bin/java.exe','-jar',validator,'2',ROOT/'watchface/src/main/res/raw/watchface.xml')
    build=ROOT/'watchface/build/direct';build.mkdir(parents=True,exist_ok=True)
    tools=sdk/'build-tools/36.0.0'
    for file in [tools/'aapt2.exe',sdk/'platforms/android-36/android.jar']:
        if not file.exists():raise SystemExit(f'Missing SDK component: {file}')
    run(tools/'aapt2.exe','compile','--dir',ROOT/'watchface/src/main/res','-o',build/'compiled.zip')
    run(tools/'aapt2.exe','link','-o',build/'unsigned.apk','--manifest',ROOT/'watchface/src/main/AndroidManifest.xml',
        '-I',sdk/'platforms/android-36/android.jar','--version-code','1','--version-name','0.1.0',
        '--no-resource-deduping','--no-resource-removal',build/'compiled.zip')
    run(tools/'zipalign.exe','-f','4',build/'unsigned.apk',build/'aligned.apk')
    key=ROOT/'artifacts/joker-time-debug.keystore'
    if not key.exists():
        run(java/'bin/keytool.exe','-genkeypair','-keystore',key,'-storepass','android','-keypass','android',
            '-alias','androiddebugkey','-dname','CN=Joker Time Development','-keyalg','RSA','-keysize','2048','-validity','10000')
    target=ROOT/'artifacts/joker-time-debug.apk'
    signer=tools/'lib/apksigner.jar'
    run(java/'bin/java.exe','-jar',signer,'sign','--ks',key,'--ks-pass','pass:android','--key-pass','pass:android',
        '--out',target,build/'aligned.apk')
    run(java/'bin/java.exe','-jar',signer,'verify','--verbose',target)
    print(f'APK: {target} ({target.stat().st_size/1024/1024:.2f} MiB)')

if __name__=='__main__':main()
