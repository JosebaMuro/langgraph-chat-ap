"""Ajusta el proyecto Android que genera `tauri android init`:
- permite HTTP sin cifrar (el servidor del PC en la red local es http://),
- firma el release con el keystore de keystore.properties (si existe),
- añade el modo autónomo: servicio en primer plano con FreeLLMAPI y el agente
  (android-extra/*.kt), arranque al encender y permisos de batería.
Uso: python scripts/patch-android.py src-tauri/gen/android
"""
import pathlib
import shutil
import sys

root = pathlib.Path(sys.argv[1])
gradle = root / "app" / "build.gradle.kts"
s = gradle.read_text(encoding="utf-8")

s = s.replace('manifestPlaceholders["usesCleartextTraffic"] = "false"',
              'manifestPlaceholders["usesCleartextTraffic"] = "true"')

if "signingConfigs" not in s:
    if "import java.io.FileInputStream" not in s:
        s = "import java.io.FileInputStream\n" + s
    if "import java.util.Properties" not in s:
        s = "import java.util.Properties\n" + s
    block = '''
    signingConfigs {
        create("release") {
            val props = Properties()
            val f = rootProject.file("keystore.properties")
            if (f.exists()) {
                props.load(FileInputStream(f))
                keyAlias = props["keyAlias"] as String
                keyPassword = props["password"] as String
                storeFile = file(props["storeFile"] as String)
                storePassword = props["password"] as String
            }
        }
    }
'''
    marker = "android {\n"
    assert marker in s, "no se encontró el bloque android {"
    s = s.replace(marker, marker + block, 1)
    rel = 'getByName("release") {\n'
    assert rel in s, "no se encontró buildTypes release"
    s = s.replace(rel, rel + '            if (rootProject.file("keystore.properties").exists()) {\n'
                         '                signingConfig = signingConfigs.getByName("release")\n'
                         '            }\n', 1)

# Node.js y sus bibliotecas se ejecutan desde la carpeta de bibliotecas nativas:
# tienen que quedar extraídas en la instalación.
if "useLegacyPackaging" not in s:
    s = s.replace("android {\n", "android {\n    packaging {\n        jniLibs {\n"
                  "            useLegacyPackaging = true\n        }\n    }\n", 1)

gradle.write_text(s, encoding="utf-8")
print(s)

# --- modo autónomo ---
repo = pathlib.Path(__file__).resolve().parent.parent
main = root / "app" / "src" / "main"
kt = next(main.glob("java/**/MainActivity.kt"))
for f in (repo / "android-extra").glob("*.kt"):
    shutil.copy(f, kt.parent / f.name)
    print("copiado", f.name, "->", kt.parent)

manifest = main / "AndroidManifest.xml"
m = manifest.read_text(encoding="utf-8")
perms = ["FOREGROUND_SERVICE", "FOREGROUND_SERVICE_SPECIAL_USE", "POST_NOTIFICATIONS",
         "RECEIVE_BOOT_COMPLETED", "REQUEST_IGNORE_BATTERY_OPTIMIZATIONS", "WAKE_LOCK"]
add = "".join(f'    <uses-permission android:name="android.permission.{p}" />\n'
              for p in perms if f"android.permission.{p}\"" not in m)
inet = '<uses-permission android:name="android.permission.INTERNET" />\n'
assert inet in m, "no se encontró el permiso INTERNET en el manifiesto"
m = m.replace(inet, inet + add, 1)
if "extractNativeLibs" not in m:
    m = m.replace("<application", '<application\n        android:extractNativeLibs="true"', 1)
if "LgChatService" not in m:
    comps = """
        <service
            android:name=".LgChatService"
            android:exported="false"
            android:foregroundServiceType="specialUse">
            <property
                android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE"
                android:value="Servidor local de IA (FreeLLMAPI y agente LangGraph) que usa la app" />
        </service>
        <receiver
            android:name=".BootReceiver"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.BOOT_COMPLETED" />
                <action android:name="android.intent.action.MY_PACKAGE_REPLACED" />
                <action android:name="android.intent.action.QUICKBOOT_POWERON" />
            </intent-filter>
        </receiver>
    </application>"""
    assert "</application>" in m
    m = m.replace("    </application>", comps, 1) if "    </application>" in m else m.replace("</application>", comps, 1)
manifest.write_text(m, encoding="utf-8")
print(m)
